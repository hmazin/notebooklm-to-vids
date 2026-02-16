"""Orchestrate the full pipeline: detect -> extract -> transcribe -> align -> export."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from .align import align_transcript_to_slides
from .config import Config
from .export_local import export_local
from .export_slides import create_slides_presentation
from .frame_extract import extract_frames
from .scene_detection import detect_scenes
from .transcribe import transcribe_video

logger = logging.getLogger(__name__)


def run(
    config: Config,
    *,
    skip_google_on_error: bool = True,
) -> dict:
    """
    Run the full pipeline. Returns dict with:
      - manifest_path: Path to transcript.json
      - slides_dir: Path to slides images directory
      - slides_url: Optional Google Slides URL (if Google export succeeded)
    """
    video_path = config.input_path
    output_dir = config.output_dir
    if not video_path.exists():
        raise FileNotFoundError(f"Input video not found: {video_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    slides_dir = output_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)

    # 1. Scene detection
    logger.info("Detecting scenes...")
    scenes = detect_scenes(video_path, threshold=config.scene_threshold)
    logger.info("Detected %d scenes", len(scenes))

    # 2. Frame extraction
    logger.info("Extracting frames...")
    slide_image_paths = extract_frames(video_path, scenes, slides_dir)
    logger.info("Extracted %d frames", len(slide_image_paths))

    # 3. Transcribe
    logger.info("Transcribing audio (Whisper %s)...", config.whisper_model)
    _full_text, segments = transcribe_video(video_path, model_size=config.whisper_model)
    logger.info("Got %d transcript segments", len(segments))

    # 4. Align transcript to slides
    transcripts = align_transcript_to_slides(scenes, segments)

    # 5. Local export (always)
    manifest_path = export_local(
        slides_dir=slides_dir,
        slide_image_paths=slide_image_paths,
        scenes=scenes,
        transcripts=transcripts,
        output_dir=output_dir,
    )
    logger.info("Local export: %s", manifest_path)

    result = {
        "manifest_path": manifest_path,
        "slides_dir": slides_dir,
        "slides_url": None,
    }

    # 6. Google Slides (when credentials and not --no-google)
    if not config.no_google:
        try:
            from .export_slides import _GOOGLE_AVAILABLE
            if not _GOOGLE_AVAILABLE:
                logger.warning("Google libraries not installed; skipping Slides export")
            else:
                title = video_path.stem.replace("_", " ").replace("-", " ")
                url = create_slides_presentation(
                    title=title,
                    slide_image_paths=slide_image_paths,
                    transcripts=transcripts,
                    client_secret_path=config.client_secret_path,
                    credentials_path=config.credentials_path,
                )
                result["slides_url"] = url
                logger.info("Google Slides: %s", url)
        except Exception as e:
            logger.warning("Google Slides export failed: %s", e)
            if not skip_google_on_error:
                raise

    return result
