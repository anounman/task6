# Framecraft Content Agent

Framecraft is a localhost-first vertical-video studio. It turns a creative brief and up to three product references into a validated storyboard, cost estimate, asynchronous generation job, captions, safe-zone report, and a downloadable 1080×1920 MP4.

The frontend is Next.js and the API/media pipeline is FastAPI. In development Next rewrites `/api/*` to FastAPI. For a one-process demo, Next exports static files and FastAPI serves the website and API together on port 8000.

## What is implemented

- Gemini structured planning with deterministic local fallback
- Image-aware idea generator that returns five paste-ready creative briefs
- Ten production templates plus 9:16, 16:9, and 1:1 format controls
- Selectable 480p, 720p, and 1080p delivery
- Read-only key/model capability discovery
- Veo 3.1 draft/final generation with capped concurrency and content-addressed caching
- Per-shot degradation to animated keyframes when access, quota, safety, or timeouts prevent generation
- Persisted job state, status polling, safe audit logs, and restart recovery
- Local narration fallback, ASS/VTT captions, platform safe-zone validation, and exact-duration ffmpeg delivery
- Segment-aligned narration with measured timeline coverage
- Sanitized API diagnostics with plain-language fixes and a copyable ChatGPT/Codex report
- Range-capable inline MP4 preview and attachment downloads
- Responsive studio, storyboard, shot timeline, estimate confirmation, production trace, and final delivery UI

## Local development

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

uvicorn backend.app:app --reload --port 8000
```

In another terminal:

```bash
cd reusable-web-ui
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## One-process demo

```bash
cd reusable-web-ui
STATIC_EXPORT=1 npm run build
cd ..
.venv/bin/uvicorn backend.app:app --port 8000
```

Open [http://localhost:8000](http://localhost:8000).

## Configuration

Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. The real `.env`, generated output, caches, virtual environment, and frontend build artifacts are ignored. Model names, pricing assumptions, concurrency, operation timeouts, the cost cap, and forced fallback mode are all environment-configurable.

Planning never starts paid video generation. The UI displays an estimate and requires explicit acceptance. To demo the entire pipeline without provider cost, set `FORCE_SLIDESHOW=true` and restart FastAPI.

## Verification

```bash
.venv/bin/pytest -q
cd reusable-web-ui && npm run build
```

The media integration test renders a real 1080×1920 MP4 and validates dimensions, frame rate, audio, and duration with ffprobe.
