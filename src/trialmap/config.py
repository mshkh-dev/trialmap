"""Configuration loader for TrialMap."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class PathsConfig:
    raw: Path
    processed: Path
    full_store: Path
    demo_store: Path


@dataclass
class Config:
    areas: list[str]
    statuses: list[str]
    completed_since: str
    page_size: int
    sleep_seconds: float
    embedding_model: str
    embedding_dim: int
    embedding_max_tokens: int
    demo_area: str
    demo_max_mb: int
    paths: PathsConfig
    demo_region: dict[str, float] | None = None


def load_config(path: str | Path = "config.yaml") -> Config:
    """Load TrialMap configuration from a YAML file."""
    with open(path, "r", encoding="utf-8") as f:
        data: dict[str, Any] = yaml.safe_load(f)

    paths_data = data.get("paths", {})
    paths = PathsConfig(
        raw=Path(paths_data.get("raw", "data/raw")),
        processed=Path(paths_data.get("processed", "data/processed")),
        full_store=Path(paths_data.get("full_store", "store/trialmap_full.rl")),
        demo_store=Path(paths_data.get("demo_store", "store/trialmap_demo.rl")),
    )

    return Config(
        areas=list(data.get("areas", ["lung cancer", "breast cancer"])),
        statuses=list(
            data.get(
                "statuses",
                [
                    "RECRUITING",
                    "NOT_YET_RECRUITING",
                    "ACTIVE_NOT_RECRUITING",
                    "COMPLETED",
                    "TERMINATED",
                    "WITHDRAWN",
                ],
            )
        ),
        completed_since=str(data.get("completed_since", "2021-01-01")),
        page_size=int(data.get("page_size", 500)),
        sleep_seconds=float(data.get("sleep_seconds", 0.3)),
        embedding_model=str(
            data.get("embedding_model", "sentence-transformers/all-MiniLM-L6-v2")
        ),
        embedding_dim=int(data.get("embedding_dim", 384)),
        embedding_max_tokens=int(data.get("embedding_max_tokens", 256)),
        demo_area=str(data.get("demo_area", "lung cancer")),
        demo_max_mb=int(data.get("demo_max_mb", 45)),
        paths=paths,
        demo_region=data.get("demo_region"),
    )
