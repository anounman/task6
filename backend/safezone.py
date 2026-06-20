from __future__ import annotations

from .schemas import SafeRect, SafeZoneItem, SafeZoneReport, VideoOptions


PRESETS: dict[str, tuple[int, int, int, int]] = {
    "tiktok": (72, 160, 828, 1420),
    "reels": (60, 180, 860, 1420),
    "shorts": (60, 140, 860, 1420),
}


def safe_rect(platform: str) -> SafeRect:
    x, y, width, height = PRESETS[platform]
    return SafeRect(x=x, y=y, width=width, height=height)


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
    rect = safe_rect(options.platform)
    brand = options.brand or "Brand"
    candidates = [
        ("hook", hook, [84, 360, 900, 220]),
        ("logo", brand, [72, 210, 300, 88]),
        ("cta", options.cta, [140, 1320, 800, 120]),
        ("caption", caption, [100, 1480, 880, 180]),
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
        safe_rect=rect,
        items=items,
        all_valid=all(item.valid for item in items),
    )

