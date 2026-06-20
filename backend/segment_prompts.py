from __future__ import annotations

from .schemas import MasterPlan, Segment, VideoOptions


def continuity_summary(plan: MasterPlan, upto_index: int) -> str:
    previous = plan.segments[max(0, upto_index - 2) : upto_index]
    if not previous:
        return "Opening shot; establish subject identity and visual language."
    return "Continuity from prior shots: " + " | ".join(
        f"{segment.title}: {segment.visual_prompt[:150]}" for segment in previous
    )


def build_segment_prompt(segment: Segment, plan: MasterPlan, options: VideoOptions) -> str:
    brand = options.brand or "unbranded subject"
    palette = ", ".join(plan.color_palette)
    return (
        f"Create a vertical 9:16 shot for segment {segment.index + 1}. {segment.visual_prompt} "
        f"Identity lock: {brand}. Visual system: {plan.creative_direction} Palette: {palette}. "
        f"{continuity_summary(plan, segment.index)} "
        "Keep the upper-middle and lower-middle composition clear for later text overlays. "
        "No titles, subtitles, logos, watermarks, UI, or spoken dialogue inside the generated footage. "
        "Include only natural ambient sound and subtle music texture."
    )

