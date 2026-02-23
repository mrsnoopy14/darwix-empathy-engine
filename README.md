# The Empathy Engine (Darwix AI Challenge 1)

## Live Demo

You can access the running app on your local network:

**Live link:** [http://192.168.31.73:8000](http://192.168.31.73:8000)

The Empathy Engine is a small service that:
1) Accepts **text input**
2) Detects the text emotion (**Happy / Neutral / Frustrated**) with an **intensity score**
3) Generates **playable speech audio** by modulating vocal parameters (rate, pitch, volume)

It includes:
- A **CLI** for one-shot generation.
- A **FastAPI web UI** to paste text and instantly play the result in-browser.

## Capabilities (mapped to the challenge requirements)

- **Text Input**: CLI `--text` or API `POST /api/synthesize`.
- **Emotion Detection**: 3-way classifier (Happy / Neutral / Frustrated) + intensity scaling.
- **Vocal Parameter Modulation**:
	- Primary (neural): `edge-tts` controls **rate + pitch + volume** → `.mp3`
	- Fallback (offline): `pyttsx3` controls **rate + volume** → `.wav`
- **Audio Output**: always produces a playable file and serves it via `/audio/...`.

## Tech choices

- **Emotion/Sentiment**: VADER sentiment (fast, deterministic baseline) + simple heuristics for “emphasis”.
- **TTS**:
	- Primary: `edge-tts` (Microsoft neural voices) for more natural speech.
	- Fallback: `pyttsx3` so the project still runs offline / in restricted networks.

### API keys
No API keys are required.

> Note: `edge-tts` requires internet access and may fail in some networks (e.g., HTTP 403). In that case the service automatically falls back to `pyttsx3`.

---

## Setup (Windows / PowerShell)

### 1) Create & activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies

```powershell
pip install -r requirements.txt
```

---

## Run (Web UI)

### Option A: default port (8000)

```powershell
python -m empathy_engine.app
```

Open:
- http://127.0.0.1:8000

### Option B: choose a different port

If port `8000` is already in use:

```powershell
$env:PORT=8001
python -m empathy_engine.app
```

Open:
- http://127.0.0.1:8001

---

## Run (CLI)

### Basic usage

```powershell
python -m empathy_engine.cli --text "I’m really excited about this!" --out out
```

The CLI prints the detected emotion and writes either:
- `out.mp3` (when `edge-tts` succeeds)
- `out.wav` (offline fallback)

### Useful flags

- `--voice` (default: `en-US-JennyNeural`) — voice for `edge-tts`
- `--engine auto|edge|pyttsx3` (default: `auto`)

Force offline mode:

```powershell
python -m empathy_engine.cli --engine pyttsx3 --text "This is not working!!!" --out out
```

---

## Design notes: Emotion → Voice mapping

### 1) Emotion detection

We compute VADER `compound` score in $[-1, 1]$ and use thresholds:
- `compound >= 0.25` → Happy
- `compound <= -0.25` → Frustrated
- otherwise → Neutral

We also add a small “emphasis” boost for markers like `!!!`, `??`, and ALL CAPS.

### 2) Intensity scaling

Intensity is $0..1$ and is driven by:
- sentiment magnitude (`abs(compound)`)
- emphasis markers

More intense text produces stronger prosody changes.

### 3) Voice parameter modulation

Emotion maps to a specific parameter configuration:
- **Happy**: faster rate, higher pitch (if supported), slightly louder
- **Frustrated**: slower rate, lower pitch (if supported), slightly quieter
- **Neutral**: near baseline

Implementation:
- Mapping function: `map_emotion_to_voice_params()` in `empathy_engine/tts.py`
- Emotion detection: `detect_emotion()` in `empathy_engine/emotion.py`

---

## Repo structure

- `empathy_engine/emotion.py` — emotion classification + intensity
- `empathy_engine/tts.py` — voice parameter mapping + TTS backends
- `empathy_engine/app.py` — FastAPI server + HTML UI
- `empathy_engine/cli.py` — CLI entrypoint
- `tests/test_emotion.py` — basic tests for emotion detection

