"use client";

import { useEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowDown,
  Check,
  ChevronRight,
  CircleDollarSign,
  Clapperboard,
  Code2,
  Download,
  Film,
  Gauge,
  Layers3,
  Lightbulb,
  Loader2,
  Play,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
  Wifi,
} from "lucide-react";
import type { Capabilities, JobStatus, PlanResponse, VideoOptions } from "@/lib/types";
import { getCapabilities, getJobStatus, planVideo, startGeneration } from "@/lib/contentAgentApi";
import { ReelForm } from "@/components/ReelForm";
import { Storyboard } from "@/components/Storyboard";
import { SegmentTimeline } from "@/components/SegmentTimeline";
import { SafeZonePreview } from "@/components/SafeZonePreview";
import { GenerationProgress } from "@/components/GenerationProgress";
import { IdeaGenerator } from "@/components/IdeaGenerator";
import { TemplateGallery, type CreativeTemplate } from "@/components/TemplateGallery";
import { revokeUploadedFile, type UploadedFile } from "@/components/FileUpload";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

const initialOptions: VideoOptions = {
  idea: "",
  platform: "reels",
  duration_seconds: 30,
  tone: "Cinematic, confident",
  brand: "",
  cta: "Learn more",
  quality: "draft",
  caption_mode: "burned",
  allow_fallback: true,
  show_safe_zone: true,
  long_mode: true,
  template_id: "cinematic_story",
  aspect_ratio: "9:16",
  resolution: "1080p",
  fps: 24,
};

export function ContentAgentStudio() {
  const [options, setOptions] = useState<VideoOptions>(initialOptions);
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null);
  const [planResult, setPlanResult] = useState<PlanResponse | null>(null);
  const [jobStatus, setJobStatus] = useState<JobStatus | null>(null);
  const [planning, setPlanning] = useState(false);
  const [starting, setStarting] = useState(false);
  const [polling, setPolling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ideaOpen, setIdeaOpen] = useState(false);
  const filesRef = useRef(files);
  filesRef.current = files;

  useEffect(() => {
    const controller = new AbortController();
    getCapabilities(controller.signal).then(setCapabilities).catch(() => setCapabilities(null));
    return () => controller.abort();
  }, []);

  useEffect(() => {
    return () => filesRef.current.forEach(revokeUploadedFile);
  }, []);

  useEffect(() => {
    if (!polling || !planResult) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const controller = new AbortController();

    async function tick() {
      try {
        const next = await getJobStatus(planResult!.job_id, controller.signal);
        if (cancelled) return;
        setJobStatus(next);
        if (next.phase === "done" || next.phase === "failed") {
          setPolling(false);
          return;
        }
        timer = setTimeout(tick, 2000);
      } catch (reason) {
        if (cancelled) return;
        setError(reason instanceof Error ? reason.message : "Status polling failed");
        setPolling(false);
      }
    }

    void tick();
    return () => {
      cancelled = true;
      controller.abort();
      if (timer) clearTimeout(timer);
    };
  }, [polling, planResult]);

  async function handlePlan() {
    setPlanning(true);
    setError(null);
    setJobStatus(null);
    try {
      const result = await planVideo(
        options,
        files.map((item) => item.file).filter((file): file is File => Boolean(file))
      );
      setPlanResult(result);
      setCapabilities(result.capabilities);
      requestAnimationFrame(() => document.getElementById("plan")?.scrollIntoView({ behavior: "smooth", block: "start" }));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Planning failed");
    } finally {
      setPlanning(false);
    }
  }

  async function handleGenerate() {
    if (!planResult) return;
    setStarting(true);
    setError(null);
    try {
      await startGeneration(planResult.job_id, jobStatus?.phase === "done" && Boolean(jobStatus.fallback_tier));
      const next = await getJobStatus(planResult.job_id);
      setJobStatus(next);
      setPolling(true);
      requestAnimationFrame(() => document.getElementById("production")?.scrollIntoView({ behavior: "smooth", block: "start" }));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Generation could not start");
    } finally {
      setStarting(false);
    }
  }

  function addFiles(incoming: UploadedFile[]) {
    const images = incoming.filter((item) => item.type.startsWith("image/"));
    const accepted = images.slice(0, Math.max(0, 3 - files.length));
    incoming.filter((item) => !accepted.includes(item)).forEach(revokeUploadedFile);
    setFiles((current) => [...current, ...accepted]);
  }

  function removeFile(id: string) {
    setFiles((current) => {
      const selected = current.find((item) => item.id === id);
      if (selected) revokeUploadedFile(selected);
      return current.filter((item) => item.id !== id);
    });
  }

  const providerReady = capabilities?.api_key_valid === true;
  const fallbackReady = capabilities?.fallback_ready === true;

  function applyTemplate(template: CreativeTemplate) {
    setOptions((current) => ({ ...current, template_id: template.id, tone: template.tone, platform: template.platform, aspect_ratio: template.aspectRatio }));
  }

  return (
    <main className="min-h-screen overflow-hidden">
      <header className="sticky top-0 z-40 border-b border-border/80 bg-bg/80 backdrop-blur-xl">
        <div className="page-shell flex h-16 items-center gap-3">
          <a href="#top" className="flex items-center gap-2.5" aria-label="Framecraft home">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-accent text-bg"><Clapperboard size={17} /></span>
            <span className="text-sm font-semibold tracking-[-0.03em]">Framecraft</span>
          </a>
          <Badge tone="muted" className="hidden sm:inline-flex">Content agent</Badge>
          <nav className="ml-auto hidden items-center gap-6 text-xs text-muted md:flex" aria-label="Page sections">
            <a href="#studio" className="transition hover:text-fg">Studio</a>
            <a href="#plan" className="transition hover:text-fg">Storyboard</a>
            <a href="#production" className="transition hover:text-fg">Production</a>
          </nav>
          <div className="ml-auto flex items-center gap-2 md:ml-5">
            <button onClick={() => setIdeaOpen(true)} className="mr-2 hidden items-center gap-2 rounded-lg border border-accent/25 bg-accent/8 px-3 py-2 text-xs font-semibold text-accent transition hover:bg-accent/15 sm:inline-flex"><Lightbulb size={13} /> Idea generator</button>
            <span className={`h-2 w-2 rounded-full ${providerReady ? "bg-emerald-400" : fallbackReady ? "bg-amber-400" : "bg-red-400"}`} />
            <span className="hidden text-[11px] text-muted sm:inline">
              {providerReady ? "Veo connected" : fallbackReady ? "Fallback ready" : "Backend offline"}
            </span>
          </div>
        </div>
      </header>

      <section id="top" className="relative border-b border-border">
        <div className="hero-glow" />
        <div className="page-shell relative py-16 sm:py-24">
          <div className="max-w-4xl">
            <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-accent/25 bg-accent/8 px-3 py-1.5 text-[11px] font-medium text-accent">
              <Sparkles size={12} /> Gemini directs. Veo brings it to life.
            </div>
            <h1 className="max-w-3xl text-5xl font-semibold leading-[0.94] tracking-[-0.07em] sm:text-7xl">
              From rough idea to <span className="text-accent">ready-to-post</span> reel.
            </h1>
            <p className="mt-7 max-w-2xl text-base leading-relaxed text-muted sm:text-lg">
              A production-minded content agent that writes the story, controls continuity, respects platform safe zones, and delivers a finished vertical master.
            </p>
          </div>
          <div className="mt-11 grid max-w-3xl grid-cols-2 gap-3 sm:grid-cols-4">
            <HeroStat icon={<Layers3 size={14} />} value="4–60 sec" label="sequenced stories" />
            <HeroStat icon={<Gauge size={14} />} value="24 fps" label="delivery master" />
            <HeroStat icon={<ShieldCheck size={14} />} value="3 presets" label="safe-zone aware" />
            <HeroStat icon={<RefreshCw size={14} />} value="Always" label="fallback ready" />
          </div>
          <a href="#studio" className="absolute bottom-8 right-5 hidden h-11 w-11 place-items-center rounded-full border border-border text-muted transition hover:border-accent hover:text-accent sm:grid lg:right-10" aria-label="Go to studio">
            <ArrowDown size={17} />
          </a>
        </div>
      </section>

      <section id="studio" className="page-shell scroll-mt-20 py-14 sm:py-20">
        <SectionHeading kicker="01 / Creative input" title="Build the production brief" detail="Shape the creative constraints now. Planning is free to review and generation only starts after you accept the estimate." />
        <div className="mt-9 grid gap-7 lg:grid-cols-[minmax(0,1.05fr)_minmax(360px,0.95fr)]">
          <div className="rounded-3xl border border-border bg-surface p-5 shadow-2xl shadow-black/10 sm:p-7">
            <ReelForm
              options={options}
              onChange={setOptions}
              files={files}
              onAddFiles={addFiles}
              onRemoveFile={removeFile}
              onPlan={handlePlan}
              busy={planning}
            />
          </div>
          <div className="space-y-5">
          <TemplateGallery selected={options.template_id} onSelect={applyTemplate} />
          <div className="relative flex min-h-[620px] items-center justify-center overflow-hidden rounded-3xl border border-border bg-[#0b0d12] p-8">
            <div className="absolute inset-0 storyboard-grid opacity-20" />
            <SafeZonePreview platform={options.platform} plan={planResult?.plan} showGuides={options.show_safe_zone} aspectRatio={options.aspect_ratio} />
            <div className="absolute bottom-5 left-5 right-5 flex items-center justify-between rounded-xl border border-white/10 bg-black/45 px-4 py-3 backdrop-blur-md">
              <div>
                <p className="text-[10px] uppercase tracking-widest text-white/40">Live composition guide</p>
                <p className="mt-1 text-xs font-medium text-white/80">{options.platform} · 1080 × 1920</p>
              </div>
              <ShieldCheck size={18} className="text-accent" />
            </div>
          </div>
          </div>
        </div>
        {error ? <ErrorBanner message={error} /> : null}
      </section>

      {planResult ? (
        <section id="plan" className="scroll-mt-16 border-y border-border bg-surface/35">
          <div className="page-shell py-14 sm:py-20">
            <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
              <SectionHeading kicker="02 / Director's treatment" title={planResult.plan.title} detail={planResult.plan.refined_brief} />
              <div className="flex shrink-0 gap-2">
                {planResult.plan.color_palette.map((color) => (
                  <span key={color} className="h-8 w-8 rounded-full border-2 border-bg shadow" style={{ background: color }} title={color} />
                ))}
              </div>
            </div>

            <div className="mt-9 grid gap-4 sm:grid-cols-3">
              <PlanMeta label="Creative direction" value={planResult.plan.creative_direction} />
              <PlanMeta label="Audience" value={planResult.plan.audience} />
              <PlanMeta label="Sound design" value={planResult.plan.music_direction} />
            </div>

            <div className="mt-10 flex items-center justify-between">
              <div>
                <p className="section-kicker">Storyboard</p>
                <h2 className="mt-2 text-2xl font-semibold tracking-[-0.04em]">{planResult.plan.segments.length} shots, one continuous idea</h2>
              </div>
              <Badge tone="accent">{options.duration_seconds}s master</Badge>
            </div>
            <div className="mt-5"><Storyboard plan={planResult.plan} /></div>
            <div className="mt-5"><SegmentTimeline plan={planResult.plan} /></div>

            <div className="mt-8 grid gap-5 lg:grid-cols-[1fr_0.82fr]">
              <div className="rounded-2xl border border-border bg-bg/45 p-5">
                <div className="flex items-center gap-2 text-sm font-semibold"><Code2 size={15} className="text-accent" /> Master plan JSON</div>
                <details className="mt-4 group">
                  <summary className="cursor-pointer text-xs text-muted marker:text-accent">Inspect structured production contract</summary>
                  <pre className="mt-4 max-h-96 overflow-auto rounded-xl border border-border bg-bg p-4 font-mono text-[10px] leading-relaxed text-muted">{JSON.stringify(planResult.plan, null, 2)}</pre>
                </details>
              </div>
              <div className="rounded-2xl border border-accent/25 bg-accent/7 p-5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="section-kicker text-accent">Generation estimate</p>
                    <p className="mt-2 text-3xl font-semibold tracking-[-0.05em]">${planResult.estimate.estimated_cost_usd.toFixed(2)}</p>
                  </div>
                  <CircleDollarSign size={24} className="text-accent" />
                </div>
                <div className="mt-5 grid grid-cols-3 gap-2">
                  <EstimateStat value={planResult.estimate.logical_segments} label="shots" />
                  <EstimateStat value={planResult.estimate.veo_operations} label="Veo calls" />
                  <EstimateStat value={`${planResult.estimate.estimated_seconds_generated}s`} label="generated" />
                </div>
                <p className="mt-4 text-[11px] leading-relaxed text-muted">
                  This is a configurable upper estimate. The ${planResult.estimate.cost_cap_usd.toFixed(0)} job cap is enforced server-side. Cached or fallback shots do not incur estimated Veo cost.
                </p>
                <Button onClick={handleGenerate} disabled={starting || polling || (jobStatus?.phase === "done" && !jobStatus.fallback_tier)} className="mt-5 h-11 w-full">
                  {starting || polling ? <Loader2 size={15} className="animate-spin" /> : <Play size={15} />}
                  {jobStatus?.phase === "done" && jobStatus.fallback_tier ? "Retry Veo generation" : jobStatus?.phase === "done" ? "Master delivered" : polling ? "Production running" : "Accept estimate & generate"}
                </Button>
              </div>
            </div>
          </div>
        </section>
      ) : null}

      {jobStatus ? (
        <section id="production" className="page-shell scroll-mt-20 py-14 sm:py-20">
          <SectionHeading kicker="03 / Production" title="From shot list to finished master" detail="Every operation is tracked as a safe audit event. Provider failures degrade shot-by-shot when fallback is enabled." />
          <div className="mt-8"><GenerationProgress status={jobStatus} /></div>
          {jobStatus.phase === "done" && jobStatus.video_url ? (
            <FinalDelivery status={jobStatus} options={options} plan={planResult?.plan ?? null} />
          ) : null}
        </section>
      ) : null}

      <footer className="border-t border-border bg-surface/35">
        <div className="page-shell flex flex-col gap-4 py-8 text-xs text-muted sm:flex-row sm:items-center">
          <div className="flex items-center gap-2 text-fg"><span className="grid h-6 w-6 place-items-center rounded-md bg-accent text-bg"><Film size={12} /></span> Framecraft</div>
          <p className="sm:ml-auto">Gemini planning · Veo generation · deterministic local delivery</p>
        </div>
      </footer>
      <IdeaGenerator open={ideaOpen} onClose={() => setIdeaOpen(false)} onUse={(idea) => setOptions((current) => ({ ...current, idea: idea.creative_brief, tone: idea.tone, template_id: idea.template_id }))} />
    </main>
  );
}

function FinalDelivery({ status, options, plan }: { status: JobStatus; options: VideoOptions; plan: PlanResponse["plan"] | null }) {
  const [guides, setGuides] = useState(options.show_safe_zone);
  return (
    <div className="mt-8 overflow-hidden rounded-3xl border border-accent/25 bg-surface">
      <div className="grid lg:grid-cols-[0.78fr_1.22fr]">
        <div className="relative flex items-center justify-center bg-black p-6 sm:p-10">
          <div className={`relative w-full overflow-hidden rounded-2xl bg-black shadow-2xl ${options.aspect_ratio === "9:16" ? "aspect-[9/16] max-w-[360px]" : options.aspect_ratio === "16:9" ? "aspect-video max-w-[680px]" : "aspect-square max-w-[520px]"}`}>
            <video src={status.video_url ?? undefined} controls playsInline className="h-full w-full object-contain">
              {options.caption_mode === "preview" ? <track kind="captions" src={`/api/captions/${status.job_id}`} srcLang="en" label="English" default /> : null}
            </video>
            {guides ? <div className="pointer-events-none absolute inset-[9%_15%_17%_6%] border border-dashed border-accent/80"><span className="absolute left-1 top-1 font-mono text-[8px] text-accent">SAFE</span></div> : null}
          </div>
        </div>
        <div className="flex flex-col justify-center p-6 sm:p-10">
          <div className="flex flex-wrap gap-2">
            <Badge tone="success"><Check size={11} /> Delivery ready</Badge>
            {status.fallback_tier ? <Badge tone="warning">Fallback: {status.fallback_tier}</Badge> : <Badge tone="accent">Veo master</Badge>}
          </div>
          <h2 className="mt-5 text-3xl font-semibold tracking-[-0.05em] sm:text-4xl">Your vertical master is ready.</h2>
          <p className="mt-4 text-sm leading-relaxed text-muted">{options.resolution} · {options.aspect_ratio} · 24 fps · AAC audio · exact {options.duration_seconds}-second delivery. Safe-zone validation and the structured plan remain attached to this job.</p>
          <div className="mt-7 grid grid-cols-2 gap-3">
            <a href={status.download_url ?? status.video_url ?? "#"} className="inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-accent px-4 text-sm font-medium text-bg transition hover:opacity-90"><Download size={15} /> Download MP4</a>
            <button onClick={() => setGuides((current) => !current)} className="inline-flex h-11 items-center justify-center gap-2 rounded-lg border border-border text-sm transition hover:border-accent/50"><ShieldCheck size={15} /> {guides ? "Hide" : "Show"} guides</button>
          </div>
          <div className="mt-6 divide-y divide-border rounded-xl border border-border bg-bg/45 px-4">
            <DeliveryRow label="Campaign" value={plan?.title ?? status.job_id} />
            <DeliveryRow label="Caption mode" value={options.caption_mode} />
            <DeliveryRow label="Production tier" value={status.fallback_tier ?? status.selected_tier} />
          </div>
        </div>
      </div>
    </div>
  );
}

function SectionHeading({ kicker, title, detail }: { kicker: string; title: string; detail: string }) {
  return (
    <div className="max-w-3xl">
      <p className="section-kicker">{kicker}</p>
      <h2 className="mt-3 text-3xl font-semibold leading-tight tracking-[-0.05em] sm:text-4xl">{title}</h2>
      <p className="mt-4 max-w-2xl text-sm leading-relaxed text-muted sm:text-base">{detail}</p>
    </div>
  );
}

function HeroStat({ icon, value, label }: { icon: React.ReactNode; value: string; label: string }) {
  return <div className="rounded-xl border border-border bg-surface/50 p-3 backdrop-blur-sm"><div className="flex items-center gap-2 text-xs font-semibold">{icon}{value}</div><p className="mt-1 text-[10px] uppercase tracking-wider text-muted">{label}</p></div>;
}

function PlanMeta({ label, value }: { label: string; value: string }) {
  return <div className="rounded-2xl border border-border bg-bg/45 p-4"><p className="section-kicker">{label}</p><p className="mt-3 text-sm leading-relaxed text-fg/80">{value}</p></div>;
}

function EstimateStat({ value, label }: { value: string | number; label: string }) {
  return <div className="rounded-xl border border-accent/15 bg-bg/35 p-3 text-center"><p className="font-mono text-sm font-medium">{value}</p><p className="mt-1 text-[9px] uppercase tracking-wider text-muted">{label}</p></div>;
}

function DeliveryRow({ label, value }: { label: string; value: string }) {
  return <div className="flex items-center justify-between gap-4 py-3 text-xs"><span className="text-muted">{label}</span><span className="truncate font-medium capitalize">{value}</span></div>;
}

function ErrorBanner({ message }: { message: string }) {
  return <div className="mt-5 flex items-start gap-3 rounded-xl border border-red-500/25 bg-red-500/8 p-4 text-sm text-red-200"><TriangleAlert size={18} className="mt-0.5 shrink-0" /><div><p className="font-semibold">Couldn’t complete that step</p><p className="mt-1 text-red-200/75">{message}</p></div></div>;
}
