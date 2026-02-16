"""
notebooklm-to-vids (package name: nlm2gvds).

Takes a NotebookLM video export (MP4), detects slide boundaries, extracts one frame
per slide, transcribes audio with Whisper, and aligns transcript to each slide.
Output: local slides + transcript.json; optionally a Google Slides presentation
for use in Google Vids (File > Convert to Video).
"""

__version__ = "0.1.0"
