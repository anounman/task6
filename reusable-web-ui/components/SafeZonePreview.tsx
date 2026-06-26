import { Captions, MoveUpRight, ShieldCheck } from "lucide-react";
import type { AspectRatio, MasterPlan, VideoPlatform } from "@/lib/types";
import { cn } from "@/lib/utils";

const zones: Record<VideoPlatform, { top: number; right: number; bottom: number; left: number; label: string }> = {
  tiktok: { top: 8.33, right: 16.67, bottom: 17.71, left: 6.67, label: "TikTok" },
  reels: { top: 9.38, right: 14.81, bottom: 16.67, left: 5.56, label: "Reels" },
  shorts: { top: 7.29, right: 14.81, bottom: 18.75, left: 5.56, label: "Shorts" },
};

export function SafeZonePreview({ platform, plan, showGuides = true, className, aspectRatio = "9:16" }: { platform: VideoPlatform; plan?: MasterPlan | null; showGuides?: boolean; className?: string; aspectRatio?: AspectRatio }) {
  const zone = zones[platform];
  return (
    <div className={cn("mx-auto w-full max-w-[330px]", className)}>
      <div className={cn("relative overflow-hidden rounded-[2rem] border-[5px] border-[#252833] bg-[#11131a] shadow-[0_35px_100px_rgba(0,0,0,0.38)]", aspectRatio === "9:16" ? "aspect-[9/16]" : aspectRatio === "16:9" ? "aspect-video" : "aspect-square")}>
        <div className="absolute inset-0 preview-aurora" />
        <div className="absolute inset-0 storyboard-grid opacity-20" />
        <div className="absolute left-5 right-5 top-5 flex items-center justify-between text-[9px] font-mono text-white/60">
          <span>{zone.label.toUpperCase()}</span>
          <span>9:16 · 24 FPS</span>
        </div>
        <div className="absolute left-6 right-6 top-[23%]">
          <span className="inline-flex rounded-full bg-accent px-2.5 py-1 text-[9px] font-semibold uppercase tracking-wider text-bg">
            {plan ? "Creative hook" : "Framecraft preview"}
          </span>
          <p className="mt-3 max-w-[90%] text-[clamp(1.4rem,5vw,2rem)] font-semibold leading-[0.95] tracking-[-0.06em] text-white">
            {plan?.hook ?? "Your next story, shaped frame by frame."}
          </p>
        </div>
        <div className="absolute bottom-[22%] left-6 right-6 rounded-xl bg-black/35 p-3 backdrop-blur-md">
          <div className="mb-2 flex items-center gap-1.5 text-[9px] uppercase tracking-widest text-white/50">
            <Captions size={10} /> Caption lane
          </div>
          <p className="text-center text-xs font-semibold leading-snug text-white">
            {plan?.segments[0]?.voiceover ?? "Narration stays clear of platform controls."}
          </p>
        </div>
        <div className="absolute bottom-8 right-4 flex flex-col gap-3 text-white/65">
          <div className="h-6 w-6 rounded-full border border-white/30" />
          <div className="h-6 w-6 rounded-full border border-white/30" />
          <MoveUpRight size={18} />
        </div>
        {showGuides ? (
          <div
            className="absolute border border-dashed border-accent/80"
            style={{ top: `${zone.top}%`, right: `${zone.right}%`, bottom: `${zone.bottom}%`, left: `${zone.left}%` }}
          >
            <span className="absolute -top-5 left-0 flex items-center gap-1 whitespace-nowrap text-[8px] font-mono uppercase tracking-wider text-accent">
              <ShieldCheck size={9} /> Safe canvas
            </span>
          </div>
        ) : null}
      </div>
    </div>
  );
}
