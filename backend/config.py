from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    planner_model: str = "gemini-2.5-flash"
    keyframe_model: str = "gemini-2.5-flash-image"
    tts_model: str = "gemini-2.5-flash-preview-tts"
    veo_draft_model: str = "veo-3.1-fast-generate-preview"
    veo_final_model: str = "veo-3.1-generate-preview"
    veo_economy_model: str = "veo-3.1-fast-generate-preview"

    max_concurrent_generations: int = 2
    api_requests_per_minute: int = 10
    operation_timeout_seconds: int = 900
    planner_timeout_seconds: int = 45
    job_cost_cap_usd: float = 15.0
    veo_draft_cost_per_second: float = 0.12
    veo_final_cost_per_second: float = 0.40
    veo_economy_cost_per_second: float = 0.08

    output_dir: Path = ROOT_DIR / "outputs"
    cache_dir: Path = ROOT_DIR / "outputs" / "_cache"
    allow_slideshow_fallback: bool = True
    force_slideshow: bool = False

    @property
    def ui_out_dir(self) -> Path:
        return ROOT_DIR / "reusable-web-ui" / "out"

    def ensure_directories(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def model_for_quality(self, quality: str) -> str:
        return self.veo_final_model if quality == "final" else self.veo_draft_model

    def price_for_quality(self, quality: str) -> float:
        return self.veo_final_cost_per_second if quality == "final" else self.veo_draft_cost_per_second


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings

