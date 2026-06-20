import type { Capabilities, JobStatus, PlanResponse, VideoOptions } from "@/lib/types";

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

export function startGeneration(jobId: string): Promise<{ job_id: string; status_url: string }> {
  return api("/api/generate-video", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job_id: jobId, accept_estimate: true }),
  });
}

export function getJobStatus(jobId: string, signal?: AbortSignal): Promise<JobStatus> {
  return api<JobStatus>(`/api/status/${jobId}`, { signal, cache: "no-store" });
}
