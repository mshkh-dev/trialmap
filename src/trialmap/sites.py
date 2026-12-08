"""Canonical site resolution for ClinicalTrials.gov location rows."""

from __future__ import annotations

import hashlib
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from trialmap.config import Config

_GENERIC_PHRASES = [
    "department of",
    "division of",
    "medical center",
    "cancer center",
    "dept",
    "hospital",
    "university",
    "center",
    "centre",
    "clinic",
    "institute",
]

# Do-not-merge guard markers: if one name contains a marker the other lacks,
# treat as distinct institutions even when co-located.
GUARD_MARKERS = ("children", "pediatric", "veterans", "va ", "cancer center", "women")

_PUNCT_RE = re.compile(r"[^\w\s]")
_SPACE_RE = re.compile(r"\s+")


def normalize_name(name: str) -> tuple[str, list[str]]:
    """Normalize facility name and return (normalized_name, tokens_without_generic)."""
    s = name.lower().strip()
    s = _PUNCT_RE.sub(" ", s)
    s = _SPACE_RE.sub(" ", s).strip()
    stripped = s
    for phrase in _GENERIC_PHRASES:
        stripped = re.sub(rf"\b{re.escape(phrase)}\b", " ", stripped)
    stripped = _SPACE_RE.sub(" ", stripped).strip()
    tokens = [t for t in stripped.split() if len(t) > 1]
    return (stripped or s), tokens


def has_guard_conflict(name_a: str, name_b: str) -> bool:
    """Return True if one name contains a guard marker that the other lacks."""
    a_low = f" {name_a.lower()} "
    b_low = f" {name_b.lower()} "
    for marker in GUARD_MARKERS:
        in_a = marker in a_low
        in_b = marker in b_low
        if in_a != in_b:
            return True
    return False


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers between two WGS84 points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _make_site_id(key: str) -> str:
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]


def resolve_sites(
    rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Resolve raw location rows into canonical sites and trial_sites links."""
    # Pass 1: group by normalized_name | city | country
    clusters: dict[str, dict[str, Any]] = {}
    token_freq: Counter[str] = Counter()

    for row in rows:
        fac = (row.get("facility") or "").strip()
        if not fac:
            continue
        city = (row.get("city") or "").strip()
        state = (row.get("state") or "").strip()
        country = (row.get("country") or "").strip()
        norm, tokens = normalize_name(fac)
        for t in tokens:
            token_freq[t] += 1

        key = f"{norm}|{city.lower()}|{country.lower()}"
        if key not in clusters:
            clusters[key] = {
                "key": key,
                "city": city,
                "state": state,
                "country": country,
                "tokens": set(tokens),
                "raw_names": Counter(),
                "lats": [],
                "lons": [],
                "trials": [],
            }
        c = clusters[key]
        c["raw_names"][fac] += 1
        if not c["state"] and state:
            c["state"] = state
        if row.get("lat") is not None and row.get("lon") is not None:
            c["lats"].append(float(row["lat"]))
            c["lons"].append(float(row["lon"]))
        if row.get("trial_id"):
            c["trials"].append((row["trial_id"], row.get("status") or ""))

    common_tokens = {t for t, _ in token_freq.most_common(200)}

    # Precompute median coords and rare tokens per cluster
    cluster_list = list(clusters.values())
    for c in cluster_list:
        c["rare_tokens"] = c["tokens"] - common_tokens
        c["med_lat"] = statistics.median(c["lats"]) if c["lats"] else None
        c["med_lon"] = statistics.median(c["lons"]) if c["lons"] else None
        c["rep_name"] = c["raw_names"].most_common(1)[0][0]
        c["merged_into"] = None

    # Pass 2: group by (city.lower(), country.lower()) and merge on rare token + <= 1 km
    by_city: dict[tuple[str, str], list[int]] = defaultdict(list)
    for idx, c in enumerate(cluster_list):
        by_city[(c["city"].lower(), c["country"].lower())].append(idx)

    parent = list(range(len(cluster_list)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for _, idxs in by_city.items():
        if len(idxs) < 2:
            continue
        # Index by rare token within city to avoid O(N^2) on huge cities
        by_rare: dict[str, list[int]] = defaultdict(list)
        for i in idxs:
            for rt in cluster_list[i]["rare_tokens"]:
                by_rare[rt].append(i)

        checked: set[tuple[int, int]] = set()
        for rt_idxs in by_rare.values():
            if len(rt_idxs) < 2:
                continue
            for a_pos in range(len(rt_idxs)):
                for b_pos in range(a_pos + 1, len(rt_idxs)):
                    i, j = rt_idxs[a_pos], rt_idxs[b_pos]
                    if i > j:
                        i, j = j, i
                    if (i, j) in checked:
                        continue
                    checked.add((i, j))
                    ri, rj = find(i), find(j)
                    if ri == rj:
                        continue
                    ci, cj = cluster_list[ri], cluster_list[rj]
                    if has_guard_conflict(ci["rep_name"], cj["rep_name"]):
                        continue
                    if (
                        ci["med_lat"] is not None
                        and cj["med_lat"] is not None
                        and haversine_km(
                            ci["med_lat"], ci["med_lon"], cj["med_lat"], cj["med_lon"]
                        )
                        > 1.0
                    ):
                        continue
                    parent[rj] = ri

    # Aggregate final canonical sites
    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for idx, c in enumerate(cluster_list):
        grouped[find(idx)].append(c)

    sites: list[dict[str, Any]] = []
    trial_sites: list[dict[str, Any]] = []

    for root_idx, members in grouped.items():
        root = cluster_list[root_idx]
        site_id = _make_site_id(root["key"])
        all_names: Counter[str] = Counter()
        all_lats: list[float] = []
        all_lons: list[float] = []
        seen_trials: set[tuple[str, str]] = set()
        merged_count = 0

        for m in members:
            all_names.update(m["raw_names"])
            all_lats.extend(m["lats"])
            all_lons.extend(m["lons"])
            merged_count += sum(m["raw_names"].values())
            for tid, tstatus in m["trials"]:
                if (tid, site_id) not in seen_trials:
                    seen_trials.add((tid, site_id))
                    trial_sites.append(
                        {"trial_id": tid, "site_id": site_id, "site_status": tstatus}
                    )

        loc = (
            {
                "lat": statistics.median(all_lats),
                "lon": statistics.median(all_lons),
            }
            if all_lats
            else None
        )
        sites.append(
            {
                "site_id": site_id,
                "name": all_names.most_common(1)[0][0],
                "city": root["city"],
                "state": root["state"],
                "country": root["country"],
                "location": loc,
                "raw_names": list(all_names.keys()),
                "merged_count": merged_count,
            }
        )

    return sites, trial_sites


def run_site_resolution(cfg: Config) -> dict[str, int]:
    """Read data/processed/trials.jsonl, resolve sites, write sites.jsonl and trial_sites.jsonl."""
    trials_path = cfg.paths.processed / "trials.jsonl"
    raw_rows: list[dict[str, Any]] = []
    with open(trials_path, "r", encoding="utf-8") as f:
        for line in f:
            t = json.loads(line)
            tid = t["nct_id"]
            for loc in t.get("locations", []):
                raw_rows.append({**loc, "trial_id": tid})

    sites, trial_sites = resolve_sites(raw_rows)

    sites_path = cfg.paths.processed / "sites.jsonl"
    ts_path = cfg.paths.processed / "trial_sites.jsonl"
    with open(sites_path, "w", encoding="utf-8") as f:
        for s in sites:
            f.write(json.dumps(s) + "\n")
    with open(ts_path, "w", encoding="utf-8") as f:
        for ts in trial_sites:
            f.write(json.dumps(ts) + "\n")

    return {
        "raw_locations": len(raw_rows),
        "canonical_sites": len(sites),
        "trial_site_links": len(trial_sites),
    }
