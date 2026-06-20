from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from .schemas import MasterPlan, Segment, VideoOptions


FONT_BOLD_CANDIDATES = [
    "/System/Library/Fonts/SFNSRounded.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
FONT_REGULAR_CANDIDATES = [
    "/System/Library/Fonts/SFNS.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def _hex_color(value: str, fallback: str) -> str:
    return value if len(value) == 7 and value.startswith("#") else fallback


def create_keyframe(
    segment: Segment,
    plan: MasterPlan,
    options: VideoOptions,
    target: Path,
    reference: Path | None = None,
) -> Path:
    width, height = 1080, 1920
    colors = plan.color_palette or ["#111318", "#FF5C35"]
    background = _hex_color(colors[2] if len(colors) > 2 else colors[0], "#111318")
    accent = _hex_color(colors[1] if len(colors) > 1 else "#FF5C35", "#FF5C35")
    image = Image.new("RGB", (width, height), background)

    if reference and reference.is_file():
        with Image.open(reference) as source:
            source = ImageOps.exif_transpose(source).convert("RGB")
            source = ImageOps.fit(source, (width, height), method=Image.Resampling.LANCZOS)
            source = ImageEnhance.Contrast(source).enhance(1.08)
            source = ImageEnhance.Color(source).enhance(0.85)
            image.paste(source)
            overlay = Image.new("RGBA", (width, height), (7, 10, 18, 0))
            overlay_draw = ImageDraw.Draw(overlay)
            overlay_draw.rectangle((0, 0, width, height), fill=(8, 10, 16, 90))
            overlay_draw.rectangle((0, height * 0.54, width, height), fill=(8, 10, 16, 170))
            image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
    else:
        glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow)
        glow_draw.ellipse((-160, 80, 930, 1170), fill=accent + "A0")
        glow = glow.filter(ImageFilter.GaussianBlur(145))
        image = Image.alpha_composite(image.convert("RGBA"), glow).convert("RGB")
        draw = ImageDraw.Draw(image)
        for offset in range(-500, 1700, 180):
            draw.line((offset, 0, offset + 1200, height), fill=(255, 255, 255, 18), width=2)

    draw = ImageDraw.Draw(image)
    eyebrow_font = _font(FONT_BOLD_CANDIDATES, 34)
    title_font = _font(FONT_BOLD_CANDIDATES, 80)
    body_font = _font(FONT_REGULAR_CANDIDATES, 36)
    brand = (options.brand or "CONTENT AGENT").upper()
    draw.rounded_rectangle((72, 112, 430, 182), radius=35, fill=accent)
    draw.text((105, 128), brand[:18], font=eyebrow_font, fill="#0D0F14")
    y = 1110
    for line in textwrap.wrap(segment.title, width=19)[:3]:
        draw.text((76, y), line, font=title_font, fill="#F8F5EF")
        y += 92
    summary = textwrap.wrap(segment.purpose, width=40)[:3]
    y += 28
    for line in summary:
        draw.text((80, y), line, font=body_font, fill="#D4D2CC")
        y += 50
    draw.text((80, 1780), f"{segment.start_seconds:04.1f}s  /  {segment.duration_seconds:02.0f}s", font=eyebrow_font, fill=accent)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, quality=94)
    return target

