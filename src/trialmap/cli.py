"""TrialMap CLI."""

from __future__ import annotations

import json
from pathlib import Path

import relate
import typer
from rich.console import Console
from rich.table import Table

from trialmap.config import load_config
from trialmap.embed import embed_phrase, run_embed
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


@app.command("embed-text")
def embed_text(
    phrase: str = typer.Argument(..., help="Text phrase to embed"),
    config: Path = typer.Option(Path("config.yaml"), help="Path to config.yaml"),
) -> None:
    """Embed a query phrase and print the vector as JSON."""
    cfg = load_config(config)
    vec = embed_phrase(phrase, cfg)
    typer.echo(json.dumps(vec))


@app.command()
def rank(
    store: Path = typer.Option(Path("store/trialmap_demo.rl"), help="Path to Relate store"),
    condition: str = typer.Option("lung cancer", help="Condition substring"),
    lat: float = typer.Option(..., help="Latitude"),
    lon: float = typer.Option(..., help="Longitude"),
    radius_km: float = typer.Option(50.0, help="Search radius in km"),
    like: str | None = typer.Option(None, help="Inclusion criteria phrase for semantic search"),
    exclude_term: str | None = typer.Option(None, help="Full-text exclusion keyword to filter out"),
    limit: int = typer.Option(10, help="Max sites to return"),
    k: int = typer.Option(200, help="Top-k vector candidates"),
    show_cypher: bool = typer.Option(False, "--show-cypher", help="Print Cypher and parameters"),
    config: Path = typer.Option(Path("config.yaml"), help="Path to config.yaml"),
) -> None:
    """Rank candidate trial sites using verified Cypher templates."""
    cfg = load_config(config)
    params: dict[str, object] = {
        "lat": lat,
        "lon": lon,
        "radius_km": radius_km,
        "condition": condition,
        "limit": limit,
    }
    if like and exclude_term:
        q_path = Path("queries/q3_exclusion_keyword.cypher")
        params["query_vec"] = embed_phrase(like, cfg)
        params["k"] = k
        params["exclude_term"] = exclude_term
    elif like:
        q_path = Path("queries/q2_semantic_competing.cypher")
        params["query_vec"] = embed_phrase(like, cfg)
        params["k"] = k
    else:
        q_path = Path("queries/q1_site_evidence.cypher")

    cypher = q_path.read_text(encoding="utf-8")
    if show_cypher:
        console.print(f"[bold]Template:[/bold] {q_path}")
        console.print(cypher)
        safe_params = {
            key: (f"<vector:{len(val)}d>" if key == "query_vec" else val)
            for key, val in params.items()
        }
        console.print(f"[bold]Params:[/bold] {safe_params}")

    db = relate.connect(str(store), read_only=True)
    rows = list(db.execute(cypher, params))
    db.close()

    table = Table(title=f"TrialMap Site Evidence ({condition}, <= {radius_km} km)")
    table.add_column("Site")
    table.add_column("City / Country")
    table.add_column("Dist (km)", justify="right")
    table.add_column("Completed >=2021", justify="right")
    table.add_column("Term/Withdrawn", justify="right")
    table.add_column("Active Competing", justify="right")
    table.add_column("Sample NCTs")

    for r in rows:
        ncts = ", ".join(r.get("nct_ids") or [])
        table.add_row(
            str(r.get("site_name", "")),
            f"{r.get('city', '')}, {r.get('country', '')}",
            f"{r.get('distance_km', 0):.1f}",
            str(r.get("completed_since_2021", 0)),
            str(r.get("terminated_or_withdrawn", 0)),
            str(r.get("active_competing", 0)),
            ncts,
        )
    console.print(table)
    console.print("[dim]Registry triage only — not medical advice. Verify at ClinicalTrials.gov.[/dim]")


if __name__ == "__main__":
    app()
