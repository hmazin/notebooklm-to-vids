# notebooklm-to-vids

Turn a **NotebookLM video export (MP4)** into **slides and per-slide transcripts**, then optionally into a **Google Vids** project via Google Slides.

- **Input:** One MP4 file (e.g. from NotebookLM Video Overview).
- **Output (always):** A folder of slide images (`slide_001.png`, …) and a `transcript.json` manifest with start/end times and transcript text per slide.
- **Output (optional):** A **Google Slides** presentation (one slide per frame, transcript in speaker notes). You then use **Google Vids → File → Convert to Video** to create a Vids project.

---

**Documentation index:** [DOCS.md](DOCS.md) — links to all docs.

## Table of contents

- [Requirements](#requirements)
- [Install](#install)
- [Quick start](#quick-start)
- [Usage](#usage)
  - [GUI](#gui-recommended)
  - [Command line](#command-line)
- [Output](#output)
- [How to get the result into Google Vids](#how-to-get-the-result-into-google-vids)
- [Setting up Google credentials](#setting-up-google-credentials-step-by-step)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [How it works](#how-it-works)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Requirements

- **Python 3.10+**
- **FFmpeg** (on PATH; used for audio extraction and frame export)
- **PyTorch** (for Whisper; install separately if needed, e.g. `pip install torch`)

Google Slides export also needs the packages in `requirements.txt` (Google API client and OAuth).

---

## Install

```bash
cd notebooklm-to-vids
pip install -r requirements.txt
```

Optional: create a virtual environment first:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## Quick start

1. Put a NotebookLM MP4 in the project folder (or anywhere) and note its path.
2. Run the GUI: `python -m nlm2gvds.gui` or `python run_gui.py`.
3. Choose the MP4, set the output directory, then click **Run pipeline**.
4. When done, open the output folder to see slides and `transcript.json`. If you set up Google credentials and did not skip Google export, click **Open Google Slides**, then in Google Vids use **File → Convert to Video** with that presentation.

---

## Usage

### GUI (recommended)

```bash
python -m nlm2gvds.gui
# or
python run_gui.py
```

- **Input MP4:** Path to the NotebookLM export (e.g. `Architectural_Thinking.mp4`).
- **Output directory:** Where to write `slides/` and `transcript.json`.
- **Skip Google Slides export:** Check to do local-only export.
- **Whisper:** Model size (`tiny`–`large`); larger = better accuracy, slower.
- **Scene threshold:** Sensitivity of slide-boundary detection (default 3.0).
- **Run pipeline:** Runs the full pipeline; log appears in the window.
- **Open output folder / Open Google Slides:** Available after a successful run.

### Command line

```bash
# Defaults: input=Architectural_Thinking.mp4, output=output/
python -m nlm2gvds

# Custom input and output
python -m nlm2gvds --input path/to/notebooklm_video.mp4 --output-dir my_output

# Local only (no Google Slides)
python -m nlm2gvds --no-google

# Whisper model and scene detection
python -m nlm2gvds --whisper-model small --scene-threshold 3.0

# Verbose logging
python -m nlm2gvds -v
```

---

## Output

### Local (always)

- **`<output_dir>/slides/`**  
  One image per detected slide: `slide_001.png`, `slide_002.png`, …

- **`<output_dir>/transcript.json`**  
  Manifest listing each slide with:
  - `index` — slide number
  - `start`, `end` — time range in seconds
  - `image_path` — path to the slide image (relative to output dir)
  - `transcript` — text for that slide (aligned from Whisper)

### Google Slides (optional)

When Google credentials are configured and you do not use `--no-google` (or “Skip Google Slides export” in the GUI):

- A new **Google Slides** presentation is created.
- Each slide is one frame image; the transcript is in **speaker notes**.
- The CLI prints the presentation URL; the GUI offers **Open Google Slides**.

---

## How to get the result into Google Vids

Google Vids has no public API. The supported path is:

1. **Create the deck** — Run the pipeline with Google export enabled and [credentials](#setting-up-google-credentials-step-by-step) set. You get a Google Slides URL.
2. **Open the deck** — Open that URL; each slide has the transcript in speaker notes.
3. **Convert in Vids** — In [Google Vids](https://vids.google.com): **File → Convert to Video** (or **Convert Slides**), then select this presentation. With AI, speaker notes are used as the script/voiceover.
4. **Edit and export** — Adjust scenes and export from Google Vids as usual.

Summary: **notebooklm-to-vids → Google Slides (with notes) → Google Vids “Convert to Video” → your video project.**

---

## Setting up Google credentials (step-by-step)

**Full guide:** [GOOGLE_SETUP.md](GOOGLE_SETUP.md)

Short version:

1. Go to [Google Cloud Console](https://console.cloud.google.com) and sign in.
2. Create or select a project; enable **Google Drive API** and **Google Slides API** (APIs & Services → Library).
3. If prompted, configure the **OAuth consent screen** (External, app name, your email).
4. **APIs & Services → Credentials → Create credentials → OAuth client ID** → **Desktop app** → Create → **Download JSON**.
5. Save the file as **`client_secret.json`** in the **notebooklm-to-vids** project folder (same folder as `run_gui.py`).
6. Run the pipeline without “Skip Google Slides export”; a browser will open for sign-in and permission. A token is saved for future runs.

If no valid credentials are found or `--no-google` is used, only local export runs.

**Alternative:** Use a **service account** and set `GOOGLE_APPLICATION_CREDENTIALS` to its JSON path. See [GOOGLE_SETUP.md](GOOGLE_SETUP.md).

---

## Configuration

Environment variables (all optional):

| Variable | Description |
|----------|-------------|
| `NLM2GVDS_INPUT` | Default input MP4 path |
| `NLM2GVDS_OUTPUT` | Default output directory |
| `NLM2GVDS_NO_GOOGLE` | `1`, `true`, or `yes` to skip Google export |
| `NLM2GVDS_WHISPER_MODEL` | `tiny`, `base`, `small`, `medium`, `large` |
| `NLM2GVDS_SCENE_THRESHOLD` | Scene detection sensitivity (default `3.0`) |
| `NLM2GVDS_CLIENT_SECRET` | Path to OAuth client secret JSON |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to service account JSON (for Google export) |

---

## Project structure

```
notebooklm-to-vids/
├── README.md              # This file
├── GOOGLE_SETUP.md        # Step-by-step Google credentials
├── ARCHITECTURE.md        # Pipeline and module overview
├── requirements.txt
├── run_gui.py             # GUI launcher
├── nlm2gvds/              # Main package
│   ├── __init__.py
│   ├── config.py         # Configuration from env/args
│   ├── scene_detection.py # Slide boundaries (PySceneDetect)
│   ├── frame_extract.py   # One frame per slide (FFmpeg)
│   ├── transcribe.py      # Audio → Whisper → segments
│   ├── align.py           # Align transcript to slides
│   ├── export_local.py    # Write slides/ + transcript.json
│   ├── export_slides.py   # Google Drive + Slides API
│   ├── main.py            # Pipeline orchestration
│   ├── gui.py             # Tkinter GUI
│   └── __main__.py        # CLI entrypoint
└── Architectural_Thinking.mp4   # Optional sample input
```

---

## How it works

See [ARCHITECTURE.md](ARCHITECTURE.md) for details. In short:

1. **Scene detection** — PySceneDetect finds slide boundaries (start/end times).
2. **Frame extraction** — One frame per scene (middle of segment) via FFmpeg.
3. **Transcription** — Audio is extracted to WAV, then transcribed with Whisper (with segment timestamps).
4. **Alignment** — Whisper segments are mapped to each slide’s time range; concatenated text becomes the slide transcript.
5. **Local export** — Slide images and `transcript.json` are written.
6. **Google Slides (optional)** — Images are uploaded to Drive; a Slides presentation is created with one slide per image and transcript in speaker notes.

---

## Troubleshooting

- **“Video not found”** — Check the input path; use an absolute path or run from the project directory.
- **“client_secret not found”** — Put `client_secret.json` in the project folder or set `NLM2GVDS_CLIENT_SECRET` to its path.
- **“FFmpeg not found”** — Install FFmpeg and ensure it is on your PATH.
- **Whisper slow or OOM** — Use a smaller model (`tiny` or `base`) or a machine with more RAM/GPU.
- **Too many or too few slides** — Adjust `--scene-threshold` (higher = fewer scenes, lower = more).
- **Google “App not verified”** — For personal use, use **Advanced → Go to … (unsafe)** to continue.

---

## License

Use and modify as you like.
