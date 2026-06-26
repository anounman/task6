from __future__ import annotations

import asyncio
import json

from pydantic import BaseModel

from .config import Settings
from .schemas import IdeaResponse, IdeaSuggestion


TEMPLATES = [
    ("cinematic_story", "Cinematic reveal"),
    ("product_launch", "Product launch"),
    ("ugc_testimonial", "Authentic testimonial"),
    ("fashion_drop", "Fashion drop"),
    ("food_closeup", "Sensory close-up"),
    ("app_demo", "Fast app demo"),
    ("travel_postcard", "Travel postcard"),
    ("event_promo", "Event countdown"),
    ("educational", "Explain in seconds"),
    ("minimalist_brand", "Minimal brand film"),
]


class IdeaBatch(BaseModel):
    ideas: list[IdeaSuggestion]


def local_ideas(context: str, used_image: bool) -> IdeaResponse:
    subject = context.strip() or "the subject shown in the reference image"
    angles = [
        ("cinematic_story", "The impossible first frame", "Open on one visually impossible detail, reveal the full subject through a controlled camera move, then finish on a memorable emotional payoff."),
        ("product_launch", "Problem, ritual, payoff", "Begin with a familiar frustration, turn the solution into a tactile ritual, and land on one clear proof moment with a decisive call to action."),
        ("ugc_testimonial", "I did not expect this", "Use a candid first-person discovery, show three believable details that changed the experience, and close with an honest recommendation."),
        ("minimalist_brand", "One object, three transformations", "Keep the frame minimal while light, texture, and motion transform the same hero subject across three precise visual chapters."),
        ("educational", "Three things you missed", "Use a curiosity-led hook, explain three visually demonstrable facts, and end with a practical takeaway viewers can remember."),
    ]
    return IdeaResponse(
        ideas=[
            IdeaSuggestion(
                title=title,
                hook=hook,
                creative_brief=f"Create a 30-second story about {subject}. {body} Preserve the reference image's defining identity and avoid generic stock imagery.",
                tone="Cinematic, confident" if index in {0, 3} else "Energetic",
                template_id=template_id,
            )
            for index, (template_id, title, body) in enumerate(angles)
            for hook in [f"What if {subject[:70]} could stop the scroll in two seconds?"]
        ],
        used_image=used_image,
        source="local-fallback",
    )


def _remote_ideas(context: str, image: bytes | None, mime_type: str | None, settings: Settings) -> IdeaResponse:
    from google import genai
    from google.genai import types

    prompt = f"""Act as a senior social-video creative strategist. Study the optional reference image and context below.
Return exactly five distinct, specific creative concepts that can be pasted directly into a video-generation brief.
Each concept needs a scroll-stopping hook, a detailed 30-second creative brief, a tone, and one template_id from:
{', '.join(template for template, _ in TEMPLATES)}.
Avoid generic advice. Mention subject action, setting, visual progression, camera language, and final payoff.

Context: {context or 'Use the reference image as the primary subject.'}"""
    contents: list[object] = [prompt]
    if image:
        contents.append(types.Part.from_bytes(data=image, mime_type=mime_type or "image/jpeg"))
    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.generate_content(
        model=settings.planner_model,
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=IdeaBatch,
            temperature=0.9,
        ),
    )
    parsed = response.parsed if getattr(response, "parsed", None) else IdeaBatch.model_validate(json.loads(response.text))
    batch = parsed if isinstance(parsed, IdeaBatch) else IdeaBatch.model_validate(parsed)
    if len(batch.ideas) != 5:
        raise ValueError("Idea generator did not return exactly five concepts")
    return IdeaResponse(ideas=batch.ideas, used_image=bool(image), source="gemini")


async def generate_ideas(context: str, image: bytes | None, mime_type: str | None, settings: Settings) -> IdeaResponse:
    if not settings.gemini_api_key:
        return local_ideas(context, bool(image))
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_remote_ideas, context, image, mime_type, settings),
            timeout=settings.planner_timeout_seconds,
        )
    except Exception:
        return local_ideas(context, bool(image))

