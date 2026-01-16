from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


class Emotion(str, Enum):
    HAPPY = "happy"
    NEUTRAL = "neutral"
    FRUSTRATED = "frustrated"


@dataclass(frozen=True)
class EmotionResult:
    emotion: Emotion
    intensity: float  # 0..1
    compound: float  # -1..1


_analyzer = SentimentIntensityAnalyzer()


_EMPHASIS_RE = re.compile(r"(!{2,}|\?{2,}|\b[A-Z]{3,}\b)")


def _emphasis_score(text: str) -> float:
    if not text:
        return 0.0

    matches = _EMPHASIS_RE.findall(text)
    score = 0.0
    for m in matches:
        if "!" in m:
            score += 0.15
        elif "?" in m:
            score += 0.10
        else:
            score += 0.10

    # Mild boost for repeated punctuation at end
    if text.strip().endswith("!!!"):
        score += 0.1

    return min(score, 0.5)


_FRUSTRATION_HINTS = (
    "not working",
    "this is frustrating",
    "why is",
    "i'm annoyed",
    "i am annoyed",
    "angry",
    "furious",
    "upset",
    "terrible",
    "hate",
)


def detect_emotion(text: str) -> EmotionResult:
    """Detect emotion (happy/neutral/frustrated) with an intensity score.

    Intensity is driven by sentiment magnitude + emphasis markers.
    """
    text = (text or "").strip()
    scores = _analyzer.polarity_scores(text)
    compound = float(scores.get("compound", 0.0))

    emphasis = _emphasis_score(text)
    base_intensity = min(abs(compound) * 1.15, 1.0)
    intensity = min(base_intensity + emphasis, 1.0)

    lowered = text.lower()
    has_frustration_hint = any(h in lowered for h in _FRUSTRATION_HINTS)

    # Thresholds tuned for a simple 3-way split
    if compound >= 0.25:
        emotion = Emotion.HAPPY
    elif compound <= -0.25 or has_frustration_hint:
        emotion = Emotion.FRUSTRATED
        intensity = max(intensity, 0.45 if has_frustration_hint else intensity)
    else:
        emotion = Emotion.NEUTRAL
        intensity = min(intensity, 0.35)

    return EmotionResult(emotion=emotion, intensity=float(intensity), compound=compound)
