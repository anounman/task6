from __future__ import annotations

import re
from pathlib import Path

from .schemas import MasterPlan, VideoOptions
from .media_spec import output_dimensions


def _ass_time(seconds: float) -> str:
    centiseconds = int(round(seconds * 100))
    hours, remainder = divmod(centiseconds, 360000)
    minutes, remainder = divmod(remainder, 6000)
    secs, cs = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def _vtt_time(seconds: float) -> str:
    milliseconds = int(round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3600000)
    minutes, remainder = divmod(remainder, 60000)
    secs, ms = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"


def _escape_ass(text: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    return clean.replace("{", "(").replace("}", ")")


def create_caption_files(plan: MasterPlan, options: VideoOptions, directory: Path) -> tuple[Path, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    ass = directory / "captions.ass"
    vtt = directory / "captions.vtt"
    width, height = output_dimensions(options)
    scale = height / 1920
    bottom_margin = round({"tiktok": 380, "reels": 360, "shorts": 400}[options.platform] * scale) if options.aspect_ratio == "9:16" else round(height * 0.08)
    font_size = max(24, round(64 * scale))
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},&H00FFFFFF,&H000000FF,&H00111116,&H78000000,-1,0,0,0,100,100,0,0,1,5,0,2,40,40,{bottom_margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []
    vtt_blocks = ["WEBVTT", ""]
    for index, segment in enumerate(plan.segments, 1):
        start = segment.start_seconds
        end = min(start + segment.duration_seconds, options.duration_seconds)
        text = _escape_ass(segment.voiceover)
        events.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Default,,0,0,0,,{text}")
        vtt_blocks.extend(
            [
                str(index),
                f"{_vtt_time(start)} --> {_vtt_time(end)}",
                re.sub(r"\s+", " ", segment.voiceover).strip(),
                "",
            ]
        )
    ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    vtt.write_text("\n".join(vtt_blocks), encoding="utf-8")
    return ass, vtt
