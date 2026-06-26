// Shared contract between UI and backend. Keep in sync with Flask/FastAPI side.

export type Role = "user" | "assistant";

export interface Message {
  id: string;
  role: Role;
  content: string;
}

export type TraceStatus = "pending" | "running" | "done" | "warning" | "error";

export interface TraceStep {
  step: string; // machine id, e.g. "file_extraction"
  label?: string; // human label; falls back to prettified step
  status: TraceStatus;
  message?: string;
  durationMs?: number;
  details?: string;
}

// ---- Artifacts -----------------------------------------------------------
// Discriminated union by `artifact_type`. Add new product artifacts here.

export interface InvoiceAssignment {
  line_item: string;
  team: string;
  amount: number;
  confidence: number;
  reason: string;
}
export interface InvoiceArtifact {
  artifact_type: "invoice";
  invoice_id: string;
  vendor: string;
  total_amount: number;
  currency: string;
  assignments: InvoiceAssignment[];
  team_totals: Record<string, number>;
  requires_human_review: boolean;
}

export interface CandidateArtifact {
  artifact_type: "candidate";
  name: string;
  role?: string;
  summary: string;
  match_score?: number;
  strengths?: string[];
  concerns?: string[];
  skills?: string[];
}

export interface VideoScene {
  time_range: string;
  prompt: string;
  voiceover?: string;
}
export interface VideoArtifact {
  artifact_type: "video";
  title: string;
  status: string;
  video_url: string;
  scenes: VideoScene[];
}

export interface TableArtifact {
  artifact_type: "table";
  title?: string;
  columns: string[];
  rows: (string | number)[][];
}

export interface MarkdownArtifact {
  artifact_type: "markdown" | "text";
  title?: string;
  content: string;
}

export interface ImageArtifact {
  artifact_type: "image";
  title?: string;
  url: string;
}

export interface JsonArtifact {
  artifact_type: "json";
  title?: string;
  data: unknown;
}

// Fallback for anything not modeled above.
export interface GenericArtifact {
  artifact_type: string;
  title?: string;
  data?: unknown;
  [k: string]: unknown;
}

export type Artifact =
  | InvoiceArtifact
  | CandidateArtifact
  | VideoArtifact
  | TableArtifact
  | MarkdownArtifact
  | ImageArtifact
  | JsonArtifact
  | GenericArtifact;

// ---- Evaluation ----------------------------------------------------------
export interface Evaluation {
  input_parsed?: boolean;
  files_processed?: boolean;
  prompt_injection_checked?: boolean;
  output_schema_valid?: boolean;
  edge_cases_checked?: boolean;
  confidence_score?: number; // 0..1
  human_review_needed?: boolean;
  errors?: string[];
  warnings?: string[];
}

// ---- Stream events (NDJSON / SSE) ---------------------------------------
export type StreamEvent =
  | { type: "trace"; step: string; status: TraceStatus; message?: string; durationMs?: number; details?: string; label?: string }
  | { type: "partial"; content: string }
  | { type: "artifact"; artifact_type: string; data?: unknown; [k: string]: unknown }
  | { type: "evaluation"; data: Evaluation }
  | { type: "human_review"; required: boolean; reason?: string }
  | { type: "done" }
  | { type: "error"; message: string };

export type ReviewStatus = "none" | "approved" | "rejected" | "needs_review";

// ---- Content Agent -------------------------------------------------------
export type VideoPlatform = "tiktok" | "reels" | "shorts";
export type VideoQuality = "draft" | "final";
export type CaptionMode = "burned" | "preview" | "none";
export type AspectRatio = "9:16" | "16:9" | "1:1";
export type Resolution = "480p" | "720p" | "1080p";
export type JobPhase =
  | "queued"
  | "planning"
  | "keyframing"
  | "generating"
  | "stitching"
  | "captioning"
  | "done"
  | "failed";

export interface VideoOptions {
  idea: string;
  platform: VideoPlatform;
  duration_seconds: number;
  tone: string;
  brand: string;
  cta: string;
  quality: VideoQuality;
  caption_mode: CaptionMode;
  allow_fallback: boolean;
  show_safe_zone: boolean;
  long_mode: boolean;
  template_id: string;
  aspect_ratio: AspectRatio;
  resolution: Resolution;
  fps: 24;
}

export interface ContentSegment {
  id: string;
  index: number;
  title: string;
  start_seconds: number;
  duration_seconds: number;
  purpose: string;
  visual_prompt: string;
  voiceover: string;
  on_screen_text: string;
  transition: string;
  generation_method: string;
}

export interface ShotGroup {
  id: string;
  segment_ids: string[];
  target_duration_seconds: number;
  operation_count: number;
  strategy: string;
}

export interface MasterPlan {
  title: string;
  refined_brief: string;
  creative_direction: string;
  hook: string;
  audience: string;
  color_palette: string[];
  music_direction: string;
  narration_script: string;
  segments: ContentSegment[];
  shot_groups: ShotGroup[];
}

export interface Estimate {
  quality: VideoQuality;
  logical_segments: number;
  veo_operations: number;
  estimated_seconds_generated: number;
  estimated_cost_usd: number;
  cost_cap_usd: number;
  requires_confirmation: boolean;
}

export interface Capabilities {
  api_key_configured: boolean;
  api_key_valid: boolean | null;
  ffmpeg_available: boolean;
  sdk_available: boolean;
  planner_model: string;
  draft_model: string;
  final_model: string;
  visible_models: string[];
  video_models_visible: string[];
  fallback_ready: boolean;
  checked_at: string;
  warning?: string | null;
}

export interface PlanResponse {
  job_id: string;
  plan: MasterPlan;
  estimate: Estimate;
  capabilities: Capabilities;
}

export interface SegmentProgress {
  segment_id: string;
  title: string;
  status: "pending" | "running" | "done" | "fallback" | "failed";
  progress: number;
  method: string;
}

export interface JobStatus {
  job_id: string;
  phase: JobPhase;
  progress: number;
  current_operation: number;
  total_operations: number;
  eta_seconds?: number | null;
  selected_tier: string;
  fallback_tier?: string | null;
  message: string;
  error?: string | null;
  video_url?: string | null;
  download_url?: string | null;
  plan_url?: string | null;
  safe_zone_report_url?: string | null;
  segments: SegmentProgress[];
  logs: Array<{
    timestamp: string;
    step: string;
    status: TraceStatus;
    message: string;
    duration_ms?: number | null;
    details?: string | null;
  }>;
  diagnostics: Array<{
    timestamp: string;
    severity: "info" | "warning" | "error";
    stage: string;
    code: string;
    summary: string;
    technical_detail: string;
    suggested_action: string;
    segment_id?: string | null;
    provider?: string | null;
    model?: string | null;
  }>;
  media_checks: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface IdeaSuggestion {
  title: string;
  hook: string;
  creative_brief: string;
  tone: string;
  template_id: string;
}

export interface IdeaResponse {
  ideas: IdeaSuggestion[];
  used_image: boolean;
  source: "gemini" | "local-fallback";
}
