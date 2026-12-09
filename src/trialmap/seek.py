from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import yaml

VALID_TEMPLATES = ("q1", "q2", "q3")
VALID_PARAM_KEYS = ("condition", "city", "lat", "lon", "radius_km", "like", "exclude", "limit")


@dataclass
class SeekEntry:
    id: str
    title: str
    template: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class SeekConfig:
    defaults: dict[str, Any] = field(default_factory=lambda: {"radius_km": 50, "limit": 5})
    seeks: list[SeekEntry] = field(default_factory=list)


def load_seek_file(path: Path) -> SeekConfig:
    """Load and validate a seek YAML file. Raises ValueError on invalid schema."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"Failed to parse YAML in {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError(f"Invalid seek file {path}: top-level must be a mapping.")

    defaults = raw.get("defaults") or {"radius_km": 50, "limit": 5}
    if not isinstance(defaults, dict):
        raise ValueError("Invalid 'defaults': must be a mapping.")

    raw_seeks = raw.get("seeks")
    if not isinstance(raw_seeks, list):
        raise ValueError("Invalid 'seeks': must be a list of seek entries.")

    entries: list[SeekEntry] = []
    for i, item in enumerate(raw_seeks):
        if not isinstance(item, dict):
            raise ValueError(f"Seek entry #{i + 1} must be a mapping.")
        sid = item.get("id")
        title = item.get("title", sid or f"Seek {i + 1}")
        template = item.get("template")
        params = item.get("params")
        if not sid or not isinstance(sid, str):
            raise ValueError(f"Seek entry #{i + 1} is missing a string 'id'.")
        if template not in VALID_TEMPLATES:
            raise ValueError(
                f"Seek '{sid}' has unknown template '{template}'. "
                f"Valid templates: {', '.join(VALID_TEMPLATES)}."
            )
        if not isinstance(params, dict):
            raise ValueError(f"Seek '{sid}' is missing 'params' mapping.")
        unknown_keys = set(params.keys()) - set(VALID_PARAM_KEYS)
        if unknown_keys:
            raise ValueError(
                f"Seek '{sid}' has unknown param(s): {', '.join(sorted(unknown_keys))}. "
                f"Valid keys: {', '.join(VALID_PARAM_KEYS)}."
            )
        if not params.get("condition"):
            raise ValueError(f"Seek '{sid}' is missing required param 'condition'.")
        has_city = bool(params.get("city"))
        has_coords = params.get("lat") is not None and params.get("lon") is not None
        if not (has_city or has_coords):
            raise ValueError(f"Seek '{sid}' must specify 'city' or both 'lat' and 'lon'.")
        if template in ("q2", "q3") and not params.get("like"):
            raise ValueError(f"Seek '{sid}' (template {template}) requires 'like'.")
        if template == "q3" and not params.get("exclude"):
            raise ValueError(f"Seek '{sid}' (template q3) requires 'exclude'.")

        merged_params = {**defaults, **params}
        entries.append(SeekEntry(id=sid, title=str(title), template=template, params=merged_params))

    return SeekConfig(defaults=defaults, seeks=entries)
