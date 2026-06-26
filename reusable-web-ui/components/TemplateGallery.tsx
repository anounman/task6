import { Aperture, BookOpen, Box, Camera, CookingPot, Gauge, Map, MessageCircle, PartyPopper, Shirt } from "lucide-react";
import type { AspectRatio, VideoPlatform } from "@/lib/types";
import { cn } from "@/lib/utils";

export interface CreativeTemplate {
  id: string;
  name: string;
  description: string;
  tone: string;
  platform: VideoPlatform;
  aspectRatio: AspectRatio;
  icon: React.ReactNode;
}

export const templates: CreativeTemplate[] = [
  { id: "cinematic_story", name: "Cinematic story", description: "Atmosphere, reveal, emotional payoff", tone: "Cinematic, confident", platform: "reels", aspectRatio: "9:16", icon: <Aperture size={15} /> },
  { id: "product_launch", name: "Product launch", description: "Problem, ritual, proof, CTA", tone: "Cinematic, confident", platform: "reels", aspectRatio: "9:16", icon: <Box size={15} /> },
  { id: "ugc_testimonial", name: "UGC testimonial", description: "Candid discovery and proof points", tone: "Warm, documentary", platform: "tiktok", aspectRatio: "9:16", icon: <MessageCircle size={15} /> },
  { id: "fashion_drop", name: "Fashion drop", description: "Texture, movement, attitude", tone: "Energetic", platform: "reels", aspectRatio: "9:16", icon: <Shirt size={15} /> },
  { id: "food_closeup", name: "Food close-up", description: "Sensory macro and preparation", tone: "Warm, documentary", platform: "tiktok", aspectRatio: "9:16", icon: <CookingPot size={15} /> },
  { id: "app_demo", name: "App demo", description: "Pain point to fast workflow", tone: "Minimal", platform: "shorts", aspectRatio: "9:16", icon: <Gauge size={15} /> },
  { id: "travel_postcard", name: "Travel postcard", description: "Place, detail, human moment", tone: "Cinematic, confident", platform: "reels", aspectRatio: "9:16", icon: <Map size={15} /> },
  { id: "event_promo", name: "Event promo", description: "Energy, countdown, invitation", tone: "Energetic", platform: "reels", aspectRatio: "16:9", icon: <PartyPopper size={15} /> },
  { id: "educational", name: "Explain in seconds", description: "Hook, three facts, takeaway", tone: "Playful", platform: "shorts", aspectRatio: "9:16", icon: <BookOpen size={15} /> },
  { id: "minimalist_brand", name: "Minimal brand film", description: "One subject, light and form", tone: "Minimal", platform: "reels", aspectRatio: "1:1", icon: <Camera size={15} /> },
];

export function TemplateGallery({ selected, onSelect }: { selected: string; onSelect: (template: CreativeTemplate) => void }) {
  return (
    <div className="rounded-3xl border border-border bg-surface p-5">
      <div className="mb-4 flex items-end justify-between gap-3">
        <div><p className="section-kicker">Creative templates</p><h3 className="mt-2 text-lg font-semibold">Choose a production grammar</h3></div>
        <span className="font-mono text-[10px] text-muted">10 PRESETS</span>
      </div>
      <div className="grid max-h-[390px] grid-cols-2 gap-2 overflow-y-auto pr-1">
        {templates.map((template) => (
          <button key={template.id} type="button" onClick={() => onSelect(template)} aria-pressed={selected === template.id} className={cn("rounded-xl border p-3 text-left transition", selected === template.id ? "border-accent bg-accent/10" : "border-border bg-bg/45 hover:border-muted/60")}>
            <span className={cn("grid h-8 w-8 place-items-center rounded-lg", selected === template.id ? "bg-accent text-bg" : "bg-surface text-muted")}>{template.icon}</span>
            <span className="mt-3 block text-xs font-semibold">{template.name}</span>
            <span className="mt-1 block text-[10px] leading-relaxed text-muted">{template.description}</span>
            <span className="mt-2 block font-mono text-[9px] text-muted">{template.aspectRatio} · {template.platform}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
