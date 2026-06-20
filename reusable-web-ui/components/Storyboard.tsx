import { ArrowUpRight, Captions, Clapperboard, Mic2 } from "lucide-react";
import type { MasterPlan } from "@/lib/types";

export function Storyboard({ plan }: { plan: MasterPlan }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {plan.segments.map((segment) => (
        <article key={segment.id} className="group overflow-hidden rounded-2xl border border-border bg-surface/80">
          <div
            className="relative aspect-[4/3] overflow-hidden p-5"
            style={{
              background: `radial-gradient(circle at 75% 20%, ${plan.color_palette[1] ?? "#ff5c35"}66, transparent 38%), linear-gradient(145deg, ${plan.color_palette[2] ?? "#111318"}, #151924)`,
            }}
          >
            <div className="absolute inset-0 storyboard-grid opacity-30" />
            <div className="relative flex h-full flex-col justify-between">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] text-white/55">SHOT {String(segment.index + 1).padStart(2, "0")}</span>
                <ArrowUpRight size={15} className="text-white/45 transition group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
              </div>
              <div>
                <span className="text-[10px] uppercase tracking-[0.18em] text-white/55">{segment.purpose}</span>
                <h3 className="mt-2 text-xl font-semibold tracking-[-0.03em] text-white">{segment.title}</h3>
              </div>
            </div>
          </div>
          <div className="space-y-3 p-4">
            <MetaRow icon={<Clapperboard size={13} />} label="Visual" text={segment.visual_prompt} />
            <MetaRow icon={<Mic2 size={13} />} label="Voiceover" text={segment.voiceover} />
            <MetaRow icon={<Captions size={13} />} label="On screen" text={segment.on_screen_text} />
          </div>
        </article>
      ))}
    </div>
  );
}

function MetaRow({ icon, label, text }: { icon: React.ReactNode; label: string; text: string }) {
  return (
    <div className="grid grid-cols-[22px_1fr] gap-1.5">
      <span className="pt-0.5 text-muted">{icon}</span>
      <div>
        <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-muted">{label}</p>
        <p className="mt-1 line-clamp-3 text-xs leading-relaxed text-fg/80">{text}</p>
      </div>
    </div>
  );
}
