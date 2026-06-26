from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import Settings
from .errors import CostCapError, JobNotFoundError
from .generate import execute_generation
from .schemas import (
    AuditLog,
    Estimate,
    JobStatus,
    MasterPlan,
    SegmentProgress,
    VideoOptions,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    if hasattr(value, "model_dump"):
        data = value.model_dump(mode="json")
    else:
        data = value
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)


class JobManager:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.statuses: dict[str, JobStatus] = {}
        self.tasks: dict[str, asyncio.Task] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self.recover()

    def job_dir(self, job_id: str) -> Path:
        return self.settings.output_dir / job_id

    def recover(self) -> None:
        for status_path in self.settings.output_dir.glob("*/status.json"):
            try:
                status = JobStatus.model_validate_json(status_path.read_text(encoding="utf-8"))
                if status.phase not in {"done", "failed"}:
                    status.phase = "failed"
                    status.error = "The process restarted before this job completed. Start a new generation."
                    status.message = "Interrupted by process restart"
                    status.updated_at = _now()
                    _write_json(status_path, status)
                self.statuses[status.job_id] = status
            except Exception:
                continue

    async def create(
        self,
        options: VideoOptions,
        plan: MasterPlan,
        estimate: Estimate,
        reference_files: list[tuple[str, bytes]],
        planner_fallback: bool,
    ) -> tuple[str, list[Path]]:
        job_id = uuid.uuid4().hex[:12]
        directory = self.job_dir(job_id)
        refs_dir = directory / "references"
        refs_dir.mkdir(parents=True, exist_ok=True)
        saved_refs: list[Path] = []
        for index, (filename, content) in enumerate(reference_files):
            suffix = Path(filename).suffix.lower() if Path(filename).suffix else ".jpg"
            target = refs_dir / f"reference-{index + 1}{suffix}"
            target.write_bytes(content)
            saved_refs.append(target)
        report_url = f"/api/safe-zone-report/{job_id}"
        status = JobStatus(
            job_id=job_id,
            phase="queued",
            progress=0,
            total_operations=estimate.veo_operations,
            selected_tier=options.quality,
            message="Plan ready — review the estimate to generate",
            plan_url=f"/api/plan/{job_id}",
            safe_zone_report_url=report_url,
            segments=[
                SegmentProgress(segment_id=segment.id, title=segment.title)
                for segment in plan.segments
            ],
            logs=[
                AuditLog(
                    timestamp=_now(),
                    step="planning",
                    status="warning" if planner_fallback else "done",
                    message=(
                        "Planner used the deterministic local fallback"
                        if planner_fallback
                        else "Gemini produced and validated the master plan"
                    ),
                )
            ],
        )
        self.statuses[job_id] = status
        self._locks[job_id] = asyncio.Lock()
        _write_json(directory / "options.json", options)
        _write_json(directory / "plan.json", plan)
        _write_json(directory / "estimate.json", estimate)
        _write_json(directory / "status.json", status)
        return job_id, saved_refs

    def get(self, job_id: str) -> JobStatus:
        status = self.statuses.get(job_id)
        if not status:
            status_path = self.job_dir(job_id) / "status.json"
            if not status_path.is_file():
                raise JobNotFoundError(job_id)
            status = JobStatus.model_validate_json(status_path.read_text(encoding="utf-8"))
            self.statuses[job_id] = status
        return status

    async def update(self, job_id: str, **changes: Any) -> None:
        lock = self._locks.setdefault(job_id, asyncio.Lock())
        async with lock:
            status = self.get(job_id)
            segment_id = changes.pop("segment_id", None)
            segment_status = changes.pop("segment_status", None)
            segment_progress = changes.pop("segment_progress", None)
            segment_method = changes.pop("segment_method", None)
            log = changes.pop("log", None)
            diagnostic = changes.pop("diagnostic", None)
            for name, value in changes.items():
                if value is not None and hasattr(status, name):
                    setattr(status, name, value)
            if segment_id:
                for segment in status.segments:
                    if segment.segment_id == segment_id:
                        if segment_status is not None:
                            segment.status = segment_status
                        if segment_progress is not None:
                            segment.progress = segment_progress
                        if segment_method is not None:
                            segment.method = segment_method
                        break
                completed = sum(1 for segment in status.segments if segment.status in {"done", "fallback"})
                status.current_operation = completed
                if status.phase == "generating" and status.total_operations:
                    status.progress = max(status.progress, 15 + (completed / status.total_operations) * 60)
            if log:
                step, log_status, message, *detail = log
                status.logs.append(
                    AuditLog(timestamp=_now(), step=step, status=log_status, message=message, details=detail[0] if detail else None)
                )
                status.logs = status.logs[-60:]
            if diagnostic:
                status.diagnostics.append(diagnostic)
                status.diagnostics = status.diagnostics[-40:]
            status.updated_at = _now()
            _write_json(self.job_dir(job_id) / "status.json", status)

    async def start(self, job_id: str, retry_fallback: bool = False) -> JobStatus:
        status = self.get(job_id)
        if status.phase == "done" and not (retry_fallback and status.fallback_tier):
            return status
        task = self.tasks.get(job_id)
        if task and not task.done():
            return status
        directory = self.job_dir(job_id)
        estimate = Estimate.model_validate_json((directory / "estimate.json").read_text(encoding="utf-8"))
        if estimate.estimated_cost_usd > estimate.cost_cap_usd:
            raise CostCapError(estimate.estimated_cost_usd, estimate.cost_cap_usd)
        if retry_fallback and status.phase == "done":
            status.phase = "queued"
            status.progress = 0
            status.current_operation = 0
            status.fallback_tier = None
            status.error = None
            status.video_url = None
            status.download_url = None
            status.diagnostics = []
            status.media_checks = {}
            status.message = "Retrying Veo with the corrected API contract"
            for segment in status.segments:
                segment.status = "pending"
                segment.progress = 0
                segment.method = "pending"
            _write_json(directory / "status.json", status)
        self.tasks[job_id] = asyncio.create_task(self._run(job_id), name=f"content-agent-{job_id}")
        return status

    async def _run(self, job_id: str) -> None:
        directory = self.job_dir(job_id)
        plan = MasterPlan.model_validate_json((directory / "plan.json").read_text(encoding="utf-8"))
        options = VideoOptions.model_validate_json((directory / "options.json").read_text(encoding="utf-8"))
        refs = sorted((directory / "references").glob("*"))

        async def update(**changes: Any) -> None:
            await self.update(job_id, **changes)

        await self.update(
            job_id,
            phase="queued",
            progress=2,
            message="Generation job queued",
            error=None,
            log=("generation", "running", "Accepted estimate and started generation"),
        )
        try:
            result = await execute_generation(
                job_id, directory, plan, options, refs, self.settings, update
            )
            _write_json(directory / "media_info.json", result["media_info"])
            await self.update(
                job_id,
                phase="done",
                progress=100,
                current_operation=len(plan.segments),
                eta_seconds=0,
                message="Your vertical master is ready",
                fallback_tier="slideshow" if result["fallback_used"] else None,
                video_url=f"/api/video/{job_id}",
                download_url=f"/api/video/{job_id}?download=1",
                media_checks=result["media_checks"],
                log=("delivery", "done", "Validated and published the final MP4"),
            )
        except Exception as exc:
            await self.update(
                job_id,
                phase="failed",
                message="Generation failed cleanly",
                error=str(exc)[:500],
                log=("generation", "error", "Generation stopped before delivery"),
            )
