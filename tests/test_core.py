from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from backend.cache import cache_key
from backend.config import Settings
from backend.generate import _veo_config, execute_generation
from backend.planner import estimate_for, local_plan
from backend.safezone import PRESETS, build_report
from backend.schemas import VideoOptions
from backend.stitch import probe_video
from backend.media_spec import output_dimensions
from backend.errors import provider_diagnostic


def options(**overrides) -> VideoOptions:
    values = {
        "idea": "Launch a compact field recorder with a tactile, cinematic product story.",
        "duration_seconds": 30,
        "platform": "reels",
        "brand": "Fieldnote",
        "cta": "Capture the moment",
    }
    values.update(overrides)
    return VideoOptions(**values)


def test_local_plan_has_exact_duration_and_logical_segments():
    plan = local_plan(options())
    assert len(plan.segments) == 4
    assert sum(segment.duration_seconds for segment in plan.segments) == 30
    assert [segment.start_seconds for segment in plan.segments] == [0, 8, 16, 23]
    assert sum(len(segment.voiceover.split()) for segment in plan.segments) >= 60


def test_long_duration_requires_long_mode():
    with pytest.raises(ValueError):
        options(duration_seconds=9, long_mode=False)


@pytest.mark.parametrize("platform", ["tiktok", "reels", "shorts"])
def test_safe_zone_report_clamps_every_item(platform: str):
    report = build_report(options(platform=platform), "A hook that fits", "A caption that fits")
    x, y, width, height = PRESETS[platform]
    assert report.all_valid
    for item in report.items:
        left, top, item_width, item_height = item.final_bbox
        assert left >= x and top >= y
        assert left + item_width <= x + width
        assert top + item_height <= y + height


def test_cache_key_is_order_independent_and_sensitive():
    assert cache_key(model="veo", prompt="one") == cache_key(prompt="one", model="veo")
    assert cache_key(model="veo", prompt="one") != cache_key(model="veo", prompt="two")


def test_cost_estimate_and_cap_are_explicit(tmp_path: Path):
    settings = Settings(
        gemini_api_key="",
        output_dir=tmp_path,
        cache_dir=tmp_path / "cache",
        veo_draft_cost_per_second=0.12,
        job_cost_cap_usd=15,
    )
    plan = local_plan(options())
    estimate = estimate_for(options(), plan, settings)
    assert estimate.veo_operations == 4
    assert estimate.estimated_seconds_generated == 32
    assert estimate.estimated_cost_usd == 3.84
    assert estimate.cost_cap_usd == 15


@pytest.mark.parametrize(
    ("aspect_ratio", "resolution", "expected"),
    [("9:16", "480p", (480, 854)), ("16:9", "720p", (1280, 720)), ("1:1", "1080p", (1080, 1080))],
)
def test_output_dimensions(aspect_ratio: str, resolution: str, expected: tuple[int, int]):
    assert output_dimensions(options(aspect_ratio=aspect_ratio, resolution=resolution)) == expected


def test_provider_diagnostic_redacts_keys():
    diagnostic = provider_diagnostic(
        RuntimeError("request failed for api_key=AQ.secret-value with invalid parameter"),
        model="veo-test",
        segment_id="seg-01",
    )
    assert "secret-value" not in diagnostic.technical_detail
    assert diagnostic.suggested_action


def test_veo_config_uses_only_documented_gemini_fields():
    config = _veo_config(options(), 8, [], "720p")
    values = config.model_dump(exclude_none=True)
    assert values["aspect_ratio"] == "9:16"
    assert values["duration_seconds"] == 8
    assert values["resolution"] == "720p"
    for unsupported in ("fps", "generate_audio", "enhance_prompt", "negative_prompt", "number_of_videos"):
        assert unsupported not in values


@pytest.mark.asyncio
async def test_full_fallback_media_pipeline(tmp_path: Path):
    settings = Settings(
        gemini_api_key="",
        output_dir=tmp_path,
        cache_dir=tmp_path / "cache",
        force_slideshow=True,
    )
    request = options(duration_seconds=4, long_mode=False, caption_mode="burned", resolution="480p")
    plan = local_plan(request)
    updates: list[dict] = []

    async def update(**changes):
        updates.append(changes)

    result = await execute_generation(
        "test-job",
        tmp_path / "job",
        plan,
        request,
        [],
        settings,
        update,
    )
    info = probe_video(result["video_path"])
    video = next(stream for stream in info["streams"] if stream["codec_type"] == "video")
    assert video["width"] == 480
    assert video["height"] == 854
    assert video["r_frame_rate"] == "24/1"
    assert any(stream["codec_type"] == "audio" for stream in info["streams"])
    assert abs(float(info["format"]["duration"]) - 4) < 0.15
    assert result["fallback_used"] is True
    assert result["media_checks"]["narration_coverage_percent"] >= 90
    assert updates
