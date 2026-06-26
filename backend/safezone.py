from __future__ import annotations

from .schemas import SafeRect, SafeZoneItem, SafeZoneReport, VideoOptions
from .media_spec import output_dimensions


PRESETS: dict[str, tuple[int, int, int, int]] = {
    "tiktok": (72, 160, 828, 1420),
    "reels": (60, 180, 860, 1420),
    "shorts": (60, 140, 860, 1420),
}


def safe_rect(platform: str, canvas: tuple[int, int] = (1080, 1920), aspect_ratio: str = "9:16") -> SafeRect:
    if aspect_ratio != "9:16":
        width, height = canvas
        margin_x, margin_y = round(width * 0.06), round(height * 0.08)
        return SafeRect(x=margin_x, y=margin_y, width=width - 2 * margin_x, height=height - 2 * margin_y)
    x, y, width, height = PRESETS[platform]
    canvas_width, canvas_height = canvas
    sx, sy = canvas_width / 1080, canvas_height / 1920
    return SafeRect(x=round(x * sx), y=round(y * sy), width=round(width * sx), height=round(height * sy))


def _clamp_bbox(bbox: list[int], rect: SafeRect) -> tuple[list[int], list[str]]:
    x, y, width, height = bbox
    corrections: list[str] = []
    width = min(width, rect.width)
    height = min(height, rect.height)
    clamped_x = max(rect.x, min(x, rect.x + rect.width - width))
    clamped_y = max(rect.y, min(y, rect.y + rect.height - height))
    if width != bbox[2]:
        corrections.append("wrapped to safe width")
    if height != bbox[3]:
        corrections.append("reduced to safe height")
    if clamped_x != x or clamped_y != y:
        corrections.append("repositioned inside safe zone")
    return [clamped_x, clamped_y, width, height], corrections


def build_report(options: VideoOptions, hook: str, caption: str) -> SafeZoneReport:
    canvas = output_dimensions(options)
    rect = safe_rect(options.platform, canvas, options.aspect_ratio)
    sx, sy = canvas[0] / 1080, canvas[1] / 1920
    brand = options.brand or "Brand"
    candidates = [
        ("hook", hook, [round(84*sx), round(360*sy), round(900*sx), round(220*sy)]),
        ("logo", brand, [round(72*sx), round(210*sy), round(300*sx), round(88*sy)]),
        ("cta", options.cta, [round(140*sx), round(1320*sy), round(800*sx), round(120*sy)]),
        ("caption", caption, [round(100*sx), round(1480*sy), round(880*sx), round(180*sy)]),
    ]
    items: list[SafeZoneItem] = []
    for kind, text, bbox in candidates:
        final, corrections = _clamp_bbox(bbox, rect)
        valid = (
            final[0] >= rect.x
            and final[1] >= rect.y
            and final[0] + final[2] <= rect.x + rect.width
            and final[1] + final[3] <= rect.y + rect.height
        )
        items.append(
            SafeZoneItem(
                kind=kind,
                text=text,
                original_bbox=bbox,
                final_bbox=final,
                corrections=corrections,
                valid=valid,
            )
        )
    return SafeZoneReport(
        platform=options.platform,
        canvas=list(canvas),
        safe_rect=rect,
        items=items,
        all_valid=all(item.valid for item in items),
    )
