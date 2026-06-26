from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

from .config import Settings
from .schemas import MasterPlan


def _gemini_tts(text: str, target: Path, settings: Settings, target_duration: float | None = None) -> Path:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.generate_content(
        model=settings.tts_model,
        contents=(
            "Read this as a confident, natural commercial voiceover with clear articulation and deliberate cinematic pacing. "
            f"Aim to fill about {target_duration:.1f} seconds without rushing; use natural micro-pauses between phrases.\n{text}"
            if target_duration
            else f"Read this as a confident, natural commercial voiceover with clear articulation and deliberate pacing:\n{text}"
        ),
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore")
                )
            ),
        ),
    )
    data = response.candidates[0].content.parts[0].inline_data.data
    with wave.open(str(target), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(24000)
        audio.writeframes(data)
    return target


def _system_tts(text: str, target: Path) -> Path | None:
    say = shutil.which("say")
    ffmpeg = shutil.which("ffmpeg")
    if not say or not ffmpeg:
        return None
    aiff = target.with_suffix(".aiff")
    subprocess.run(
        [say, "-v", "Samantha", "-r", "155", "-o", str(aiff), text],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    subprocess.run(
        [ffmpeg, "-y", "-i", str(aiff), "-ar", "48000", "-ac", "2", str(target)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    aiff.unlink(missing_ok=True)
    return target


def create_narration(text: str, target: Path, settings: Settings, target_duration: float | None = None) -> tuple[Path | None, str]:
    target.parent.mkdir(parents=True, exist_ok=True)
    if settings.gemini_api_key:
        try:
            return _gemini_tts(text, target, settings, target_duration), "gemini-tts"
        except Exception:
            pass
    try:
        local = _system_tts(text, target)
        if local:
            return local, "macos-say"
    except Exception:
        pass
    return None, "none"


def _duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(result.stdout.strip())


def _atempo_chain(factor: float) -> str:
    parts: list[float] = []
    while factor < 0.5:
        parts.append(0.5)
        factor /= 0.5
    while factor > 2.0:
        parts.append(2.0)
        factor /= 2.0
    parts.append(max(0.5, min(2.0, factor)))
    return ",".join(f"atempo={part:.5f}" for part in parts)


def _fit_segment(source: Path | None, duration: float, target: Path) -> Path:
    if source is None:
        command = [
            "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-t", f"{duration:.3f}", "-c:a", "pcm_s16le", str(target),
        ]
    else:
        raw_duration = _duration(source)
        spoken_target = max(0.8, duration - 0.25)
        tempo = raw_duration / spoken_target
        command = [
            "ffmpeg", "-y", "-i", str(source),
            "-af", f"aresample=48000,{_atempo_chain(tempo)},apad,atrim=0:{duration:.3f}",
            "-ac", "2", "-c:a", "pcm_s16le", str(target),
        ]
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return target


def create_narration_track(plan: MasterPlan, target: Path, settings: Settings) -> tuple[Path | None, str, dict]:
    """Render and align narration per segment so every story beat has speech."""
    work = target.parent / "narration_segments"
    work.mkdir(parents=True, exist_ok=True)
    fitted: list[Path] = []
    reports: list[dict] = []
    methods: list[str] = []
    for segment in plan.segments:
        raw = work / f"{segment.id}-raw.wav"
        audio, method = create_narration(segment.voiceover, raw, settings, segment.duration_seconds - 0.25)
        methods.append(method)
        raw_duration = _duration(audio) if audio else 0.0
        fitted_path = work / f"{segment.id}-fit.wav"
        _fit_segment(audio, segment.duration_seconds, fitted_path)
        fitted.append(fitted_path)
        reports.append(
            {
                "segment_id": segment.id,
                "source": method,
                "words": len(segment.voiceover.split()),
                "raw_duration_seconds": round(raw_duration, 3),
                "timeline_duration_seconds": segment.duration_seconds,
                "aligned": audio is not None,
            }
        )
    concat = work / "concat.txt"
    concat.write_text("".join(f"file '{path.resolve()}'\n" for path in fitted), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c:a", "pcm_s16le", str(target)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    aligned = sum(item["timeline_duration_seconds"] for item in reports if item["aligned"])
    total = sum(item["timeline_duration_seconds"] for item in reports)
    report = {
        "narration_duration_seconds": round(_duration(target), 3),
        "narration_coverage_percent": round(aligned / total * 100, 1) if total else 0,
        "segments": reports,
    }
    method = "segment-aligned " + ("gemini-tts" if "gemini-tts" in methods else "macos-say" if "macos-say" in methods else "silence")
    return target, method, report
