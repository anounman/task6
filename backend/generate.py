from __future__ import annotations

import asyncio
import hashlib
import shutil
import time
from pathlib import Path
from typing import Awaitable, Callable

from .cache import MediaCache, cache_key
from .captions import create_caption_files
from .config import Settings
from .errors import clean_provider_error
from .keyframes import create_keyframe
from .schemas import MasterPlan, Segment, VideoOptions
from .segment_prompts import build_segment_prompt
from .slideshow import make_slideshow_clip
from .stitch import probe_video, stitch_video
from .tts import create_narration


UpdateCallback = Callable[..., Awaitable[None]]


def _file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _veo_duration(target: float) -> int:
    if target <= 4:
        return 4
    if target <= 6:
        return 6
    return 8


def _generate_veo_clip(
    prompt: str,
    target: Path,
    duration_seconds: int,
    model: str,
    settings: Settings,
) -> Path:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    operation = client.models.generate_videos(
        model=model,
        prompt=prompt,
        config=types.GenerateVideosConfig(
            aspect_ratio="9:16",
            duration_seconds=duration_seconds,
            number_of_videos=1,
            enhance_prompt=True,
        ),
    )
    deadline = time.monotonic() + settings.operation_timeout_seconds
    while not operation.done:
        if time.monotonic() > deadline:
            raise TimeoutError("Veo operation deadline exceeded")
        time.sleep(10)
        operation = client.operations.get(operation)
    if getattr(operation, "error", None):
        raise RuntimeError(str(operation.error))
    generated = operation.response.generated_videos[0].video
    client.files.download(file=generated)
    generated.save(str(target))
    return target


async def _render_segment(
    segment: Segment,
    plan: MasterPlan,
    options: VideoOptions,
    settings: Settings,
    work_dir: Path,
    keyframe: Path,
    cache: MediaCache,
    semaphore: asyncio.Semaphore,
    update: UpdateCallback,
) -> tuple[Path, str, str | None]:
    prompt = build_segment_prompt(segment, plan, options)
    model = settings.model_for_quality(options.quality)
    duration = _veo_duration(segment.duration_seconds)
    key = cache_key(
        sdk="google-genai-1.47.0",
        model=model,
        prompt=prompt,
        duration=duration,
        aspect_ratio=options.aspect_ratio,
        keyframe=_file_hash(keyframe),
    )
    target = work_dir / f"source-{segment.index:02d}.mp4"
    cached = cache.get(key)
    if cached:
        cache.copy_to(cached, target)
        await update(
            segment_id=segment.id,
            segment_status="done",
            segment_progress=100,
            segment_method="cache hit",
            log=("cache_hit", "done", f"Reused cached media for {segment.title}"),
        )
        return target, "cache", None

    can_use_veo = bool(settings.gemini_api_key) and not settings.force_slideshow
    provider_error: str | None = None
    if can_use_veo:
        await update(
            segment_id=segment.id,
            segment_status="running",
            segment_progress=18,
            segment_method=model,
            log=("video_generation", "running", f"Generating {segment.title} with {model}"),
        )
        try:
            async with semaphore:
                await asyncio.to_thread(
                    _generate_veo_clip,
                    prompt,
                    target,
                    duration,
                    model,
                    settings,
                )
            cache.put(key, target)
            await update(
                segment_id=segment.id,
                segment_status="done",
                segment_progress=100,
                segment_method=model,
                log=("video_generation", "done", f"Generated {segment.title}"),
            )
            return target, model, None
        except Exception as exc:
            provider_error = clean_provider_error(exc).code
            if not options.allow_fallback:
                raise
            await update(
                segment_id=segment.id,
                segment_status="running",
                segment_progress=62,
                segment_method="slideshow fallback",
                log=("tier_degradation", "warning", f"{segment.title} moved to deterministic fallback ({provider_error})"),
            )

    if not options.allow_fallback and not can_use_veo:
        raise RuntimeError("Veo is unavailable and slideshow fallback was disabled")
    await asyncio.to_thread(make_slideshow_clip, keyframe, segment.duration_seconds, target, options.fps)
    await update(
        segment_id=segment.id,
        segment_status="fallback",
        segment_progress=100,
        segment_method="animated keyframe",
        log=("slideshow_fallback", "done", f"Rendered animated fallback for {segment.title}"),
    )
    return target, "slideshow", provider_error


async def execute_generation(
    job_id: str,
    directory: Path,
    plan: MasterPlan,
    options: VideoOptions,
    reference_files: list[Path],
    settings: Settings,
    update: UpdateCallback,
) -> dict:
    await update(
        phase="keyframing",
        progress=6,
        message="Building continuity keyframes",
        log=("keyframing", "running", "Creating visual anchors for every segment"),
    )
    keyframe_dir = directory / "keyframes"
    keyframes: list[Path] = []
    for segment in plan.segments:
        reference = reference_files[segment.index % len(reference_files)] if reference_files else None
        target = keyframe_dir / f"{segment.id}.jpg"
        await asyncio.to_thread(create_keyframe, segment, plan, options, target, reference)
        keyframes.append(target)
    await update(
        phase="generating",
        progress=15,
        message="Generating shot groups",
        log=("keyframing", "done", f"Created {len(keyframes)} continuity keyframes"),
    )

    narration_task = asyncio.to_thread(
        create_narration,
        plan.narration_script,
        directory / "narration.wav",
        settings,
    )
    semaphore = asyncio.Semaphore(settings.max_concurrent_generations)
    cache = MediaCache(settings)
    work_dir = directory / "work"
    work_dir.mkdir(parents=True, exist_ok=True)
    clip_tasks = [
        _render_segment(segment, plan, options, settings, work_dir, keyframe, cache, semaphore, update)
        for segment, keyframe in zip(plan.segments, keyframes, strict=True)
    ]
    clip_results, narration_result = await asyncio.gather(asyncio.gather(*clip_tasks), narration_task)
    clips = [result[0] for result in clip_results]
    methods = [result[1] for result in clip_results]
    provider_errors = [result[2] for result in clip_results if result[2]]
    narration, narration_method = narration_result

    fallback_used = any(method == "slideshow" for method in methods)
    await update(
        phase="captioning",
        progress=78,
        current_operation=len(clips),
        fallback_tier="slideshow" if fallback_used else None,
        message="Timing captions and checking safe areas",
        log=("narration", "done" if narration else "warning", f"Narration source: {narration_method}"),
    )
    ass_path, vtt_path = await asyncio.to_thread(create_caption_files, plan, options, directory)

    await update(
        phase="stitching",
        progress=86,
        message="Stitching the master video",
        log=("stitching", "running", "Normalizing shots, mixing audio, and rendering the exact duration"),
    )
    final_path = directory / "final.mp4"
    await asyncio.to_thread(
        stitch_video,
        clips,
        plan,
        options,
        final_path,
        work_dir,
        narration,
        ass_path if options.caption_mode == "burned" else None,
    )
    media_info = await asyncio.to_thread(probe_video, final_path)
    return {
        "video_path": final_path,
        "captions_path": vtt_path,
        "fallback_used": fallback_used,
        "methods": methods,
        "provider_errors": provider_errors,
        "media_info": media_info,
    }

