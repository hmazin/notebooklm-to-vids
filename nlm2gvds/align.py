"""Align Whisper transcript segments to slide (scene) time ranges."""
from __future__ import annotations

from typing import List

from .scene_detection import Scene
from .transcribe import TranscriptSegment


def align_transcript_to_slides(
    scenes: List[Scene],
    segments: List[TranscriptSegment],
) -> List[str]:
    """
    For each scene [t_start, t_end], collect all Whisper segments that overlap
    that interval and concatenate their text. Returns one transcript string per slide.
    """
    result: List[str] = []
    for scene in scenes:
        parts: List[str] = []
        for seg in segments:
            # Overlap: segment.start < scene.end and segment.end > scene.start
            if seg.start < scene.end and seg.end > scene.start:
                parts.append(seg.text)
        result.append(" ".join(parts).strip() if parts else "")
    return result
