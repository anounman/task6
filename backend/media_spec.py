from __future__ import annotations

from .schemas import VideoOptions


DIMENSIONS: dict[tuple[str, str], tuple[int, int]] = {
    ("9:16", "480p"): (480, 854),
    ("9:16", "720p"): (720, 1280),
    ("9:16", "1080p"): (1080, 1920),
    ("16:9", "480p"): (854, 480),
    ("16:9", "720p"): (1280, 720),
    ("16:9", "1080p"): (1920, 1080),
    ("1:1", "480p"): (480, 480),
    ("1:1", "720p"): (720, 720),
    ("1:1", "1080p"): (1080, 1080),
}


def output_dimensions(options: VideoOptions) -> tuple[int, int]:
    return DIMENSIONS[(options.aspect_ratio, options.resolution)]


def veo_aspect_ratio(options: VideoOptions) -> str:
    return options.aspect_ratio if options.aspect_ratio in {"9:16", "16:9"} else "9:16"


def veo_resolution(options: VideoOptions) -> str:
    if options.quality == "final" and options.resolution == "1080p":
        return "1080p"
    return "720p"

