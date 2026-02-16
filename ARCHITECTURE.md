# Architecture

This document describes how **notebooklm-to-vids** works: the pipeline stages, modules, and data flow.

---

## Pipeline overview

```
Input MP4
    |
    v
+------------------+
| Scene detection  |  PySceneDetect (AdaptiveDetector) -> list of (start, end) per slide
+------------------+
    |
    +---> Frame extraction (FFmpeg: one frame per scene) -> slide_001.png, ...
    |
    v
+------------------+
| Audio extraction |  FFmpeg -> 16 kHz mono WAV
+------------------+
    |
    v
+------------------+
| Transcription    |  Whisper -> segments with (start, end, text)
+------------------+
    |
    v
+------------------+
| Alignment        |  Map Whisper segments to slide time ranges -> one transcript per slide
+------------------+
    |
    v
+------------------+
| Export           |  Local: slides/ + transcript.json
|                  |  Optional: Google Drive upload + Slides API (image + speaker notes per slide)
+------------------+
```

---

## Modules

### `nlm2gvds.config`

- **Config** dataclass: `input_path`, `output_dir`, `no_google`, `whisper_model`, `scene_threshold`, `credentials_path`, `client_secret_path`.
- **Config.from_env()** — Builds config from environment variables.
- **Config.with_overrides()** — Returns a new config with specified overrides (used by CLI/GUI).

### `nlm2gvds.scene_detection`

- **Scene** dataclass: `start`, `end` (seconds), `index`.
- **detect_scenes(video_path, threshold, detector)** — Runs PySceneDetect (default: `AdaptiveDetector`), returns `List[Scene]`. If no scenes are found, treats the whole video as one scene.

### `nlm2gvds.frame_extract`

- **extract_frames(video_path, scenes, output_dir, ...)** — For each scene, extracts one frame (by default at the middle of the segment) using FFmpeg. Saves as `slide_001.png`, etc. Returns list of paths.

### `nlm2gvds.transcribe`

- **TranscriptSegment** dataclass: `start`, `end` (seconds), `text`.
- **extract_audio(video_path, wav_path)** — FFmpeg: MP4 → 16 kHz mono WAV for Whisper.
- **transcribe(audio_path, model_size, model)** — Whisper transcribes the WAV; returns `(full_text, List[TranscriptSegment])`.
- **transcribe_video(video_path, ...)** — Extracts audio (temp or given path), transcribes, optionally deletes temp WAV. Returns same as `transcribe`.

### `nlm2gvds.align`

- **align_transcript_to_slides(scenes, segments)** — For each scene `[t_start, t_end]`, collects all Whisper segments that overlap that interval and concatenates their text. Returns `List[str]` (one string per slide).

### `nlm2gvds.export_local`

- **export_local(slides_dir, slide_image_paths, scenes, transcripts, output_dir, manifest_name)** — Writes `transcript.json` under `output_dir` with structure `{ "slides": [ { "index", "start", "end", "image_path", "transcript" }, ... ] }`. Returns path to the manifest file.

### `nlm2gvds.export_slides`

- **create_slides_presentation(title, slide_image_paths, transcripts, ...)** — Uses Google OAuth or service account. Uploads each image to Drive (shared “anyone with link”), creates a new Slides presentation, adds one slide per image (via Slides API `createImage` with Drive URL), then fills speaker notes with the transcript for each slide. Removes the default blank first slide. Returns the presentation edit URL.
- **Credentials:** Looks for `GOOGLE_APPLICATION_CREDENTIALS` (service account) or `client_secret.json` (OAuth). Token is stored under `~/.nlm2gvds_token.json` for OAuth.

### `nlm2gvds.main`

- **run(config, skip_google_on_error)** — Runs the full pipeline in order: detect scenes → extract frames → transcribe video → align transcript to slides → export local (always) → optionally create Google Slides. Returns dict: `manifest_path`, `slides_dir`, `slides_url` (or None).

### `nlm2gvds.gui`

- **main_gui()** — Tkinter UI: input/output paths, options (skip Google, Whisper model, scene threshold), Run button, log area, “Open output folder” and “Open Google Slides” after success. Runs **run()** in a background thread and uses a queue to display log messages.

### `nlm2gvds.__main__`

- **main()** — Argparse CLI: `--input`, `--output-dir`, `--no-google`, `--whisper-model`, `--scene-threshold`, `-v`. Builds Config, calls **run()**, prints result paths and Slides URL.

---

## Data flow (types)

- **Scenes:** `List[Scene]` with `start`, `end`, `index`.
- **Slide images:** `List[Path]` (e.g. `output/slides/slide_001.png`).
- **Whisper segments:** `List[TranscriptSegment]` with `start`, `end`, `text`.
- **Transcripts per slide:** `List[str]` (same length as scenes).
- **Manifest:** JSON with `slides: [{ index, start, end, image_path, transcript }]`.

---

## Dependencies

- **scenedetect[opencv]** — Scene/slide boundary detection.
- **openai-whisper** — Speech-to-text with segment timestamps.
- **google-api-python-client**, **google-auth-oauthlib**, **google-auth-httplib2** — Google Drive and Slides API (optional).
- **PyYAML** — Optional for YAML config (currently config is env/CLI).
- **FFmpeg** — System dependency; used for audio extraction and frame extraction.

---

## Extending

- **Different scene detector:** Pass a custom `detector` to `detect_scenes()` (e.g. `ContentDetector`).
- **Different Whisper backend:** Replace or wrap `transcribe.transcribe()` to return the same segment format.
- **Other export targets:** Add a new export module that consumes `slide_image_paths`, `scenes`, and `transcripts`; call it from `main.run()` after local export.
