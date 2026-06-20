// ============================================================================
// TASK CONFIG — edit this file to adapt the UI for a new company task.
// All task-specific labels, feature flags, and endpoint live here.
// Do not scatter task labels across components.
// ============================================================================

export const TASK_CONFIG = {
  /** Displayed in the header and used as the browser <title>. */
  projectName: "Framecraft",

  /** Model badge in the header. */
  modelLabel: "Gemini + Veo",

  /** Sent as `task_id` in the POST /api/run request. */
  taskId: "default_agent",

  /** Page title (currently used for context; projectName drives the <title> tag). */
  title: "Content Agent Studio",

  /** Empty-state subtitle in the chat area. Also used as <meta description>. */
  subtitle:
    "Plan, generate, caption, and deliver vertical campaign videos from one creative brief.",

  /** Textarea placeholder in the composer. */
  placeholder: "Describe the company problem or upload files…",

  /**
   * Pre-fills the composer when "Sample input" is clicked.
   * Empty string = button is hidden.
   */
  sampleInput: "",

  /** Backend endpoint. Override with NEXT_PUBLIC_API_URL env var. */
  backendPath: "/api/run",

  // --------------------------------------------------------------------------
  // Feature flags — toggle panels on/off per task.
  // Panels can also be shown dynamically when the backend sends the relevant
  // event (evaluation event → evaluation panel; human_review event → review
  // controls), regardless of these flags.
  // --------------------------------------------------------------------------
  features: {
    /** Show the agent trace panel. Almost always true. */
    showTracePanel: true,

    /** Show the artifact/result panel. */
    showArtifactPanel: true,

    /**
     * Show the evaluation panel.
     * Also shown automatically when an `evaluation` event is received.
     * Set to false to hide it unless the backend sends an evaluation event.
     */
    showEvaluationPanel: true,

    /**
     * Show human review controls (Approve / Reject / Needs review).
     * Also shown automatically when:
     *   - a `human_review` event with `required: true` is received, or
     *   - evaluation.human_review_needed === true, or
     *   - artifact.requires_human_review === true.
     * Set to false to hide controls unless triggered by backend data.
     */
    showHumanReviewControls: false,

    /** Allow multiple files in the upload area. */
    allowMultipleFiles: true,

    /** Fall back to mock streaming when the backend is unreachable. */
    enableMockMode: true,
  },

  // --------------------------------------------------------------------------
  // Labels — override default empty-state / button text per task.
  // --------------------------------------------------------------------------
  labels: {
    runButton: "Run agent",
    emptyArtifactText: "Result appears here after the run.",
    emptyEvaluationText: "No evaluation yet.",
    emptyTraceText: "No activity yet.",
  },
};
