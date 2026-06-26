import type { Capabilities, IdeaResponse, JobStatus, PlanResponse, VideoOptions } from "@/lib/types";

async function api<T>(input: RequestInfo | URL, init?: RequestInit): Promise<T> {
  const response = await fetch(input, init);
  const contentType = response.headers.get("content-type") ?? "";
  const body = contentType.includes("application/json") ? await response.json() : null;
  if (!response.ok) {
    const message = body?.error?.message ?? `Request failed with status ${response.status}`;
    throw new Error(message);
  }
  return body as T;
}

export function getCapabilities(signal?: AbortSignal): Promise<Capabilities> {
  return api<Capabilities>("/api/capabilities", { signal, cache: "no-store" });
}

export function planVideo(options: VideoOptions, files: File[]): Promise<PlanResponse> {
  const form = new FormData();
  form.set("options", JSON.stringify(options));
  files.slice(0, 3).forEach((file) => form.append("reference_images", file));
  return api<PlanResponse>("/api/plan-video", { method: "POST", body: form });
}

export function startGeneration(jobId: string, retryFallback = false): Promise<{ job_id: string; status_url: string }> {
  return api("/api/generate-video", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job_id: jobId, accept_estimate: true, retry_fallback: retryFallback }),
  });
}

export function getJobStatus(jobId: string, signal?: AbortSignal): Promise<JobStatus> {
  return api<JobStatus>(`/api/status/${jobId}`, { signal, cache: "no-store" });
}

export function generateIdeas(context: string, file?: File): Promise<IdeaResponse> {
  const form = new FormData();
  form.set("context", context);
  if (file) form.set("reference_image", file);
  return api<IdeaResponse>("/api/generate-ideas", { method: "POST", body: form });
}
