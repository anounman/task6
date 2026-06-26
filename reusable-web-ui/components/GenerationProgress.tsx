import { Check, CircleDashed, Loader2, TriangleAlert } from "lucide-react";
import type { JobStatus, TraceStep } from "@/lib/types";
import { AgentTrace } from "@/components/AgentTrace";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { ApiDebugPanel } from "@/components/ApiDebugPanel";

const phases = ["keyframing", "generating", "captioning", "stitching", "done"] as const;

export function GenerationProgress({ status }: { status: JobStatus }) {
  const activeIndex = phases.indexOf(status.phase as (typeof phases)[number]);
  const steps: TraceStep[] = status.logs.map((log) => ({
    step: log.step,
    status: log.status,
    message: log.message,
    durationMs: log.duration_ms ?? undefined,
    details: log.details ?? undefined,
  }));
  return (
    <div className="grid gap-5 lg:grid-cols-[1.35fr_0.65fr]">
      <div className="rounded-2xl border border-border bg-surface p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="section-kicker">Production run</p>
            <h3 className="mt-2 text-2xl font-semibold tracking-[-0.04em]">{status.message}</h3>
          </div>
          <div className="text-right">
            <span className="font-mono text-3xl font-medium">{Math.round(status.progress)}%</span>
            <p className="mt-1 text-[10px] uppercase tracking-widest text-muted">master progress</p>
          </div>
        </div>
        <div className="mt-6 h-1.5 overflow-hidden rounded-full bg-border">
          <div className="h-full rounded-full bg-accent transition-all duration-700" style={{ width: `${status.progress}%` }} />
        </div>
        <div className="mt-6 grid grid-cols-5 gap-2">
          {phases.map((phase, index) => {
            const complete = activeIndex > index || status.phase === "done";
            const active = activeIndex === index && status.phase !== "done";
            return (
              <div key={phase} className="min-w-0">
                <div className={cn("mb-2 flex h-8 w-8 items-center justify-center rounded-full border", complete ? "border-accent bg-accent text-bg" : active ? "border-accent text-accent" : "border-border text-muted") }>
                  {complete ? <Check size={14} /> : active ? <Loader2 size={14} className="animate-spin" /> : <CircleDashed size={14} />}
                </div>
                <p className="truncate text-[9px] font-medium uppercase tracking-wider text-muted">{phase}</p>
              </div>
            );
          })}
        </div>
        <div className="mt-6 grid gap-3 sm:grid-cols-2">
          {status.segments.map((segment, index) => (
            <div key={segment.segment_id} className="rounded-xl border border-border bg-bg/55 p-3">
              <div className="flex items-center justify-between gap-2">
                <p className="truncate text-xs font-semibold">{String(index + 1).padStart(2, "0")} · {segment.title}</p>
                {segment.status === "fallback" ? <Badge tone="warning">Fallback</Badge> : null}
              </div>
              <div className="mt-3 h-1 overflow-hidden rounded-full bg-border">
                <div className={cn("h-full transition-all", segment.status === "fallback" ? "bg-amber-400" : "bg-accent")} style={{ width: `${segment.progress}%` }} />
              </div>
              <p className="mt-2 truncate font-mono text-[9px] uppercase tracking-wider text-muted">{segment.method}</p>
            </div>
          ))}
        </div>
        {status.error ? (
          <div className="mt-5 flex gap-3 rounded-xl border border-red-500/25 bg-red-500/8 p-4 text-sm text-red-200">
            <TriangleAlert size={18} className="shrink-0" /> {status.error}
          </div>
        ) : null}
      </div>
      <div className="space-y-5">
      <div className="rounded-2xl border border-border bg-surface p-5">
        <div className="mb-4 flex items-center justify-between">
          <p className="section-kicker">Agent trace</p>
          <Badge tone={status.fallback_tier ? "warning" : "accent"}>{status.fallback_tier ?? status.selected_tier}</Badge>
        </div>
        <AgentTrace steps={steps} emptyText="Waiting for the first operation…" />
      </div>
      <ApiDebugPanel status={status} />
      </div>
    </div>
  );
}
