"use client";

import { Film, ImagePlus, Loader2, Sparkles, WandSparkles } from "lucide-react";
import type { VideoOptions } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { FileUpload, type UploadedFile } from "@/components/FileUpload";
import { cn } from "@/lib/utils";

const fieldClass =
  "w-full rounded-xl border border-border bg-bg/70 px-3.5 py-3 text-sm text-fg outline-none transition focus:border-accent/60 focus:ring-2 focus:ring-accent/10";

const sample: Pick<VideoOptions, "idea" | "brand" | "cta" | "tone" | "duration_seconds" | "platform"> = {
  idea: "Launch a pocket-sized espresso maker for people who refuse bad coffee while travelling. Open on a tired commuter, reveal the ritual, and end on the first perfect crema outdoors.",
  brand: "Nomad Press",
  cta: "Brew beyond the café",
  tone: "Cinematic, confident",
  duration_seconds: 30,
  platform: "reels",
};

export function ReelForm({
  options,
  onChange,
  files,
  onAddFiles,
  onRemoveFile,
  onPlan,
  busy,
}: {
  options: VideoOptions;
  onChange: (options: VideoOptions) => void;
  files: UploadedFile[];
  onAddFiles: (files: UploadedFile[]) => void;
  onRemoveFile: (id: string) => void;
  onPlan: () => void;
  busy: boolean;
}) {
  function set<K extends keyof VideoOptions>(key: K, value: VideoOptions[K]) {
    onChange({ ...options, [key]: value });
  }

  function toggleLongMode(enabled: boolean) {
    onChange({
      ...options,
      long_mode: enabled,
      duration_seconds: enabled ? options.duration_seconds : Math.min(options.duration_seconds, 8),
    });
  }

  return (
    <form
      className="space-y-5"
      onSubmit={(event) => {
        event.preventDefault();
        onPlan();
      }}
    >
      <div>
        <div className="mb-2 flex items-center justify-between gap-3">
          <label htmlFor="idea" className="field-label">Creative brief</label>
          <button
            type="button"
            onClick={() => onChange({ ...options, ...sample, long_mode: true })}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-accent transition hover:text-accent/80"
          >
            <WandSparkles size={13} /> Load sample
          </button>
        </div>
        <textarea
          id="idea"
          required
          minLength={8}
          value={options.idea}
          onChange={(event) => set("idea", event.target.value)}
          rows={6}
          placeholder="What are we making? Describe the product, moment, audience, and desired feeling."
          className={cn(fieldClass, "resize-none leading-relaxed")}
        />
        <div className="mt-2 flex justify-between text-[11px] text-muted">
          <span>More visual detail creates a stronger storyboard.</span>
          <span className="font-mono">{options.idea.length}/2500</span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <FormField label="Platform" htmlFor="platform">
          <select
            id="platform"
            value={options.platform}
            onChange={(event) => set("platform", event.target.value as VideoOptions["platform"])}
            className={fieldClass}
          >
            <option value="reels">Instagram Reels</option>
            <option value="tiktok">TikTok</option>
            <option value="shorts">YouTube Shorts</option>
          </select>
        </FormField>
        <FormField label="Creative tone" htmlFor="tone">
          <select
            id="tone"
            value={options.tone}
            onChange={(event) => set("tone", event.target.value)}
            className={fieldClass}
          >
            <option>Cinematic, confident</option>
            <option>Playful</option>
            <option>Minimal</option>
            <option>Energetic</option>
            <option>Warm, documentary</option>
          </select>
        </FormField>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <FormField label="Brand" htmlFor="brand">
          <input
            id="brand"
            value={options.brand}
            onChange={(event) => set("brand", event.target.value)}
            placeholder="Optional"
            className={fieldClass}
          />
        </FormField>
        <FormField label="Call to action" htmlFor="cta">
          <input
            id="cta"
            value={options.cta}
            onChange={(event) => set("cta", event.target.value)}
            placeholder="Shop the drop"
            className={fieldClass}
          />
        </FormField>
      </div>

      <div className="rounded-2xl border border-border bg-bg/45 p-4">
        <div className="flex items-center justify-between">
          <div>
            <label htmlFor="duration" className="field-label">Duration</label>
            <p className="mt-1 text-xs text-muted">Logical shots stay under eight seconds.</p>
          </div>
          <span className="font-mono text-xl font-medium text-fg">{options.duration_seconds}s</span>
        </div>
        <input
          id="duration"
          type="range"
          min={4}
          max={options.long_mode ? 60 : 8}
          step={1}
          value={options.duration_seconds}
          onChange={(event) => set("duration_seconds", Number(event.target.value))}
          className="accent-range mt-4 w-full"
        />
        <div className="mt-3 flex items-center justify-between">
          <span className="text-[11px] font-mono text-muted">04 SEC</span>
          <Toggle
            checked={options.long_mode}
            onChange={toggleLongMode}
            label="Long-form sequencing"
          />
          <span className="text-[11px] font-mono text-muted">60 SEC</span>
        </div>
      </div>

      <div>
        <div className="mb-2 flex items-center justify-between">
          <span className="field-label inline-flex items-center gap-2"><ImagePlus size={14} /> Product references</span>
          <span className="font-mono text-[11px] text-muted">{files.length}/3</span>
        </div>
        <FileUpload
          files={files}
          onAdd={onAddFiles}
          onRemove={onRemoveFile}
          disabled={busy || files.length >= 3}
          multiple
          accept="image/*"
          helpText="up to three product images"
        />
      </div>

      <fieldset>
        <legend className="field-label mb-2">Render mode</legend>
        <div className="grid grid-cols-2 gap-3">
          <ModeCard
            selected={options.quality === "draft"}
            title="Draft"
            detail="Fast Veo tier · recommended"
            onClick={() => set("quality", "draft")}
          />
          <ModeCard
            selected={options.quality === "final"}
            title="Final"
            detail="Maximum fidelity · higher cost"
            onClick={() => set("quality", "final")}
          />
        </div>
      </fieldset>

      <div className="grid grid-cols-2 gap-3">
        <FormField label="Aspect ratio" htmlFor="aspect-ratio">
          <select id="aspect-ratio" value={options.aspect_ratio} onChange={(event) => set("aspect_ratio", event.target.value as VideoOptions["aspect_ratio"])} className={fieldClass}>
            <option value="9:16">9:16 · Vertical</option>
            <option value="16:9">16:9 · Landscape</option>
            <option value="1:1">1:1 · Square</option>
          </select>
        </FormField>
        <FormField label="Output quality" htmlFor="resolution">
          <select id="resolution" value={options.resolution} onChange={(event) => set("resolution", event.target.value as VideoOptions["resolution"])} className={fieldClass}>
            <option value="480p">480p · Quick preview</option>
            <option value="720p">720p · Social HD</option>
            <option value="1080p">1080p · Full HD</option>
          </select>
        </FormField>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <CompactSelect
          label="Captions"
          value={options.caption_mode}
          onChange={(value) => set("caption_mode", value as VideoOptions["caption_mode"])}
          options={[
            ["burned", "Burned in"],
            ["preview", "Preview only"],
            ["none", "No captions"],
          ]}
        />
        <ToggleCard
          checked={options.allow_fallback}
          onChange={(checked) => set("allow_fallback", checked)}
          label="Auto fallback"
        />
        <ToggleCard
          checked={options.show_safe_zone}
          onChange={(checked) => set("show_safe_zone", checked)}
          label="Safe guides"
        />
      </div>

      <Button
        type="submit"
        disabled={busy || options.idea.trim().length < 8}
        className="h-12 w-full rounded-xl text-sm shadow-[0_10px_35px_hsl(var(--accent)/0.18)]"
      >
        {busy ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}
        {busy ? "Directing your reel…" : "Plan my reel"}
      </Button>
      <p className="flex items-center justify-center gap-2 text-[11px] text-muted">
        <Film size={12} /> Planning does not start paid video generation.
      </p>
    </form>
  );
}

function FormField({ label, htmlFor, children }: { label: string; htmlFor: string; children: React.ReactNode }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="field-label mb-2 block">{label}</label>
      {children}
    </div>
  );
}

function ModeCard({ selected, title, detail, onClick }: { selected: boolean; title: string; detail: string; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={selected}
      className={cn(
        "rounded-xl border p-3 text-left transition",
        selected ? "border-accent bg-accent/8" : "border-border bg-bg/45 hover:border-muted/50"
      )}
    >
      <span className="flex items-center gap-2 text-sm font-semibold">
        <span className={cn("h-2 w-2 rounded-full", selected ? "bg-accent" : "bg-border")} /> {title}
      </span>
      <span className="mt-1 block text-[11px] text-muted">{detail}</span>
    </button>
  );
}

function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (checked: boolean) => void; label: string }) {
  return (
    <label className="flex cursor-pointer items-center gap-2 text-xs text-muted">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} className="peer sr-only" />
      <span className="relative h-5 w-9 rounded-full bg-border transition peer-checked:bg-accent after:absolute after:left-0.5 after:top-0.5 after:h-4 after:w-4 after:rounded-full after:bg-fg after:transition-transform peer-checked:after:translate-x-4" />
      {label}
    </label>
  );
}

function ToggleCard({ checked, onChange, label }: { checked: boolean; onChange: (checked: boolean) => void; label: string }) {
  return (
    <div className="flex min-h-16 items-center rounded-xl border border-border bg-bg/45 px-3">
      <Toggle checked={checked} onChange={onChange} label={label} />
    </div>
  );
}

function CompactSelect({ label, value, onChange, options }: { label: string; value: string; onChange: (value: string) => void; options: string[][] }) {
  return (
    <label className="rounded-xl border border-border bg-bg/45 px-3 py-2">
      <span className="block text-[10px] uppercase tracking-[0.14em] text-muted">{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)} className="mt-1 w-full bg-transparent text-xs font-medium outline-none">
        {options.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </select>
    </label>
  );
}
