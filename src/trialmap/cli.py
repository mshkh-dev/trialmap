"""TrialMap CLI."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from trialmap.config import load_config
from trialmap.ingest import count_trials, ingest_trials

app = typer.Typer(help="TrialMap: Clinical-trial site feasibility graph on Relate.")
console = Console()


@app.command()
def count(config: Path = typer.Option(Path("config.yaml"), help="Path to config.yaml")) -> None:
    """Count matching trials per area and status."""
    cfg = load_config(config)
    count_trials(cfg)


@app.command()
def ingest(config: Path = typer.Option(Path("config.yaml"), help="Path to config.yaml")) -> None:
    """Download and cache trials from ClinicalTrials.gov v2 API."""
    cfg = load_config(config)
    stats = ingest_trials(cfg)
    console.print(
        f"Ingest complete: {stats['requests']} requests, "
        f"{stats['studies_written']} studies written, "
        f"{stats['skipped_areas']} area/status pairs skipped (cached)."
    )


if __name__ == "__main__":
    app()
