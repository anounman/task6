"use client";

import { useState } from "react";
import { ImagePlus, Lightbulb, Loader2, Sparkles, X } from "lucide-react";
import type { IdeaSuggestion } from "@/lib/types";
import { generateIdeas } from "@/lib/contentAgentApi";
import { Button } from "@/components/ui/button";

export function IdeaGenerator({ open, onClose, onUse }: { open: boolean; onClose: () => void; onUse: (idea: IdeaSuggestion) => void }) {
  const [context, setContext] = useState("");
  const [file, setFile] = useState<File | undefined>();
  const [ideas, setIdeas] = useState<IdeaSuggestion[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!open) return null;

  async function run() {
    setLoading(true); setError(null);
    try {
      const response = await generateIdeas(context, file);
      setIdeas(response.ideas);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Idea generation failed");
    } finally { setLoading(false); }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/65 backdrop-blur-sm" role="dialog" aria-modal="true" aria-label="Idea prompt generator">
      <div className="absolute right-0 top-0 h-full w-full max-w-xl overflow-y-auto border-l border-border bg-bg p-5 shadow-2xl sm:p-7">
        <div className="flex items-start justify-between gap-4">
          <div><p className="section-kicker text-accent">AI creative partner</p><h2 className="mt-2 text-2xl font-semibold tracking-[-0.04em]">Generate five reel ideas</h2><p className="mt-2 text-sm text-muted">Add context, a reference image, or both. Every result is ready to paste into the creative brief.</p></div>
          <button onClick={onClose} className="grid h-9 w-9 shrink-0 place-items-center rounded-lg border border-border text-muted hover:text-fg" aria-label="Close idea generator"><X size={17} /></button>
        </div>
        <textarea value={context} onChange={(event) => setContext(event.target.value)} onPaste={(event) => { const pasted = Array.from(event.clipboardData.files).find((item) => item.type.startsWith("image/")); if (pasted) setFile(pasted); }} rows={5} placeholder="Describe the subject, audience, campaign goal, or visual feeling… You can also paste an image here." className="mt-6 w-full resize-none rounded-xl border border-border bg-surface px-4 py-3 text-sm outline-none focus:border-accent/60" />
        <label className="mt-3 flex cursor-pointer items-center gap-3 rounded-xl border border-dashed border-border bg-surface/50 p-4 text-sm text-muted hover:border-accent/50">
          <ImagePlus size={18} className="text-accent" />
          <span className="min-w-0 flex-1 truncate">{file ? file.name : "Attach one inspiration image"}</span>
          <input type="file" accept="image/*" className="sr-only" onChange={(event) => setFile(event.target.files?.[0])} />
        </label>
        <Button onClick={run} disabled={loading || (!context.trim() && !file)} className="mt-4 h-11 w-full">{loading ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}{loading ? "Generating concepts…" : "Generate 5 ideas"}</Button>
        {error ? <p className="mt-3 text-xs text-red-300">{error}</p> : null}
        <div className="mt-6 space-y-3">
          {ideas.map((idea, index) => (
            <article key={`${idea.title}-${index}`} className="rounded-2xl border border-border bg-surface p-4">
              <div className="flex items-start gap-3"><span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-accent/15 font-mono text-[10px] text-accent">0{index + 1}</span><div><h3 className="text-sm font-semibold">{idea.title}</h3><p className="mt-1 text-xs font-medium text-accent">{idea.hook}</p></div></div>
              <p className="mt-3 text-xs leading-relaxed text-muted">{idea.creative_brief}</p>
              <button onClick={() => { onUse(idea); onClose(); }} className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-accent"><Lightbulb size={12} /> Use this brief</button>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
}
