from __future__ import annotations

import argparse
import sys

from .emotion import detect_emotion
from .tts import ensure_output_path, synthesize_to_file_sync


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="The Empathy Engine - emotion-aware TTS")
    p.add_argument("--text", required=True, help="Input text to synthesize")
    p.add_argument("--out", default="out.mp3", help="Output .mp3 path")
    p.add_argument("--voice", default="en-US-JennyNeural", help="Edge TTS voice name")
    p.add_argument(
        "--engine",
        default="auto",
        choices=["auto", "edge", "pyttsx3"],
        help="TTS backend to use: auto (try edge-tts then fallback), edge, or pyttsx3",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    result = detect_emotion(args.text)
    out_path = ensure_output_path(args.out)

    print(f"Emotion: {result.emotion} (intensity={result.intensity:.2f}, compound={result.compound:.2f})")
    written = synthesize_to_file_sync(
        text=args.text,
        emotion_result=result,
        voice=args.voice,
        output_path=out_path,
        engine=args.engine,
    )
    print(f"Wrote: {written}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
