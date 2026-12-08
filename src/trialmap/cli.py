"""TrialMap CLI."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from trialmap.config import load_config
from trialmap.embed import run_embed
from trialmap.ingest import count_trials, ingest_trials
from trialmap.load import run_load
from trialmap.normalize import normalize_trials
from trialmap.sites import run_site_resolution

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


@app.command()
def normalize(config: Path = typer.Option(Path("config.yaml"), help="Path to config.yaml")) -> None:
    """Normalize raw JSONL studies and parse eligibility criteria."""
    cfg = load_config(config)
    stats = normalize_trials(cfg)
    console.print(f"Normalized {stats['total']} unique trials.")
    console.print(f"Parse cases: {stats['parse_cases']}")
    console.print(f"Missing field counts: {stats['missing_counts']}")
    console.print(
        f"Embedded: {stats['embedded_count']} | "
        f"Median incl chars: {stats['median_incl_chars']} | "
        f"P95 incl chars: {stats['p95_incl_chars']}"
    )


@app.command()
def sites(config: Path = typer.Option(Path("config.yaml"), help="Path to config.yaml")) -> None:
    """Resolve raw location rows into canonical sites."""
    cfg = load_config(config)
    stats = run_site_resolution(cfg)
    console.print(
        f"Site resolution complete: {stats['raw_locations']} raw rows -> "
        f"{stats['canonical_sites']} canonical sites, "
        f"{stats['trial_site_links']} trial-site links."
    )


@app.command()
def build(
    config: Path = typer.Option(Path("config.yaml"), help="Path to config.yaml"),
    demo: bool = typer.Option(False, "--demo", help="Build demo store only"),
    force: bool = typer.Option(False, "--force", help="Rebuild existing outputs"),
    demo_cap: int = typer.Option(900, help="Max trials in demo store"),
) -> None:
    """Run normalize -> sites -> embed -> load."""
    cfg = load_config(config)
    if force or not (cfg.paths.processed / "trials.jsonl").exists():
        normalize_trials(cfg)
    if force or not (cfg.paths.processed / "sites.jsonl").exists():
        run_site_resolution(cfg)
    run_embed(cfg, force=force)
    run_load(cfg, demo=demo, demo_trial_cap=demo_cap if demo else None, force=force)


if __name__ == "__main__":
    app()
