"""TrialMap CLI."""

from __future__ import annotations

import difflib
import json
import os
import re
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")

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
def ingest(
    config: Path = typer.Option(Path("config.yaml"), help="Path to config.yaml"),
    area: list[str] | None = typer.Option(
        None, "--area", help="Override areas from config for this run (repeatable)"
    ),
) -> None:
    """Download and cache trials from ClinicalTrials.gov v2 API."""
    cfg = load_config(config)
    if area is not None:
        cfg.areas = list(area)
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


def _check_condition_exists(db: object, condition: str, store: Path) -> bool:
    """Return True if at least one Condition node matches; otherwise print friendly help."""
    cnt_rows = list(
        db.execute(
            "MATCH (c:Condition) WHERE toLower(c.name) CONTAINS toLower($condition) "
            "RETURN count(c) AS cnt",
            {"condition": condition},
        )
    )
    if cnt_rows and cnt_rows[0].get("cnt", 0) > 0:
        return True

    all_names = [
        str(r["name"])
        for r in db.execute("MATCH (c:Condition) RETURN c.name AS name")
        if r.get("name")
    ]
    matches = difflib.get_close_matches(condition, all_names, n=10, cutoff=0.3)
    console.print(f"No condition matching '{condition}' in this store.")
    if matches:
        console.print("Closest conditions: " + ", ".join(matches))
    hint_word = condition.strip().split()[0] if condition.strip() else condition
    console.print(f"Run: trialmap conditions --store {store} --like {hint_word}")
    return False


@app.command()
def conditions(
    store: Path = typer.Option(Path("store/trialmap_demo.rl"), help="Path to Relate store"),
    like: str | None = typer.Option(None, help="Case-insensitive substring filter"),
    limit: int = typer.Option(25, help="Max conditions to return"),
    json_output: bool = typer.Option(False, "--json", help="Print JSON array of {name, trials}"),
) -> None:
    """List condition names in the store with trial counts."""
    cypher = Path("queries/q5_list_conditions.cypher").read_text(encoding="utf-8")
    db = relate.connect(str(store), read_only=True)
    rows = list(db.execute(cypher, {"like": like or "", "limit": limit}))
    db.close()

    if json_output:
        typer.echo(json.dumps([{"name": r.get("name"), "trials": r.get("trials")} for r in rows]))
        return

    table = Table(title="Conditions in Store")
    table.add_column("Condition")
    table.add_column("Trials", justify="right")
    for r in rows:
        table.add_row(str(r.get("name", "")), str(r.get("trials", 0)))
    console.print(table)


def _resolve_city(db: object, city: str) -> tuple[float, float]:
    """Resolve a city name to (lat, lon) from Site nodes in the store."""
    rows = list(
        db.execute(
            "MATCH (s:Site) "
            "WHERE toLower(s.city) = toLower($city) AND s.location IS NOT NULL "
            "RETURN s.city AS city, s.country AS country, "
            "avg(s.location.latitude) AS lat, avg(s.location.longitude) AS lon, count(s) AS n",
            {"city": city},
        )
    )
    if not rows:
        console.print(f"[red]Error:[/red] No site found for city '{city}' in store.")
        raise typer.Exit(code=2)
    if len(rows) > 1:
        console.print(f"[red]Error:[/red] Multiple distinct places match '{city}':")
        for r in rows:
            console.print(f"  - {r['city']}, {r['country']} ({r['n']} sites, {r['lat']:.4f}, {r['lon']:.4f})")
        raise typer.Exit(code=2)
    return float(rows[0]["lat"]), float(rows[0]["lon"])


@app.command()
def rank(
    store: Path = typer.Option(Path("store/trialmap_demo.rl"), "--store", help="Path to Relate store"),
    condition: str = typer.Option(..., "--condition", help="Condition substring"),
    lat: float | None = typer.Option(None, "--lat", help="Latitude"),
    lon: float | None = typer.Option(None, "--lon", help="Longitude"),
    city: str | None = typer.Option(None, "--city", help="City name to resolve from store"),
    radius_km: float = typer.Option(50.0, "--radius", "--radius-km", help="Search radius in km"),
    like: str | None = typer.Option(None, "--like", help="Inclusion criteria phrase for semantic search"),
    exclude_term: str | None = typer.Option(None, "--exclude", "--exclude-term", help="Full-text exclusion keyword to filter out"),
    limit: int = typer.Option(10, "--limit", help="Max sites to return"),
    sort: str = typer.Option("experience", "--sort", help="Sort order: experience|load|distance"),
    k: int = typer.Option(200, "--k", help="Top-k vector candidates"),
    show_cypher: bool = typer.Option(False, "--show-cypher", help="Print Cypher and parameters"),
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Path to config.yaml"),
) -> None:
    """Rank candidate trial sites using verified Cypher templates."""
    if city is None and (lat is None or lon is None):
        console.print("[red]Error:[/red] Provide either --city or both --lat and --lon.")
        raise typer.Exit(code=2)

    if sort not in ("experience", "load", "distance"):
        console.print(f"[red]Error:[/red] Invalid --sort '{sort}'. Choose experience, load, or distance.")
        raise typer.Exit(code=2)

    db = relate.connect(str(store), read_only=True)
    if city is not None and (lat is None or lon is None):
        lat, lon = _resolve_city(db, city)

    cfg = load_config(config)
    params: dict[str, object] = {
        "lat": lat,
        "lon": lon,
        "radius_km": radius_km,
        "condition": condition,
        "limit": 200,
    }
    if like and exclude_term:
        q_path = Path("queries/q3_exclusion_keyword.cypher")
        params["query_vec"] = embed_phrase(like, cfg)
        params["k"] = k
        params["exclude_term"] = exclude_term
        title = f"Competing active trials by site (similar to: {like}), excluding '{exclude_term}'"
    elif like:
        q_path = Path("queries/q2_semantic_competing.cypher")
        params["query_vec"] = embed_phrase(like, cfg)
        params["k"] = k
        title = f"Competing active trials by site (similar to: {like})"
    else:
        q_path = Path("queries/q1_site_evidence.cypher")
        title = f"Site evidence ({condition}, <= {radius_km} km)"

    cypher = q_path.read_text(encoding="utf-8")
    if show_cypher:
        console.print(f"[bold]Template:[/bold] {q_path}")
        console.print(cypher)
        safe_params = {
            key: (f"<vector:{len(val)}d>" if key == "query_vec" else val)
            for key, val in params.items()
        }
        console.print(f"[bold]Params:[/bold] {safe_params}")

    if not _check_condition_exists(db, condition, store):
        db.close()
        return
    rows = list(db.execute(cypher, params))
    db.close()

    if sort == "load":
        rows.sort(key=lambda r: (-int(r.get("active_competing", 0)), -int(r.get("completed_since_2021", 0)), float(r.get("distance_km", 0))))
    elif sort == "distance":
        rows.sort(key=lambda r: (float(r.get("distance_km", 0)), -int(r.get("completed_since_2021", 0)), int(r.get("active_competing", 0))))
    else:
        rows.sort(key=lambda r: (-int(r.get("completed_since_2021", 0)), int(r.get("active_competing", 0)), float(r.get("distance_km", 0))))
    rows = rows[:limit]

    placeholder_re = re.compile(r"research site|investigational site|clinical trial site|study site|^site \d+", re.I)
    has_placeholder = False

    table = Table(title=title)
    table.add_column("Site")
    table.add_column("City / Country")
    table.add_column("Dist (km)", justify="right")
    table.add_column("Completed >=2021", justify="right")
    table.add_column("Term/Withdrawn", justify="right")
    table.add_column("Active Competing", justify="right")
    table.add_column("Sample NCTs")

    for r in rows:
        ncts = ", ".join(r.get("nct_ids") or [])
        sname = str(r.get("site_name", ""))
        if placeholder_re.search(sname):
            sname = f"{sname} ⚠"
            has_placeholder = True
        table.add_row(
            sname,
            f"{r.get('city', '')}, {r.get('country', '')}",
            f"{r.get('distance_km', 0):.1f}",
            str(r.get("completed_since_2021", 0)),
            str(r.get("terminated_or_withdrawn", 0)),
            str(r.get("active_competing", 0)),
            ncts,
        )
    console.print(table)
    if has_placeholder:
        console.print("[dim]⚠ placeholder name; may combine several real sites[/dim]")
    console.print(f"[dim]Sort: {sort} | Registry triage only — not medical advice. Verify at ClinicalTrials.gov.[/dim]")


@app.command()
def site(
    site_id: str = typer.Argument(..., help="Canonical site_id to inspect"),
    store: Path = typer.Option(Path("store/trialmap_demo.rl"), help="Path to Relate store"),
    limit: int = typer.Option(20, help="Max status groups to return"),
) -> None:
    """Explain view for a single canonical site (trials by status, merged raw names)."""
    db = relate.connect(str(store), read_only=True)
    meta_rows = list(
        db.execute(
            "MATCH (s:Site {site_id: $site_id}) "
            "RETURN s.name AS name, s.city AS city, s.country AS country, "
            "s.merged_count AS merged_count, s.raw_names AS raw_names",
            {"site_id": site_id},
        )
    )
    if not meta_rows:
        db.close()
        console.print(f"[red]Site not found:[/red] {site_id}")
        raise typer.Exit(code=1)

    meta = meta_rows[0]
    cypher = Path("queries/q4_site_profile.cypher").read_text(encoding="utf-8")
    rows = list(db.execute(cypher, {"site_id": site_id, "limit": limit}))
    db.close()

    console.print(
        f"[bold]{meta.get('name')}[/bold] ({meta.get('city')}, {meta.get('country')}) "
        f"[dim]site_id={site_id}[/dim]"
    )
    console.print(f"Merged raw records: {meta.get('merged_count', 1)}")
    raw_names = meta.get("raw_names") or []
    if raw_names:
        console.print("Raw names: " + "; ".join(str(x) for x in raw_names[:10]))

    table = Table(title="Trials by Status")
    table.add_column("Status")
    table.add_column("Count", justify="right")
    table.add_column("Sample NCTs")
    for r in rows:
        ncts = ", ".join(r.get("nct_ids") or [])
        table.add_row(str(r.get("status", "")), str(r.get("trial_count", 0)), ncts)
    console.print(table)
    console.print("[dim]Registry triage only — not medical advice. Verify at ClinicalTrials.gov.[/dim]")


@app.command()
def demo(
    store: Path = typer.Option(Path("store/trialmap_demo.rl"), "--store", help="Path to Relate demo store"),
    config: Path = typer.Option(Path("config.yaml"), "--config", help="Path to config.yaml"),
    condition: str | None = typer.Option(None, "--condition", help="Condition substring (runs flags-only demo)"),
    city: str | None = typer.Option(None, "--city", help="City name to resolve from store"),
    lat: float | None = typer.Option(None, "--lat", help="Latitude"),
    lon: float | None = typer.Option(None, "--lon", help="Longitude"),
    radius_km: float = typer.Option(50.0, "--radius", "--radius-km", help="Search radius in km"),
    like: str | None = typer.Option(None, "--like", help="Inclusion criteria phrase for semantic search"),
    exclude_term: str | None = typer.Option(None, "--exclude", "--exclude-term", help="Exclusion keyword"),
    limit: int = typer.Option(5, "--limit", help="Max sites to return"),
    seek_file: Path = typer.Option(Path("default_seek.yaml"), "--seek-file", help="Path to seek YAML file"),
    only: str | None = typer.Option(None, "--only", help="Run only the seek with this id"),
    list_seeks: bool = typer.Option(False, "--list", help="List saved seeks and exit"),
) -> None:
    """Run saved demo seeks or a flags-only query against the read-only demo store."""
    from trialmap.seek import load_seek_file

    has_query_flags = any(
        x is not None for x in (condition, city, lat, lon, like, exclude_term)
    )
    if has_query_flags:
        if not condition or (city is None and (lat is None or lon is None)):
            console.print("[red]Error:[/red] Flags-only demo requires --condition and (--city or --lat/--lon).")
            raise typer.Exit(code=2)
        console.rule(f"[bold cyan]1. Site Evidence: {condition} (q1)[/bold cyan]")
        rank(
            store=store, condition=condition, lat=lat, lon=lon, city=city,
            radius_km=radius_km, like=None, exclude_term=None, limit=limit,
            sort="experience", k=200, show_cypher=True, config=config,
        )
        if like:
            console.rule(f"[bold cyan]2. Semantic Competing Trials: {like} (q2)[/bold cyan]")
            rank(
                store=store, condition=condition, lat=lat, lon=lon, city=city,
                radius_km=radius_km, like=like, exclude_term=None, limit=limit,
                sort="experience", k=200, show_cypher=False, config=config,
            )
        if exclude_term:
            console.rule(f"[bold cyan]3. Exclusion Keyword Filter: exclude '{exclude_term}' (q3)[/bold cyan]")
            rank(
                store=store, condition=condition, lat=lat, lon=lon, city=city,
                radius_km=radius_km, like=like, exclude_term=exclude_term, limit=limit,
                sort="experience", k=200, show_cypher=False, config=config,
            )
        return

    if not seek_file.exists():
        console.print(
            f"No seek file at {seek_file}. Run with flags instead, e.g.:\n"
            "  trialmap demo --condition \"non-small cell lung\" --city Boston --radius 50"
        )
        return

    try:
        seek_cfg = load_seek_file(seek_file)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=2)

    if list_seeks:
        for s in seek_cfg.seeks:
            console.print(f"- [bold]{s.id}[/bold] ({s.template}): {s.title}")
        return

    seeks = seek_cfg.seeks
    if only:
        seeks = [s for s in seeks if s.id == only]
        if not seeks:
            valid = ", ".join(s.id for s in seek_cfg.seeks)
            console.print(f"[red]Error:[/red] Seek id '{only}' not found. Valid ids: {valid}")
            raise typer.Exit(code=2)

    for idx, s in enumerate(seeks):
        p = s.params
        console.rule(f"[bold cyan]{s.title}[/bold cyan]")
        rank(
            store=store,
            condition=str(p["condition"]),
            lat=float(p["lat"]) if p.get("lat") is not None else None,
            lon=float(p["lon"]) if p.get("lon") is not None else None,
            city=str(p["city"]) if p.get("city") is not None else None,
            radius_km=float(p.get("radius_km", 50.0)),
            like=str(p["like"]) if p.get("like") is not None else None,
            exclude_term=str(p["exclude"]) if p.get("exclude") is not None else None,
            limit=int(p.get("limit", 5)),
            sort="experience",
            k=200,
            show_cypher=(idx == 0),
            config=config,
        )


if __name__ == "__main__":
    app()
