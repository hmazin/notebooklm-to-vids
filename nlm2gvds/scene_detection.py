"""Slide (scene) detection using PySceneDetect."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

from scenedetect import detect, AdaptiveDetector
from scenedetect.scene_detector import SceneDetector


@dataclass
class Scene:
    """A single scene (slide) with start and end time in seconds."""

    start: float
    end: float
    index: int

    @property
    def duration(self) -> float:
        return self.end - self.start


def detect_scenes(
    video_path: Path,
    threshold: float = 3.0,
    detector: SceneDetector | None = None,
) -> List[Scene]:
    """
    Detect scene boundaries in the video. Returns a list of Scene with start/end in seconds.
    For slide-style videos, AdaptiveDetector works well for hard cuts.
    """
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    if detector is None:
        detector = AdaptiveDetector(adaptive_threshold=threshold)

    scene_list = detect(
        str(video_path),
        detector,
        show_progress=False,
    )

    # scene_list is list of (start, end) FrameTimecode; get_seconds() for numeric time
    scenes: List[Scene] = []
    for i, (start_ft, end_ft) in enumerate(scene_list):
        start_sec = start_ft.get_seconds()
        end_sec = end_ft.get_seconds()
        scenes.append(Scene(start=start_sec, end=end_sec, index=i + 1))

    # If we have no scenes, treat whole video as one scene
    if not scenes:
        scenes = [Scene(start=0.0, end=1.0, index=1)]

    return scenes
