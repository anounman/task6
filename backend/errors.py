from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ContentAgentError(Exception):
    code: str
    message: str
    http_status: int = 400

    def __str__(self) -> str:
        return self.message


class JobNotFoundError(ContentAgentError):
    def __init__(self, job_id: str):
        super().__init__("JOB_NOT_FOUND", f"Job {job_id} was not found", 404)


class ArtifactNotReadyError(ContentAgentError):
    def __init__(self, artifact: str):
        super().__init__("ARTIFACT_NOT_READY", f"{artifact} is not available yet", 404)


class EstimateNotAcceptedError(ContentAgentError):
    def __init__(self):
        super().__init__("ESTIMATE_NOT_ACCEPTED", "Accept the cost estimate before generation", 409)


class CostCapError(ContentAgentError):
    def __init__(self, estimate: float, cap: float):
        super().__init__(
            "COST_CAP_EXCEEDED",
            f"Estimated cost ${estimate:.2f} exceeds the ${cap:.2f} job cap",
            422,
        )


def clean_provider_error(exc: Exception) -> ContentAgentError:
    text = str(exc).lower()
    if "quota" in text or "resource_exhausted" in text or "429" in text:
        return ContentAgentError("PROVIDER_QUOTA", "The video provider quota is currently unavailable", 503)
    if "safety" in text or "blocked" in text:
        return ContentAgentError("PROVIDER_SAFETY", "The provider rejected this segment for safety reasons", 422)
    if "timeout" in text or "deadline" in text:
        return ContentAgentError("PROVIDER_TIMEOUT", "The provider operation timed out", 504)
    if "api key" in text or "permission" in text or "403" in text or "401" in text:
        return ContentAgentError("PROVIDER_ACCESS", "The configured key cannot access this model", 503)
    return ContentAgentError("PROVIDER_ERROR", "The video provider could not complete the operation", 503)

