"use client";

import { useMemo, useState } from "react";
import { AlertTriangle, Check, Clipboard, Code2, Volume2 } from "lucide-react";
import type { JobStatus } from "@/lib/types";
import { Badge } from "@/components/ui/badge";

export function ApiDebugPanel({ status }: { status: JobStatus }) {
  const [copied, setCopied] = useState(false);
  const fallbackCount = status.segments.filter((segment) => segment.status === "fallback").length;
  const checks = status.media_checks ?? {};
  const diagnostics = status.diagnostics ?? [];
  const prompt = useMemo(() => {
    const payload = {
      job_id: status.job_id,
      phase: status.phase,
      selected_tier: status.selected_tier,
      fallback_tier: status.fallback_tier,
      failed_or_fallback_segments: status.segments.filter((segment) => ["fallback", "failed"].includes(segment.status)),
      diagnostics,
      media_checks: checks,
    };
    return `Diagnose this AI video pipeline run. Explain the root causes in simple language, rank fixes by impact, and identify whether each issue is provider access, request parameters, prompting, TTS timing, ffmpeg, or UI. Do not expose secrets.\n\n${JSON.stringify(payload, null, 2)}`;
  }, [checks, diagnostics, status]);

  async function copy() {
    await navigator.clipboard.writeText(prompt);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  }

  return (
    <div className="rounded-2xl border border-border bg-surface p-5">
      <div className="flex items-start justify-between gap-3">
        <div><p className="section-kicker">API debug box</p><h3 className="mt-2 text-lg font-semibold">Pipeline health report</h3><p className="mt-1 text-xs text-muted">Plain-language issues plus sanitized technical evidence.</p></div>
        <Badge tone={diagnostics.length || fallbackCount ? "warning" : "success"}>{diagnostics.length || fallbackCount ? `${diagnostics.length || fallbackCount} issue${(diagnostics.length || fallbackCount) === 1 ? "" : "s"}` : "Healthy"}</Badge>
      </div>

      <div className="mt-5 grid gap-2 sm:grid-cols-3">
        <HealthCard icon={<Volume2 size={14} />} label="Narration" value={checks.narration_coverage_percent != null ? `${checks.narration_coverage_percent}%` : "Pending"} good={Number(checks.narration_coverage_percent ?? 0) >= 90} />
        <HealthCard icon={<Code2 size={14} />} label="Provider shots" value={`${status.segments.length - fallbackCount}/${status.segments.length}`} good={fallbackCount === 0} />
        <HealthCard icon={<Check size={14} />} label="Final audio" value={checks.audio_present === true ? "Present" : checks.audio_present === false ? "Missing" : "Pending"} good={checks.audio_present === true} />
      </div>

      <div className="mt-4 space-y-3">
        {diagnostics.map((item, index) => (
          <details key={`${item.code}-${item.segment_id}-${index}`} className="rounded-xl border border-red-500/20 bg-red-500/5 p-3" open={index === 0}>
            <summary className="cursor-pointer list-none">
              <div className="flex gap-2"><AlertTriangle size={15} className="mt-0.5 shrink-0 text-amber-300" /><div><p className="text-xs font-semibold">{item.code} · {item.segment_id ?? item.stage}</p><p className="mt-1 text-[11px] text-muted">{item.summary}</p></div></div>
            </summary>
            <div className="mt-3 border-t border-border pt-3 text-[11px] leading-relaxed">
              <p><span className="font-semibold text-fg">Suggested fix:</span> <span className="text-muted">{item.suggested_action}</span></p>
              <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap rounded-lg bg-bg p-2 font-mono text-[10px] text-muted">{item.technical_detail}</pre>
            </div>
          </details>
        ))}
        {!diagnostics.length && fallbackCount > 0 ? <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-3 text-xs text-amber-100"><p className="font-semibold">Older run: provider details were not captured</p><p className="mt-1 text-amber-100/65">{fallbackCount} shot(s) used local fallback. Generate again to capture the sanitized Google API response and suggested fix.</p></div> : null}
        {!diagnostics.length && !fallbackCount ? <p className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3 text-xs text-emerald-200">No provider or media failures detected in this run.</p> : null}
      </div>

      <button onClick={copy} className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-lg border border-border px-3 py-2.5 text-xs font-semibold transition hover:border-accent/50"><Clipboard size={13} /> {copied ? "Copied diagnostic prompt" : "Copy for ChatGPT / Codex"}</button>
    </div>
  );
}

function HealthCard({ icon, label, value, good }: { icon: React.ReactNode; label: string; value: string; good: boolean }) {
  return <div className="rounded-xl border border-border bg-bg/45 p-3"><span className={good ? "text-emerald-300" : "text-amber-300"}>{icon}</span><p className="mt-2 text-[10px] uppercase tracking-wider text-muted">{label}</p><p className="mt-1 font-mono text-xs font-medium">{value}</p></div>;
}
