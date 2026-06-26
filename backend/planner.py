from __future__ import annotations

import asyncio
import json
import math
import re

from .config import Settings
from .schemas import Estimate, MasterPlan, Segment, ShotGroup, VideoOptions


SYSTEM_PROMPT = """You are a senior commercial film director and Veo prompt engineer. Return a production-ready video plan.
The plan must be visually specific, achievable, paced for the exact requested duration, and use safe on-screen text.
Create exactly ceil(duration_seconds / 8) segments. Narration must remain active throughout the master: write 2.3–2.7
spoken words per second for every segment, with a fresh sentence and no repeated filler. Each visual prompt must specify
subject identity, environment, action choreography, camera/lens/movement, lighting, color, texture, continuity from the
previous shot, and a precise end frame. Avoid spoken dialogue and embedded text inside generated video.
Return JSON matching the provided schema only."""


def _words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'&-]*", text)


def local_plan(options: VideoOptions) -> MasterPlan:
    count = math.ceil(options.duration_seconds / 8)
    base = options.duration_seconds // count
    remainder = options.duration_seconds % count
    durations = [float(base + (1 if index < remainder else 0)) for index in range(count)]
    brand = options.brand.strip() or "the product"
    idea = options.idea.strip().rstrip(".")
    phrase = " ".join(_words(idea)[:9])
    hook = f"What if {phrase.lower()}?" if phrase else "Make every second matter."
    purposes = ["Pattern-breaking hook", "Problem and tension", "Reveal and proof", "Payoff and action"]
    palettes = {
        "Cinematic, confident": ["#F5F0E8", "#FF5C35", "#111318", "#6F7CFF"],
        "Playful": ["#FFEA5C", "#FF5C8A", "#70E1C8", "#171724"],
        "Minimal": ["#F7F7F2", "#101114", "#C8FF55", "#B9BCC7"],
    }
    palette = palettes.get(options.tone, ["#F5F0E8", "#FF5C35", "#111318", "#8D77FF"])
    segments: list[Segment] = []
    cursor = 0.0
    narration_parts: list[str] = []
    for index, duration in enumerate(durations):
        purpose = purposes[min(index, len(purposes) - 1)]
        if index == 0 and count > 1:
            title = "The interruption"
            voiceover = f"Imagine {idea}, unfolding with unmistakable presence. The first movement draws us closer, while every carefully framed detail establishes the world."
            text = hook
            visual = f"Immediate tactile close-up introducing {brand}; bold movement, unexpected framing, rapid visual reveal"
        elif index == count - 1:
            title = "The payoff"
            voiceover = f"Now the full idea comes together with clarity and purpose. Let the final image breathe, remember the feeling, and {options.cta.lower()}."
            text = options.cta
            visual = f"Hero payoff for {brand}, confident final composition, clear visual resolution and negative space for CTA"
        else:
            title = f"Build the story {index + 1}"
            voiceover = f"Watch how {idea} develops through motion, atmosphere, and meaningful detail. Each beat advances the story and keeps the central subject visually consistent."
            text = "See the shift"
            visual = f"A clear transformation sequence illustrating {idea}, strong subject continuity, one purposeful camera move"
        segment = Segment(
            id=f"seg-{index + 1:02d}",
            index=index,
            title=title,
            start_seconds=cursor,
            duration_seconds=duration,
            purpose=purpose,
            visual_prompt=(
                f"{visual}. {options.aspect_ratio} composition, {options.tone.lower()} tone, premium editorial lighting, "
                "realistic motion, no dialogue, no embedded text, ambient sound only."
            ),
            voiceover=voiceover,
            on_screen_text=text,
            transition="Match cut" if index else "Hard open",
            generation_method="text-to-video",
        )
        segments.append(segment)
        narration_parts.append(voiceover)
        cursor += duration
    groups = [
        ShotGroup(
            id=f"group-{index + 1:02d}",
            segment_ids=[segment.id],
            target_duration_seconds=segment.duration_seconds,
            operation_count=1,
            strategy="fresh generation with continuity keyframe",
        )
        for index, segment in enumerate(segments)
    ]
    return MasterPlan(
        title=f"{brand.title()} — {phrase[:48] or 'A vertical story'}",
        refined_brief=f"Create a {options.duration_seconds}-second {options.platform} reel about {idea}, with a {options.tone.lower()} voice and a decisive close.",
        creative_direction=f"Use the {options.template_id.replace('_', ' ')} format with purposeful camera movement, tactile detail, and a restrained {options.tone.lower()} visual system. Keep interface-safe negative space throughout.",
        hook=hook,
        audience="Mobile-first viewers who decide within the opening two seconds",
        color_palette=palette,
        music_direction="Modern percussive ambient bed with a restrained rise and clean final hit",
        narration_script=" ".join(narration_parts),
        segments=segments,
        shot_groups=groups,
    )


def _remote_plan(options: VideoOptions, settings: Settings) -> MasterPlan:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = f"{SYSTEM_PROMPT}\n\nCreative request:\n{options.model_dump_json(indent=2)}"
    response = client.models.generate_content(
        model=settings.planner_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=MasterPlan,
            temperature=0.65,
        ),
    )
    if getattr(response, "parsed", None):
        parsed = response.parsed
        return parsed if isinstance(parsed, MasterPlan) else MasterPlan.model_validate(parsed)
    return MasterPlan.model_validate(json.loads(response.text))


async def create_plan(options: VideoOptions, settings: Settings) -> tuple[MasterPlan, bool]:
    if not settings.gemini_api_key:
        return local_plan(options), True
    try:
        plan = await asyncio.wait_for(
            asyncio.to_thread(_remote_plan, options, settings),
            timeout=settings.planner_timeout_seconds,
        )
        # Normalize provider output to the exact requested duration.
        if not plan.segments:
            raise ValueError("Planner returned no segments")
        expected_segments = math.ceil(options.duration_seconds / 8)
        if len(plan.segments) != expected_segments:
            plan = local_plan(options)
            return plan, True
        total = sum(segment.duration_seconds for segment in plan.segments)
        if abs(total - options.duration_seconds) > 0.25:
            plan = local_plan(options)
            return plan, True
        narration_words = sum(len(_words(segment.voiceover)) for segment in plan.segments)
        if narration_words < options.duration_seconds * 2.0:
            plan = local_plan(options)
            return plan, True
        plan.narration_script = " ".join(segment.voiceover for segment in plan.segments)
        return plan, False
    except Exception:
        return local_plan(options), True


def estimate_for(options: VideoOptions, plan: MasterPlan, settings: Settings) -> Estimate:
    operations = sum(group.operation_count for group in plan.shot_groups)
    generated_seconds = operations * 8
    estimated = round(generated_seconds * settings.price_for_quality(options.quality), 2)
    return Estimate(
        quality=options.quality,
        logical_segments=len(plan.segments),
        veo_operations=operations,
        estimated_seconds_generated=generated_seconds,
        estimated_cost_usd=estimated,
        cost_cap_usd=settings.job_cost_cap_usd,
    )
