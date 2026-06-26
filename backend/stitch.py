from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .schemas import MasterPlan, VideoOptions
from .media_spec import output_dimensions


def _run(command: list[str], label: str) -> None:
    result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError(f"{label} failed: {result.stderr[-1200:]}")


def _escape_filter_path(path: Path) -> str:
    return str(path.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def _concat_line(path: Path) -> str:
    escaped = str(path.resolve()).replace("'", "'\\''")
    return f"file '{escaped}'\n"


def normalize_clip(source: Path, duration: float, target: Path, fps: int, width: int, height: int) -> Path:
    _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(source),
            "-t",
            f"{duration:.3f}",
            "-vf",
            f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},fps={fps},setsar=1,format=yuv420p",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "21",
            str(target),
        ],
        "clip normalization",
    )
    return target


def probe_video(path: Path) -> dict:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height,r_frame_rate:format=duration",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def stitch_video(
    clips: list[Path],
    plan: MasterPlan,
    options: VideoOptions,
    target: Path,
    work_dir: Path,
    narration: Path | None,
    captions: Path | None,
) -> Path:
    normalized: list[Path] = []
    width, height = output_dimensions(options)
    for index, (clip, segment) in enumerate(zip(clips, plan.segments, strict=True)):
        normalized_path = work_dir / f"normalized-{index:02d}.mp4"
        normalize_clip(clip, segment.duration_seconds, normalized_path, options.fps, width, height)
        normalized.append(normalized_path)

    concat_file = work_dir / "concat.txt"
    concat_file.write_text(
        "".join(_concat_line(path) for path in normalized),
        encoding="utf-8",
    )
    joined = work_dir / "joined.mp4"
    _run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            str(joined),
        ],
        "video concatenation",
    )

    command = ["ffmpeg", "-y", "-i", str(joined)]
    narration_input = None
    if narration and narration.is_file():
        narration_input = 1
        command.extend(["-i", str(narration)])
    bed_input = 2 if narration_input is not None else 1
    command.extend(
        [
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=110:sample_rate=48000:duration={options.duration_seconds}",
        ]
    )

    video_filter = "[0:v]"
    if captions and options.caption_mode == "burned":
        video_filter += f"subtitles='{_escape_filter_path(captions)}',"
    video_filter += "format=yuv420p[v]"
    if narration_input is not None:
        audio_filter = (
            f"[{narration_input}:a]aresample=48000,volume=1.25[narr];"
            f"[{bed_input}:a]volume=0.018[bed];"
            "[narr][bed]amix=inputs=2:duration=longest:dropout_transition=2,alimiter=limit=0.95[a]"
        )
    else:
        audio_filter = f"[{bed_input}:a]volume=0.018,alimiter=limit=0.95[a]"
    command.extend(
        [
            "-filter_complex",
            f"{video_filter};{audio_filter}",
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-t",
            str(options.duration_seconds),
            "-r",
            str(options.fps),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(target),
        ]
    )
    _run(command, "final stitch")
    return target
