from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from .emotion import EmotionResult, detect_emotion
from .tts import ensure_output_path, synthesize_to_file_sync


APP_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = APP_DIR / "_outputs"
UI_PATH = APP_DIR / "web" / "ui.html"


class SynthesizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    voice: str = Field(default="en-US-JennyNeural", min_length=3, max_length=100)


class SynthesizeResponse(BaseModel):
    emotion: str
    intensity: float
    compound: float
    audio_url: str


app = FastAPI(title="The Empathy Engine")


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse(UI_PATH.read_text(encoding="utf-8"))


@app.post("/api/synthesize", response_model=SynthesizeResponse)
def synthesize(req: SynthesizeRequest) -> SynthesizeResponse:
    result: EmotionResult = detect_emotion(req.text)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    file_stem = uuid.uuid4().hex
    requested_path = ensure_output_path(OUTPUT_DIR / file_stem)
    written_path = synthesize_to_file_sync(
        text=req.text,
        emotion_result=result,
        voice=req.voice,
        output_path=requested_path,
        engine="auto",
    )

    file_name = written_path.name

    return SynthesizeResponse(
        emotion=result.emotion.value,
        intensity=result.intensity,
        compound=result.compound,
        audio_url=f"/audio/{file_name}",
    )


@app.get("/audio/{file_name}")
def audio(file_name: str) -> FileResponse:
    path = (OUTPUT_DIR / file_name).resolve()
    if OUTPUT_DIR not in path.parents:
        # Basic traversal protection
        raise HTTPException(status_code=400, detail="Invalid file name")

    if not path.exists():
        raise HTTPException(status_code=404, detail="Audio not found")

    media_type = "audio/mpeg" if path.suffix.lower() == ".mp3" else "audio/wav"
    return FileResponse(path, media_type=media_type, filename=file_name)


def main() -> None:
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("empathy_engine.app:app", host="127.0.0.1", port=port, reload=False)


if __name__ == "__main__":
    main()
