from __future__ import annotations

import asyncio
import shutil
from datetime import datetime, timezone
from functools import lru_cache

from .config import Settings, get_settings
from .schemas import Capabilities


@lru_cache(maxsize=1)
def sdk_available() -> bool:
    try:
        from google import genai  # noqa: F401
        return True
    except ImportError:
        return False


def _list_models(settings: Settings) -> tuple[bool | None, list[str], str | None]:
    if not settings.gemini_api_key:
        return None, [], "No API key configured; local slideshow mode is ready."
    if not sdk_available():
        return None, [], "google-genai is not installed; local slideshow mode is ready."
    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        models = sorted({model.name.removeprefix("models/") for model in client.models.list()})
        return True, models, None
    except Exception as exc:  # provider messages are kept out of the API response
        name = type(exc).__name__
        return False, [], f"Model discovery failed ({name}); local slideshow mode remains available."


async def discover_capabilities(settings: Settings | None = None) -> Capabilities:
    settings = settings or get_settings()
    valid, visible, warning = await asyncio.to_thread(_list_models, settings)
    return Capabilities(
        api_key_configured=bool(settings.gemini_api_key),
        api_key_valid=valid,
        ffmpeg_available=shutil.which("ffmpeg") is not None,
        sdk_available=sdk_available(),
        planner_model=settings.planner_model,
        draft_model=settings.veo_draft_model,
        final_model=settings.veo_final_model,
        visible_models=visible[:200],
        video_models_visible=[name for name in visible if "veo" in name.lower()],
        fallback_ready=shutil.which("ffmpeg") is not None,
        checked_at=datetime.now(timezone.utc).isoformat(),
        warning=warning,
    )

