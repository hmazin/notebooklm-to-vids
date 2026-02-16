"""Load configuration from env and optional config file."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

try:
    import yaml
except ImportError:
    yaml = None


@dataclass
class Config:
    """Pipeline configuration."""

    input_path: Path
    output_dir: Path
    no_google: bool = False
    whisper_model: str = "base"
    scene_threshold: float = 3.0
    credentials_path: Optional[Path] = None
    client_secret_path: Optional[Path] = None

    @classmethod
    def from_env(cls, input_path: Optional[Path] = None, output_dir: Optional[Path] = None) -> "Config":
        """Build config from environment and optional overrides."""
        inp = input_path or Path(os.environ.get("NLM2GVDS_INPUT", "Architectural_Thinking.mp4"))
        if not inp.is_absolute():
            # Resolve relative to cwd
            inp = Path.cwd() / inp
        out = output_dir or Path(os.environ.get("NLM2GVDS_OUTPUT", "output"))
        if not out.is_absolute():
            out = Path.cwd() / out

        creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        secret = os.environ.get("NLM2GVDS_CLIENT_SECRET")
        return cls(
            input_path=inp,
            output_dir=out,
            no_google=os.environ.get("NLM2GVDS_NO_GOOGLE", "").lower() in ("1", "true", "yes"),
            whisper_model=os.environ.get("NLM2GVDS_WHISPER_MODEL", "base"),
            scene_threshold=float(os.environ.get("NLM2GVDS_SCENE_THRESHOLD", "3.0")),
            credentials_path=Path(creds) if creds else None,
            client_secret_path=Path(secret) if secret else None,
        )

    def with_overrides(
        self,
        *,
        input_path: Optional[Path] = None,
        output_dir: Optional[Path] = None,
        no_google: Optional[bool] = None,
        whisper_model: Optional[str] = None,
        scene_threshold: Optional[float] = None,
    ) -> "Config":
        """Return a new config with optional overrides."""
        return Config(
            input_path=input_path or self.input_path,
            output_dir=output_dir or self.output_dir,
            no_google=no_google if no_google is not None else self.no_google,
            whisper_model=whisper_model or self.whisper_model,
            scene_threshold=scene_threshold if scene_threshold is not None else self.scene_threshold,
            credentials_path=self.credentials_path,
            client_secret_path=self.client_secret_path,
        )
