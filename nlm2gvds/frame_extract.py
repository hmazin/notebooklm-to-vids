"""Extract one frame per scene from video using FFmpeg."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import List

from .scene_detection import Scene


def extract_frames(
    video_path: Path,
    scenes: List[Scene],
    output_dir: Path,
    *,
    use_middle: bool = True,
    image_format: str = "png",
) -> List[Path]:
    """
    Extract one frame per scene. By default uses the middle of each segment to avoid transitions.
    Returns list of paths to saved images (e.g. output_dir/slide_001.png).
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    paths: List[Path] = []
    for scene in scenes:
        # Pick timestamp: middle of segment to avoid transition artifacts
        if use_middle:
            t = scene.start + (scene.duration / 2.0)
        else:
            t = scene.end - 0.1
        t = max(0.0, t)

        out_name = f"slide_{scene.index:03d}.{image_format}"
        out_path = output_dir / out_name

        cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            str(t),
            "-i",
            str(video_path),
            "-vframes",
            "1",
            "-q:v",
            "2",
            str(out_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        paths.append(out_path)

    return paths
