"""Extract audio from MP4 and transcribe with Whisper; return segments with timestamps."""
from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import whisper


def extract_audio(video_path: Path, wav_path: Optional[Path] = None) -> Path:
    """Extract audio from MP4 to 16 kHz mono WAV for Whisper. Returns path to WAV."""
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")
    if wav_path is None:
        fd, wav_path = tempfile.mkstemp(suffix=".wav")
        import os
        os.close(fd)
        wav_path = Path(wav_path)
    else:
        wav_path = Path(wav_path)

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-ac",
        "1",
        str(wav_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return wav_path


@dataclass
class TranscriptSegment:
    """A single transcript segment with start/end in seconds and text."""
    start: float
    end: float
    text: str


def transcribe(
    audio_path: Path,
    model_size: str = "base",
    model: Optional[whisper.Whisper] = None,
) -> tuple[str, List[TranscriptSegment]]:
    """
    Transcribe audio with Whisper. Returns (full_text, segments) where segments have start, end, text.
    """
    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio not found: {audio_path}")

    if model is None:
        model = whisper.load_model(model_size)

    result = model.transcribe(str(audio_path), word_timestamps=False)
    full_text = result.get("text", "").strip()
    segments: List[TranscriptSegment] = []
    for s in result.get("segments", []):
        start = float(s.get("start", 0))
        end = float(s.get("end", 0))
        text = (s.get("text") or "").strip()
        if text:
            segments.append(TranscriptSegment(start=start, end=end, text=text))

    return full_text, segments


def transcribe_video(
    video_path: Path,
    model_size: str = "base",
    keep_wav: bool = False,
    wav_path: Optional[Path] = None,
) -> tuple[str, List[TranscriptSegment]]:
    """
    Extract audio from video and transcribe. Returns (full_text, segments).
    If keep_wav is False, temp WAV is deleted.
    """
    video_path = Path(video_path)
    if wav_path is None and not keep_wav:
        wav = extract_audio(video_path)
        try:
            return transcribe(wav, model_size=model_size)
        finally:
            wav.unlink(missing_ok=True)
    else:
        wav = extract_audio(video_path, wav_path=wav_path)
        return transcribe(wav, model_size=model_size)
