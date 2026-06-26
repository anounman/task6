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
    return f"""Generate one polished commercial-film shot. This is shot {segment.index + 1} of {len(plan.segments)}.

NARRATIVE OBJECTIVE: {segment.purpose}. {segment.visual_prompt}
SUBJECT IDENTITY: Lock the same recognizable subject, wardrobe, materials, proportions, color markings, and defining details across every frame. Brand/subject context: {brand}.
ACTION CHOREOGRAPHY: Begin with a readable pose, perform one physically plausible primary action, then settle into a clean end frame that can cut naturally into the next shot. Avoid random secondary motion.
ENVIRONMENT: Build a coherent, photoreal location with grounded contact shadows, correct reflections, realistic depth, and no morphing background objects.
CAMERA: One intentional cinematic movement only; stable horizon, natural parallax, consistent lens perspective, controlled motion blur, no sudden zooms or camera teleportation.
LIGHTING AND COLOR: {options.tone}. Use motivated key light, shaped contrast, natural skin/material response, palette {palette}, premium texture, and highlight roll-off.
CONTINUITY: {continuity_summary(plan, segment.index)} Preserve screen direction and finish on a composition that supports the next transition: {segment.transition}.
FORMAT: Compose for {options.aspect_ratio}. Delivery will be {options.resolution} at 24 fps. Keep important action inside the central safe area and reserve clean negative space for later captions.
AUDIO: Natural location ambience and subtle musical texture only. No speech, lip-sync, narration, or intelligible voices in generated footage; narration is added separately.
NEGATIVE CONSTRAINTS: No text, captions, logos, watermarks, UI, extra fingers or limbs, duplicate subjects, identity drift, face deformation, flicker, melting geometry, jump cuts, or temporal discontinuity.
""".strip()
