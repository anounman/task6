import type { MasterPlan } from "@/lib/types";

export function SegmentTimeline({ plan }: { plan: MasterPlan }) {
  const duration = plan.segments.reduce((sum, segment) => sum + segment.duration_seconds, 0);
  return (
    <div className="overflow-hidden rounded-2xl border border-border bg-bg/45 p-4">
      <div className="mb-3 flex items-center justify-between text-[11px] font-mono text-muted">
        <span>00:00</span>
        <span>{duration.toFixed(0)} SEC MASTER</span>
      </div>
      <div className="flex h-20 gap-1.5">
        {plan.segments.map((segment, index) => (
          <div
            key={segment.id}
            style={{ width: `${(segment.duration_seconds / duration) * 100}%` }}
            className="relative min-w-0 overflow-hidden rounded-lg border border-accent/15 bg-accent/10 p-2.5"
          >
            <div className="absolute inset-x-0 bottom-0 h-1" style={{ background: plan.color_palette[index % plan.color_palette.length] }} />
            <p className="truncate text-xs font-semibold">{segment.title}</p>
            <p className="mt-1 font-mono text-[10px] text-muted">{segment.start_seconds.toFixed(0)}s—{(segment.start_seconds + segment.duration_seconds).toFixed(0)}s</p>
            <p className="mt-1 truncate text-[10px] text-muted">{segment.transition}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
