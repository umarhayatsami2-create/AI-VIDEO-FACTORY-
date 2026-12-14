"""Configuration loading for AI Video Factory."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

DEFAULT_CONFIG = Path("config/settings.toml")


class ConfigError(ValueError):
    """Raised when project configuration is missing or invalid."""


def load_config(path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    """Load TOML configuration without exposing secret values."""
    if not path.is_file():
        raise ConfigError(
            f"Configuration not found: {path}. "
            "Copy config/settings.example.toml to config/settings.toml first."
        )

    try:
        with path.open("rb") as handle:
            config = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Invalid TOML configuration: {exc}") from exc

    validate_config(config)
    return config


def validate_config(config: dict[str, Any]) -> None:
    """Validate the small set of required, non-secret settings."""
    production = config.get("production")
    if not isinstance(production, dict):
        raise ConfigError("Missing [production] section.")

    videos_per_day = production.get("videos_per_day")
    if not isinstance(videos_per_day, int) or isinstance(videos_per_day, bool):
        raise ConfigError("production.videos_per_day must be an integer.")
    if not 1 <= videos_per_day <= 3:
        raise ConfigError("production.videos_per_day must be between 1 and 3.")

    output_dir = production.get("output_dir")
    if not isinstance(output_dir, str) or not output_dir.strip():
        raise ConfigError("production.output_dir must be a non-empty string.")
