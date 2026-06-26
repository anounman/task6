from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

from fastapi import FastAPI, File, Form, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from .capabilities import discover_capabilities
from .config import get_settings
from .errors import (
    ArtifactNotReadyError,
    ContentAgentError,
    EstimateNotAcceptedError,
    JobNotFoundError,
)
from .jobs import JobManager
from .ideas import generate_ideas
from .planner import create_plan, estimate_for
from .safezone import build_report
from .schemas import GenerateRequest, MasterPlan, PlanResponse, VideoOptions


settings = get_settings()
jobs = JobManager(settings)
app = FastAPI(title="Content Agent API", version="1.0.0")
JOB_ID = re.compile(r"^[a-f0-9]{12}$")


@app.exception_handler(ContentAgentError)
async def content_agent_error_handler(_: Request, exc: ContentAgentError):
    return JSONResponse(
        status_code=exc.http_status,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "The request contains invalid or missing fields",
                "details": exc.errors(),
            }
        },
    )


def _validate_job_id(job_id: str) -> str:
    if not JOB_ID.fullmatch(job_id):
        raise JobNotFoundError(job_id)
    return job_id


def _artifact(job_id: str, filename: str) -> Path:
    _validate_job_id(job_id)
    jobs.get(job_id)
    path = jobs.job_dir(job_id) / filename
    if not path.is_file():
        raise ArtifactNotReadyError(filename)
    return path


@app.get("/health")
async def health():
    capabilities = await discover_capabilities(settings)
    return {
        "status": "healthy" if capabilities.ffmpeg_available else "degraded",
        "service": "content-agent",
        "ffmpeg": capabilities.ffmpeg_available,
        "sdk": capabilities.sdk_available,
        "api_key_configured": capabilities.api_key_configured,
        "api_key_valid": capabilities.api_key_valid,
        "fallback_ready": capabilities.fallback_ready,
    }


@app.get("/api/capabilities")
async def capabilities():
    return await discover_capabilities(settings)


@app.post("/api/generate-ideas")
async def idea_generator(
    context: str = Form(default=""),
    reference_image: UploadFile | None = File(default=None),
):
    image: bytes | None = None
    mime_type: str | None = None
    if reference_image:
        mime_type = reference_image.content_type or ""
        if not mime_type.startswith("image/"):
            raise ContentAgentError("INVALID_REFERENCE", "Idea reference must be an image", 422)
        image = await reference_image.read()
        if len(image) > 12 * 1024 * 1024:
            raise ContentAgentError("REFERENCE_TOO_LARGE", "Idea reference must be under 12 MB", 422)
    if not context.strip() and not image:
        raise ContentAgentError("IDEA_INPUT_REQUIRED", "Add a short context or one reference image", 422)
    return await generate_ideas(context.strip(), image, mime_type, settings)


@app.post("/api/plan-video", response_model=PlanResponse)
async def plan_video(
    options: str = Form(...),
    reference_images: list[UploadFile] | None = File(default=None),
):
    try:
        parsed = VideoOptions.model_validate_json(options)
    except Exception as exc:
        raise ContentAgentError("INVALID_OPTIONS", "Video options are not valid", 422) from exc
    uploads = reference_images or []
    if len(uploads) > 3:
        raise ContentAgentError("TOO_MANY_REFERENCES", "Upload at most three reference images", 422)
    references: list[tuple[str, bytes]] = []
    for upload in uploads:
        if not (upload.content_type or "").startswith("image/"):
            raise ContentAgentError("INVALID_REFERENCE", "Reference files must be images", 422)
        content = await upload.read()
        if len(content) > 12 * 1024 * 1024:
            raise ContentAgentError("REFERENCE_TOO_LARGE", "Each reference image must be under 12 MB", 422)
        references.append((upload.filename or "reference.jpg", content))

    (plan, planner_fallback), discovered = await asyncio.gather(
        create_plan(parsed, settings), discover_capabilities(settings)
    )
    estimate = estimate_for(parsed, plan, settings)
    job_id, _ = await jobs.create(parsed, plan, estimate, references, planner_fallback)
    report = build_report(parsed, plan.hook, plan.segments[-1].voiceover)
    report_path = jobs.job_dir(job_id) / "safe_zone_report.json"
    report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return PlanResponse(job_id=job_id, plan=plan, estimate=estimate, capabilities=discovered)


@app.post("/api/generate-video")
async def generate_video(request: GenerateRequest):
    if not request.accept_estimate:
        raise EstimateNotAcceptedError()
    status = await jobs.start(request.job_id, retry_fallback=request.retry_fallback)
    return {"job_id": request.job_id, "status": status.phase, "status_url": f"/api/status/{request.job_id}"}


@app.get("/api/status/{job_id}")
async def job_status(job_id: str):
    _validate_job_id(job_id)
    return jobs.get(job_id)


@app.get("/api/plan/{job_id}")
async def get_plan(job_id: str):
    path = _artifact(job_id, "plan.json")
    return JSONResponse(json.loads(path.read_text(encoding="utf-8")))


@app.get("/api/segments/{job_id}")
async def get_segments(job_id: str):
    path = _artifact(job_id, "plan.json")
    plan = MasterPlan.model_validate_json(path.read_text(encoding="utf-8"))
    return {"job_id": job_id, "segments": plan.segments, "shot_groups": plan.shot_groups}


@app.get("/api/safe-zone-report/{job_id}")
async def safe_zone_report(job_id: str):
    path = _artifact(job_id, "safe_zone_report.json")
    return JSONResponse(json.loads(path.read_text(encoding="utf-8")))


@app.get("/api/captions/{job_id}")
async def captions_file(job_id: str):
    path = _artifact(job_id, "captions.vtt")
    return FileResponse(path, media_type="text/vtt", filename=f"content-agent-{job_id}.vtt")


@app.get("/api/video/{job_id}")
async def video_file(job_id: str, download: bool = Query(False)):
    path = _artifact(job_id, "final.mp4")
    disposition = "attachment" if download else "inline"
    return FileResponse(
        path,
        media_type="video/mp4",
        filename=f"content-agent-{job_id}.mp4",
        content_disposition_type=disposition,
        headers={"Accept-Ranges": "bytes", "Cache-Control": "private, max-age=3600"},
    )


if settings.ui_out_dir.is_dir() and (settings.ui_out_dir / "index.html").is_file():
    app.mount("/", StaticFiles(directory=settings.ui_out_dir, html=True), name="studio")
