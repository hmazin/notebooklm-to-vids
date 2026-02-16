"""Write slides (images) and transcript manifest to local output directory."""
from __future__ import annotations

import json
from pathlib import Path
from typing import List

from .scene_detection import Scene


def export_local(
    slides_dir: Path,
    slide_image_paths: List[Path],
    scenes: List[Scene],
    transcripts: List[str],
    output_dir: Path,
    *,
    manifest_name: str = "transcript.json",
) -> Path:
    """
    Write manifest JSON to output_dir. Slides are already in slides_dir (e.g. output/slides/).
    manifest_path will be output_dir/transcript.json with structure:
      { "slides": [ { "index", "start", "end", "image_path", "transcript" }, ... ] }
    Returns path to the manifest file.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    slides_dir = Path(slides_dir)

    # image_path: relative to output_dir for portability
    def rel_path(p: Path) -> str:
        try:
            return str(Path(p).relative_to(output_dir))
        except ValueError:
            return str(p)

    entries = []
    for i, (scene, transcript, img_path) in enumerate(
        zip(scenes, transcripts, slide_image_paths), start=1
    ):
        entries.append({
            "index": i,
            "start": round(scene.start, 2),
            "end": round(scene.end, 2),
            "image_path": rel_path(img_path),
            "transcript": transcript,
        })

    manifest = {"slides": entries}
    manifest_path = output_dir / manifest_name
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    return manifest_path
