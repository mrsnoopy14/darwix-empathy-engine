from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import edge_tts
import pyttsx3

from .emotion import Emotion, EmotionResult


AudioFormat = Literal["mp3", "wav"]
TTSEngine = Literal["auto", "edge", "pyttsx3"]


@dataclass(frozen=True)
class VoiceParams:
    rate: str
    pitch: str
    volume: str


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def map_emotion_to_voice_params(result: EmotionResult) -> VoiceParams:
    """Map emotion + intensity to SSML prosody parameters.

    We keep the mapping simple and reviewable:
    - Happy: faster, higher pitch, slightly louder
    - Frustrated: slower, lower pitch, slightly quieter
    - Neutral: near baseline

    Intensity scales the magnitude.
    """
    intensity = _clamp(result.intensity, 0.0, 1.0)

    if result.emotion == Emotion.HAPPY:
        rate_pct = 4 + int(18 * intensity)      # +4% .. +22%
        pitch_hz = 6 + int(26 * intensity)      # +6Hz .. +32Hz
        volume_pct = 0 + int(10 * intensity)    # +0% .. +10%
        return VoiceParams(rate=f"+{rate_pct}%", pitch=f"+{pitch_hz}Hz", volume=f"+{volume_pct}%")

    if result.emotion == Emotion.FRUSTRATED:
        rate_pct = 6 + int(18 * intensity)      # -6% .. -24%
        pitch_hz = 8 + int(30 * intensity)      # -8Hz .. -38Hz
        volume_pct = 2 + int(10 * intensity)    # -2% .. -12%
        return VoiceParams(rate=f"-{rate_pct}%", pitch=f"-{pitch_hz}Hz", volume=f"-{volume_pct}%")

    # Neutral
    rate_pct = int(4 * intensity)              # +0% .. +4%
    pitch_hz = int(4 * intensity)              # +0Hz .. +4Hz
    volume_pct = int(2 * intensity)            # +0% .. +2%
    sign_rate = "+" if rate_pct >= 0 else "-"
    sign_pitch = "+" if pitch_hz >= 0 else "-"
    sign_volume = "+" if volume_pct >= 0 else "-"
    return VoiceParams(
        rate=f"{sign_rate}{abs(rate_pct)}%",
        pitch=f"{sign_pitch}{abs(pitch_hz)}Hz",
        volume=f"{sign_volume}{abs(volume_pct)}%",
    )


async def synthesize_to_file(
    *,
    text: str,
    params: VoiceParams,
    voice: str,
    output_path: Path,
    format: AudioFormat = "mp3",
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if format != "mp3":
        raise ValueError("edge-tts backend only supports mp3 in this project.")

    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=params.rate,
        volume=params.volume,
        pitch=params.pitch,
    )
    await communicate.save(str(output_path))
    return output_path


def _synthesize_pyttsx3_to_wav_sync(*, text: str, emotion_result: EmotionResult, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    engine = pyttsx3.init()

    base_rate = int(engine.getProperty("rate") or 200)
    base_volume = float(engine.getProperty("volume") or 1.0)

    intensity = _clamp(emotion_result.intensity, 0.0, 1.0)

    if emotion_result.emotion == Emotion.HAPPY:
        rate = int(base_rate * (1.02 + 0.18 * intensity))
        volume = _clamp(base_volume + (0.08 * intensity), 0.0, 1.0)
    elif emotion_result.emotion == Emotion.FRUSTRATED:
        rate = int(base_rate * (0.98 - 0.20 * intensity))
        volume = _clamp(base_volume - (0.10 * intensity), 0.0, 1.0)
    else:
        rate = int(base_rate * (1.00 + 0.04 * intensity))
        volume = _clamp(base_volume, 0.0, 1.0)

    engine.setProperty("rate", rate)
    engine.setProperty("volume", volume)

    engine.save_to_file(text, str(output_path))
    engine.runAndWait()
    return output_path


def synthesize_to_file_sync(
    *,
    text: str,
    emotion_result: EmotionResult,
    voice: str,
    output_path: Path,
    engine: TTSEngine = "auto",
) -> Path:
    params = map_emotion_to_voice_params(emotion_result)

    # Prefer edge-tts (neural) when requested/available, else fall back to offline pyttsx3.
    want_edge = engine in ("auto", "edge")
    want_pyttsx3 = engine in ("auto", "pyttsx3")

    if want_edge:
        mp3_path = output_path.with_suffix(".mp3")
        try:
            try:
                return asyncio.run(
                    synthesize_to_file(text=text, params=params, voice=voice, output_path=mp3_path)
                )
            except RuntimeError:
                # If already in an event loop, use a dedicated loop.
                loop = asyncio.new_event_loop()
                try:
                    asyncio.set_event_loop(loop)
                    return loop.run_until_complete(
                        synthesize_to_file(text=text, params=params, voice=voice, output_path=mp3_path)
                    )
                finally:
                    loop.close()
                    asyncio.set_event_loop(None)
        except Exception:
            if not want_pyttsx3:
                raise

    wav_path = output_path.with_suffix(".wav")
    return _synthesize_pyttsx3_to_wav_sync(text=text, emotion_result=emotion_result, output_path=wav_path)


def ensure_output_path(path: str | os.PathLike[str]) -> Path:
    p = Path(path)
    return p
