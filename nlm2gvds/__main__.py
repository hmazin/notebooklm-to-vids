"""CLI entrypoint: python -m nlm2gvds --input video.mp4 --output-dir output [--no-google]."""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .config import Config
from .main import run

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="NotebookLM MP4 → slides + transcripts; optional Google Slides export for Google Vids.",
    )
    parser.add_argument(
        "--input",
        "-i",
        type=Path,
        default=Path("Architectural_Thinking.mp4"),
        help="Input MP4 path (default: Architectural_Thinking.mp4)",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        type=Path,
        default=Path("output"),
        help="Output directory (default: output)",
    )
    parser.add_argument(
        "--no-google",
        action="store_true",
        help="Skip Google Slides export (local export only)",
    )
    parser.add_argument(
        "--whisper-model",
        choices=("tiny", "base", "small", "medium", "large"),
        default="base",
        help="Whisper model size (default: base)",
    )
    parser.add_argument(
        "--scene-threshold",
        type=float,
        default=3.0,
        help="Scene detection threshold (default: 3.0)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Verbose logging",
    )
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    config = Config.from_env().with_overrides(
        input_path=args.input,
        output_dir=args.output_dir,
        no_google=args.no_google,
        whisper_model=args.whisper_model,
        scene_threshold=args.scene_threshold,
    )

    try:
        result = run(config)
        if result.get("slides_url"):
            print("\nGoogle Slides (open and use File > Convert to Video in Google Vids):")
            print(result["slides_url"])
        print("\nLocal export:")
        print(f"  Manifest: {result['manifest_path']}")
        print(f"  Slides:   {result['slides_dir']}")
        return 0
    except FileNotFoundError as e:
        logger.error("%s", e)
        return 1
    except Exception as e:
        logger.exception("%s", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
