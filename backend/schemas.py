from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


Platform = Literal["tiktok", "reels", "shorts"]
Quality = Literal["draft", "final"]
CaptionMode = Literal["burned", "preview", "none"]
AspectRatio = Literal["9:16", "16:9", "1:1"]
Resolution = Literal["480p", "720p", "1080p"]
JobPhase = Literal[
    "queued",
    "planning",
    "keyframing",
    "generating",
    "stitching",
    "captioning",
    "done",
    "failed",
]


class VideoOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idea: str = Field(min_length=8, max_length=2500)
    platform: Platform = "reels"
    long_mode: bool = True
    duration_seconds: int = Field(default=30, ge=4, le=60)
    tone: str = Field(default="Cinematic, confident", min_length=2, max_length=100)
    brand: str = Field(default="", max_length=120)
    cta: str = Field(default="Learn more", max_length=160)
    quality: Quality = "draft"
    caption_mode: CaptionMode = "burned"
    allow_fallback: bool = True
    show_safe_zone: bool = True
    template_id: str = Field(default="cinematic_story", max_length=60)
    aspect_ratio: AspectRatio = "9:16"
    resolution: Resolution = "1080p"
    fps: Literal[24] = 24

    @model_validator(mode="after")
    def enforce_long_mode(self):
        if self.duration_seconds > 8 and not self.long_mode:
            raise ValueError("Enable long mode for videos above 8 seconds")
        return self


class Segment(BaseModel):
    id: str
    index: int
    title: str
    start_seconds: float
    duration_seconds: float
    purpose: str
    visual_prompt: str
    voiceover: str
    on_screen_text: str
    transition: str = "Match cut"
    generation_method: str = "text-to-video"


class ShotGroup(BaseModel):
    id: str
    segment_ids: list[str]
    target_duration_seconds: float
    operation_count: int = 1
    strategy: str = "fresh generation"


class MasterPlan(BaseModel):
    title: str
    refined_brief: str
    creative_direction: str
    hook: str
    audience: str
    color_palette: list[str]
    music_direction: str
    narration_script: str
    segments: list[Segment]
    shot_groups: list[ShotGroup]


class Estimate(BaseModel):
    quality: Quality
    logical_segments: int
    veo_operations: int
    estimated_seconds_generated: int
    estimated_cost_usd: float
    cost_cap_usd: float
    requires_confirmation: bool = True


class Capabilities(BaseModel):
    api_key_configured: bool
    api_key_valid: bool | None = None
    ffmpeg_available: bool
    sdk_available: bool
    planner_model: str
    draft_model: str
    final_model: str
    visible_models: list[str] = Field(default_factory=list)
    video_models_visible: list[str] = Field(default_factory=list)
    fallback_ready: bool = True
    checked_at: str
    warning: str | None = None


class PlanResponse(BaseModel):
    job_id: str
    plan: MasterPlan
    estimate: Estimate
    capabilities: Capabilities


class GenerateRequest(BaseModel):
    job_id: str = Field(pattern=r"^[a-f0-9]{12}$")
    accept_estimate: bool
    retry_fallback: bool = False


class AuditLog(BaseModel):
    timestamp: str
    step: str
    status: Literal["pending", "running", "done", "warning", "error"]
    message: str
    duration_ms: int | None = None
    details: str | None = None


class PipelineDiagnostic(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    severity: Literal["info", "warning", "error"]
    stage: str
    code: str
    summary: str
    technical_detail: str
    suggested_action: str
    segment_id: str | None = None
    provider: str | None = None
    model: str | None = None


class SegmentProgress(BaseModel):
    segment_id: str
    title: str
    status: Literal["pending", "running", "done", "fallback", "failed"] = "pending"
    progress: float = 0
    method: str = "pending"


class JobStatus(BaseModel):
    job_id: str
    phase: JobPhase = "queued"
    progress: float = 0
    current_operation: int = 0
    total_operations: int = 0
    eta_seconds: int | None = None
    selected_tier: str = "draft"
    fallback_tier: str | None = None
    message: str = "Ready to generate"
    error: str | None = None
    video_url: str | None = None
    download_url: str | None = None
    plan_url: str | None = None
    safe_zone_report_url: str | None = None
    segments: list[SegmentProgress] = Field(default_factory=list)
    logs: list[AuditLog] = Field(default_factory=list)
    diagnostics: list[PipelineDiagnostic] = Field(default_factory=list)
    media_checks: dict[str, object] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SafeRect(BaseModel):
    x: int
    y: int
    width: int
    height: int


class SafeZoneItem(BaseModel):
    kind: Literal["hook", "logo", "cta", "caption"]
    text: str
    original_bbox: list[int]
    final_bbox: list[int]
    corrections: list[str] = Field(default_factory=list)
    valid: bool


class SafeZoneReport(BaseModel):
    platform: Platform
    canvas: list[int] = Field(default_factory=lambda: [1080, 1920])
    safe_rect: SafeRect
    items: list[SafeZoneItem]
    all_valid: bool
    generated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class IdeaSuggestion(BaseModel):
    title: str
    hook: str
    creative_brief: str
    tone: str
    template_id: str


class IdeaResponse(BaseModel):
    ideas: list[IdeaSuggestion]
    used_image: bool
    source: Literal["gemini", "local-fallback"]
