from __future__ import annotations

import asyncio
import hashlib
import mimetypes
import re
import shutil
import time
from pathlib import Path
from typing import Awaitable, Callable

from .cache import MediaCache, cache_key
from .captions import create_caption_files
from .config import Settings
from .errors import provider_diagnostic
from .keyframes import create_keyframe
from .schemas import MasterPlan, PipelineDiagnostic, Segment, VideoOptions
from .segment_prompts import build_segment_prompt
from .slideshow import make_slideshow_clip
from .stitch import probe_video, stitch_video
from .tts import create_narration_track
from .media_spec import output_dimensions, veo_aspect_ratio, veo_resolution


UpdateCallback = Callable[..., Awaitable[None]]


def _safe_provider_text(value: object) -> str:
    text = " ".join(str(value).split())
    text = re.sub(r"(?:AIza|AQ\.)[A-Za-z0-9_\-.]+", "[REDACTED_API_KEY]", text)
    return text[:1000]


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


def _veo_config(options: VideoOptions, duration_seconds: int, references: list[Path], resolution: str):
    """Build a Gemini-API config using only fields in the official Veo parameter table."""
    from google.genai import types

    reference_images = [
        types.VideoGenerationReferenceImage(
            image=types.Image(
                image_bytes=reference.read_bytes(),
                mime_type=mimetypes.guess_type(reference.name)[0] or "image/jpeg",
            ),
            reference_type="asset",
        )
        for reference in references[:3]
    ]
    return types.GenerateVideosConfig(
        aspect_ratio=veo_aspect_ratio(options),
        duration_seconds=duration_seconds,
        resolution=resolution,
        reference_images=reference_images or None,
    )


def _generate_veo_clip(
    prompt: str,
    target: Path,
    duration_seconds: int,
    model: str,
    settings: Settings,
    options: VideoOptions,
    references: list[Path],
) -> dict:
    from google import genai

    client = genai.Client(api_key=settings.gemini_api_key)
    requested_resolution = veo_resolution(options)
    attempts: list[tuple[str, list[Path], str, str]] = [
        (model, references, requested_resolution, "requested configuration"),
    ]
    if references:
        attempts.append((model, [], requested_resolution, "text-only retry"))
    if requested_resolution != "720p":
        attempts.append((model, [], "720p", "720p compatibility retry"))
    attempts.extend(
        [
            (settings.veo_draft_model, [], "720p", "fast-model retry"),
            (settings.veo_economy_model, [], "720p", "economy-model retry"),
        ]
    )
    unique_attempts: list[tuple[str, list[Path], str, str]] = []
    seen: set[tuple[str, bool, str]] = set()
    for attempt in attempts:
        signature = (attempt[0], bool(attempt[1]), attempt[2])
        if signature not in seen:
            seen.add(signature)
            unique_attempts.append(attempt)

    failures: list[str] = []
    for attempt_model, attempt_refs, resolution, label in unique_attempts:
        try:
            operation = client.models.generate_videos(
                model=attempt_model,
                prompt=prompt,
                config=_veo_config(options, duration_seconds, attempt_refs, resolution),
            )
            deadline = time.monotonic() + settings.operation_timeout_seconds
            while not operation.done:
                if time.monotonic() > deadline:
                    raise TimeoutError("Veo operation deadline exceeded")
                time.sleep(10)
                operation = client.operations.get(operation)
            if getattr(operation, "error", None):
                raise RuntimeError(str(operation.error))
            generated_videos = getattr(operation.response, "generated_videos", None) or []
            if not generated_videos:
                raise RuntimeError("Veo completed without a generated video")
            generated = generated_videos[0].video
            client.files.download(file=generated)
            generated.save(str(target))
            return {
                "path": target,
                "model": attempt_model,
                "resolution": resolution,
                "references_used": bool(attempt_refs),
                "attempt_label": label,
                "prior_failures": failures,
            }
        except Exception as exc:
            failures.append(f"{label} [{attempt_model}, {resolution}, refs={bool(attempt_refs)}]: {type(exc).__name__}: {_safe_provider_text(exc)}")
    raise RuntimeError("All documented Veo request variants failed. " + " | ".join(failures))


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
    reference_files: list[Path],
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
        resolution=options.resolution,
        keyframe=_file_hash(keyframe),
        references=[_file_hash(path) for path in reference_files],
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
                veo_result = await asyncio.to_thread(
                    _generate_veo_clip,
                    prompt,
                    target,
                    duration,
                    model,
                    settings,
                    options,
                    reference_files,
                )
            cache.put(key, target)
            actual_model = veo_result["model"]
            prior_failures = veo_result["prior_failures"]
            if prior_failures:
                await update(
                    diagnostic=PipelineDiagnostic(
                        severity="warning",
                        stage="video_generation",
                        code="VEO_DEGRADED_RETRY",
                        summary=f"{segment.title} succeeded after simplifying the Veo request",
                        technical_detail=" | ".join(prior_failures)[:1400],
                        suggested_action="The delivered shot is valid. Review which constraint was removed before restoring references, 1080p, or the final model.",
                        segment_id=segment.id,
                        provider="Google Gemini API",
                        model=actual_model,
                    )
                )
            await update(
                segment_id=segment.id,
                segment_status="done",
                segment_progress=100,
                segment_method=actual_model,
                log=("video_generation", "done", f"Generated {segment.title} with {actual_model} ({veo_result['attempt_label']})"),
            )
            return target, actual_model, None
        except Exception as exc:
            diagnostic = provider_diagnostic(exc, model=model, segment_id=segment.id)
            provider_error = diagnostic.code
            await update(diagnostic=diagnostic)
            if not options.allow_fallback:
                raise
            await update(
                segment_id=segment.id,
                segment_status="running",
                segment_progress=62,
                segment_method="slideshow fallback",
                log=(
                    "tier_degradation",
                    "warning",
                    f"{segment.title} moved to deterministic fallback ({provider_error})",
                    diagnostic.technical_detail,
                ),
            )

    if not options.allow_fallback and not can_use_veo:
        raise RuntimeError("Veo is unavailable and slideshow fallback was disabled")
    width, height = output_dimensions(options)
    await asyncio.to_thread(make_slideshow_clip, keyframe, segment.duration_seconds, target, options.fps, width, height)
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
        create_narration_track,
        plan,
        directory / "narration.wav",
        settings,
    )
    semaphore = asyncio.Semaphore(settings.max_concurrent_generations)
    cache = MediaCache(settings)
    work_dir = directory / "work"
    work_dir.mkdir(parents=True, exist_ok=True)
    clip_tasks = [
        _render_segment(segment, plan, options, settings, work_dir, keyframe, cache, semaphore, update, reference_files)
        for segment, keyframe in zip(plan.segments, keyframes, strict=True)
    ]
    clip_results, narration_result = await asyncio.gather(asyncio.gather(*clip_tasks), narration_task)
    clips = [result[0] for result in clip_results]
    methods = [result[1] for result in clip_results]
    provider_errors = [result[2] for result in clip_results if result[2]]
    narration, narration_method, narration_report = narration_result

    fallback_used = any(method == "slideshow" for method in methods)
    await update(
        phase="captioning",
        progress=78,
        current_operation=len(clips),
        fallback_tier="slideshow" if fallback_used else None,
        message="Timing captions and checking safe areas",
        media_checks=narration_report,
        log=(
            "narration",
            "done" if narration else "warning",
            f"Narration source: {narration_method}; {narration_report['narration_coverage_percent']}% timeline coverage",
            f"Segment alignment report: {narration_report['segments']}",
        ),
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
    video_stream = next((stream for stream in media_info.get("streams", []) if stream.get("codec_type") == "video"), {})
    audio_present = any(stream.get("codec_type") == "audio" for stream in media_info.get("streams", []))
    narration_report.update(
        {
            "video_duration_seconds": float(media_info.get("format", {}).get("duration", 0)),
            "output_width": video_stream.get("width"),
            "output_height": video_stream.get("height"),
            "fps": video_stream.get("r_frame_rate"),
            "audio_present": audio_present,
        }
    )
    return {
        "video_path": final_path,
        "captions_path": vtt_path,
        "fallback_used": fallback_used,
        "methods": methods,
        "provider_errors": provider_errors,
        "media_info": media_info,
        "media_checks": narration_report,
    }
