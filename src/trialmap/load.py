"""Load normalized trials, sites, and embeddings into a Relate store."""

from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any

import numpy as np
import relate
from rich.console import Console

from trialmap.config import Config


def _batched(items: list[Any], batch_size: int) -> list[list[Any]]:
    return [items[i : i + batch_size] for i in range(0, len(items), batch_size)]


def _create_indexes(db: Any, embedding_dim: int) -> None:
    """Create constraints and indexes using verified Relate Cypher syntax."""
    stmts = [
        "CREATE CONSTRAINT trial_nct_unique IF NOT EXISTS FOR (t:Trial) REQUIRE t.nct_id IS UNIQUE",
        "CREATE CONSTRAINT site_id_unique IF NOT EXISTS FOR (s:Site) REQUIRE s.site_id IS UNIQUE",
        "CREATE CONSTRAINT cond_name_unique IF NOT EXISTS FOR (c:Condition) REQUIRE c.name IS UNIQUE",
        "CREATE CONSTRAINT sponsor_name_unique IF NOT EXISTS FOR (sp:Sponsor) REQUIRE sp.name IS UNIQUE",
        "CREATE POINT INDEX site_loc IF NOT EXISTS FOR (s:Site) ON (s.location)",
        (
            "CREATE VECTOR INDEX trial_emb IF NOT EXISTS FOR (t:Trial) ON (t.embedding) "
            f"OPTIONS {{indexConfig: {{`vector.dimensions`: {embedding_dim}, `vector.similarity_function`: 'cosine'}}}}"
        ),
        "CREATE FULLTEXT INDEX trial_excl_ft IF NOT EXISTS FOR (t:Trial) ON EACH [t.exclusion_text, t.title]",
    ]
    for stmt in stmts:
        db.execute(stmt)


def run_load(
    cfg: Config,
    demo: bool = False,
    demo_trial_cap: int | None = None,
    batch_size: int = 500,
    force: bool = False,
) -> dict[str, Any]:
    """Build a Relate store (full or demo) in one process."""
    store_path = cfg.paths.demo_store if demo else cfg.paths.full_store
    if store_path.exists():
        if not force:
            return {"store_path": str(store_path), "skipped": True}
        store_path.unlink()

    store_path.parent.mkdir(parents=True, exist_ok=True)
    console = Console()
    t0 = time.perf_counter()

    # Load embeddings lookup
    emb_npy = np.load(cfg.paths.processed / "embeddings.npy")
    emb_ids = json.loads((cfg.paths.processed / "embedding_ids.json").read_text(encoding="utf-8"))
    emb_map: dict[str, list[float]] = {
        tid: emb_npy[i].tolist() for i, tid in enumerate(emb_ids)
    }

    # Load trials
    trials: list[dict[str, Any]] = []
    with open(cfg.paths.processed / "trials.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            trials.append(json.loads(line))

    # Load sites and trial_sites
    with open(cfg.paths.processed / "sites.jsonl", "r", encoding="utf-8") as f:
        all_sites = [json.loads(line) for line in f]

    if demo and cfg.demo_region:
        reg = cfg.demo_region
        min_lat, max_lat = float(reg["min_lat"]), float(reg["max_lat"])
        min_lon, max_lon = float(reg["min_lon"]), float(reg["max_lon"])
        region_sids = {
            s["site_id"]
            for s in all_sites
            if s.get("location")
            and s["location"].get("lat") is not None
            and s["location"].get("lon") is not None
            and min_lat <= float(s["location"]["lat"]) <= max_lat
            and min_lon <= float(s["location"]["lon"]) <= max_lon
        }
    else:
        region_sids = {s["site_id"] for s in all_sites}

    with open(cfg.paths.processed / "trial_sites.jsonl", "r", encoding="utf-8") as f:
        all_ts = [json.loads(line) for line in f if (not demo or not cfg.demo_region or json.loads(line)["site_id"] in region_sids)]

    if demo and cfg.demo_region:
        region_tids = {ts["trial_id"] for ts in all_ts}
        trials = [t for t in trials if t["nct_id"] in region_tids]

    if demo and demo_trial_cap is not None and len(trials) > demo_trial_cap:
        rng = random.Random(42)
        by_status: dict[str, list[dict[str, Any]]] = {}
        for t in trials:
            by_status.setdefault(str(t.get("status", "")), []).append(t)
        total = len(trials)
        sampled: list[dict[str, Any]] = []
        for status, group in sorted(by_status.items()):
            cap = max(1, round(demo_trial_cap * len(group) / total))
            if len(group) > cap:
                sampled.extend(rng.sample(group, cap))
            else:
                sampled.extend(group)
        trials = sampled[:demo_trial_cap] if len(sampled) > demo_trial_cap else sampled

    allowed_tids = {t["nct_id"] for t in trials}

    trial_sites: list[dict[str, Any]] = []
    allowed_sids: set[str] = set()
    for ts in all_ts:
        if ts["trial_id"] in allowed_tids and ts["site_id"] in region_sids:
            trial_sites.append(ts)
            allowed_sids.add(ts["site_id"])

    sites: list[dict[str, Any]] = [s for s in all_sites if s["site_id"] in allowed_sids]

    db = relate.connect(str(store_path))
    _create_indexes(db, cfg.embedding_dim)

    # 1. Sponsors
    sponsors = sorted({t["lead_sponsor"] for t in trials if t.get("lead_sponsor")})
    for batch in _batched([{"name": s} for s in sponsors], batch_size):
        db.execute("UNWIND $rows AS row MERGE (:Sponsor {name: row.name})", {"rows": batch})

    # 2. Conditions & MeSH ancestors
    cond_rows: dict[str, str] = {}
    broader_edges: set[tuple[str, str]] = set()
    for t in trials:
        for c in t.get("conditions", []):
            cond_rows.setdefault(c, "")
        for m in t.get("mesh_terms", []):
            cond_rows[m["term"]] = m["term"]
        for a in t.get("mesh_ancestors", []):
            cond_rows.setdefault(a["term"], a["term"])
        # Link each mesh_term to its ancestors if both present
        for m in t.get("mesh_terms", []):
            for a in t.get("mesh_ancestors", []):
                if m["term"] != a["term"]:
                    broader_edges.add((m["term"], a["term"]))

    for batch in _batched(
        [{"name": k, "mesh_term": v} for k, v in cond_rows.items()], batch_size
    ):
        db.execute(
            "UNWIND $rows AS row MERGE (c:Condition {name: row.name}) SET c.mesh_term = row.mesh_term",
            {"rows": batch},
        )

    for batch in _batched(
        [{"child": c, "parent": p} for c, p in broader_edges], batch_size
    ):
        db.execute(
            "UNWIND $rows AS row MATCH (c:Condition {name: row.child}), (p:Condition {name: row.parent}) "
            "MERGE (c)-[:BROADER]->(p)",
            {"rows": batch},
        )

    # 3. Interventions
    iv_map: dict[tuple[str, str], dict[str, str]] = {}
    for t in trials:
        for iv in t.get("interventions", []):
            iv_map[(iv["name"], iv["type"])] = iv
    for batch in _batched(list(iv_map.values()), batch_size):
        db.execute(
            "UNWIND $rows AS row MERGE (:Intervention {name: row.name, type: row.type})",
            {"rows": batch},
        )

    # 4. Sites (separate with-location and without-location)
    sites_with_loc = [s for s in sites if s.get("location") is not None]
    sites_no_loc = [s for s in sites if s.get("location") is None]
    for batch in _batched(sites_with_loc, batch_size):
        rows = [
            {
                "site_id": s["site_id"],
                "name": s["name"],
                "city": s["city"],
                "state": s["state"],
                "country": s["country"],
                "lat": s["location"]["lat"],
                "lon": s["location"]["lon"],
                "merged_count": s["merged_count"],
            }
            for s in batch
        ]
        db.execute(
            "UNWIND $rows AS row MERGE (s:Site {site_id: row.site_id}) "
            "SET s.name = row.name, s.city = row.city, s.state = row.state, "
            "s.country = row.country, s.location = point({latitude: row.lat, longitude: row.lon}), "
            "s.merged_count = row.merged_count",
            {"rows": rows},
        )
    for batch in _batched(sites_no_loc, batch_size):
        rows = [
            {
                "site_id": s["site_id"],
                "name": s["name"],
                "city": s["city"],
                "state": s["state"],
                "country": s["country"],
                "merged_count": s["merged_count"],
            }
            for s in batch
        ]
        db.execute(
            "UNWIND $rows AS row MERGE (s:Site {site_id: row.site_id}) "
            "SET s.name = row.name, s.city = row.city, s.state = row.state, "
            "s.country = row.country, s.merged_count = row.merged_count",
            {"rows": rows},
        )

    # 5. Trials
    for batch in _batched(trials, batch_size):
        rows = []
        for t in batch:
            row = {
                "nct_id": t["nct_id"],
                "title": t["title"],
                "status": t["status"],
                "phases": t["phases"],
                "study_type": t["study_type"],
                "start_date": t["start_date"],
                "completion_date": t["completion_date"],
                "enrollment": t["enrollment"] if t["enrollment"] is not None else 0,
                "why_stopped": t["why_stopped"],
                "inclusion_text": t["inclusion_text"],
                "exclusion_text": t["exclusion_text"],
                "criteria_parsed": bool(t["criteria_parsed"]),
            }
            if t["nct_id"] in emb_map:
                row["embedding"] = emb_map[t["nct_id"]]
            rows.append(row)

        with_emb = [r for r in rows if "embedding" in r]
        no_emb = [r for r in rows if "embedding" not in r]
        if with_emb:
            db.execute(
                "UNWIND $rows AS row MERGE (t:Trial {nct_id: row.nct_id}) "
                "SET t.title = row.title, t.status = row.status, t.phases = row.phases, "
                "t.study_type = row.study_type, t.start_date = row.start_date, "
                "t.completion_date = row.completion_date, t.enrollment = row.enrollment, "
                "t.why_stopped = row.why_stopped, t.inclusion_text = row.inclusion_text, "
                "t.exclusion_text = row.exclusion_text, t.criteria_parsed = row.criteria_parsed, "
                "t.embedding = row.embedding",
                {"rows": with_emb},
            )
        if no_emb:
            db.execute(
                "UNWIND $rows AS row MERGE (t:Trial {nct_id: row.nct_id}) "
                "SET t.title = row.title, t.status = row.status, t.phases = row.phases, "
                "t.study_type = row.study_type, t.start_date = row.start_date, "
                "t.completion_date = row.completion_date, t.enrollment = row.enrollment, "
                "t.why_stopped = row.why_stopped, t.inclusion_text = row.inclusion_text, "
                "t.exclusion_text = row.exclusion_text, t.criteria_parsed = row.criteria_parsed",
                {"rows": no_emb},
            )

    # 6. Relationships
    study_cond_edges = []
    sponsor_edges = []
    test_edges = []
    for t in trials:
        tid = t["nct_id"]
        for c in t.get("conditions", []):
            study_cond_edges.append({"tid": tid, "cond": c})
        if t.get("lead_sponsor"):
            sponsor_edges.append({"tid": tid, "sp": t["lead_sponsor"]})
        for iv in t.get("interventions", []):
            test_edges.append({"tid": tid, "name": iv["name"], "type": iv["type"]})

    for batch in _batched(study_cond_edges, batch_size):
        db.execute(
            "UNWIND $rows AS row MATCH (t:Trial {nct_id: row.tid}), (c:Condition {name: row.cond}) "
            "MERGE (t)-[:STUDIES]->(c)",
            {"rows": batch},
        )
    for batch in _batched(sponsor_edges, batch_size):
        db.execute(
            "UNWIND $rows AS row MATCH (t:Trial {nct_id: row.tid}), (sp:Sponsor {name: row.sp}) "
            "MERGE (t)-[:SPONSORED_BY]->(sp)",
            {"rows": batch},
        )
    for batch in _batched(test_edges, batch_size):
        db.execute(
            "UNWIND $rows AS row MATCH (t:Trial {nct_id: row.tid}), (i:Intervention {name: row.name, type: row.type}) "
            "MERGE (t)-[:TESTS]->(i)",
            {"rows": batch},
        )
    for batch in _batched(trial_sites, batch_size):
        db.execute(
            "UNWIND $rows AS row MATCH (t:Trial {nct_id: row.trial_id}), (s:Site {site_id: row.site_id}) "
            "MERGE (t)-[:RUNS_AT {site_status: row.site_status}]->(s)",
            {"rows": batch},
        )

    db.close()
    elapsed = time.perf_counter() - t0
    size_mb = store_path.stat().st_size / (1024 * 1024)
    console.print(
        f"Loaded {len(trials)} trials, {len(sites)} sites into {store_path} "
        f"({size_mb:.2f} MB) in {elapsed:.1f}s."
    )
    return {
        "store_path": str(store_path),
        "trials": len(trials),
        "sites": len(sites),
        "trial_sites": len(trial_sites),
        "size_mb": round(size_mb, 2),
        "elapsed_s": round(elapsed, 2),
        "skipped": False,
    }
