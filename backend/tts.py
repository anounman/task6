from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

from .config import Settings


def _gemini_tts(text: str, target: Path, settings: Settings) -> Path:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    response = client.models.generate_content(
        model=settings.tts_model,
        contents=f"Read this as a confident, natural commercial voiceover. Keep it concise and warm:\n{text}",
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
        [say, "-v", "Samantha", "-r", "175", "-o", str(aiff), text],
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


def create_narration(text: str, target: Path, settings: Settings) -> tuple[Path | None, str]:
    target.parent.mkdir(parents=True, exist_ok=True)
    if settings.gemini_api_key:
        try:
            return _gemini_tts(text, target, settings), "gemini-tts"
        except Exception:
            pass
    try:
        local = _system_tts(text, target)
        if local:
            return local, "macos-say"
    except Exception:
        pass
    return None, "none"

