"""ClinicalTrials.gov v2 API count and resumable ingest."""

from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

import requests
from rich.console import Console
from rich.table import Table

from trialmap.config import Config

CTGOV_BASE_URL = "https://clinicaltrials.gov/api/v2/studies"


def slugify(text: str) -> str:
    """Convert an area name to a filesystem-safe slug."""
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _request_with_retry(
    session: Any,
    url: str,
    params: dict[str, Any],
    max_retries: int = 5,
    base_backoff: float = 1.0,
) -> dict[str, Any]:
    """Perform a GET request with exponential backoff on 429/5xx."""
    for attempt in range(max_retries):
        resp = session.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code in (429, 500, 502, 503, 504):
            wait = base_backoff * (2**attempt)
            time.sleep(wait)
            continue
        resp.raise_for_status()
    resp.raise_for_status()
    return {}


def count_trials(
    cfg: Config,
    session: Any | None = None,
    docs_path: Path = Path("docs/data-counts.md"),
) -> dict[tuple[str, str], int]:
    """Query totalCount for each area x status and write docs/data-counts.md."""
    sess = session or requests.Session()
    counts: dict[tuple[str, str], int] = {}

    for area in cfg.areas:
        for status in cfg.statuses:
            params = {
                "query.cond": area,
                "filter.overallStatus": status,
                "countTotal": "true",
                "pageSize": 1,
                "format": "json",
            }
            data = _request_with_retry(sess, CTGOV_BASE_URL, params)
            counts[(area, status)] = int(data.get("totalCount", 0))
            if cfg.sleep_seconds > 0:
                time.sleep(cfg.sleep_seconds)

    console = Console()
    table = Table(title="ClinicalTrials.gov v2 Counts")
    table.add_column("Area")
    table.add_column("Status")
    table.add_column("Total Count", justify="right")

    grand_total = 0
    for (area, status), cnt in counts.items():
        table.add_row(area, status, f"{cnt:,}")
        grand_total += cnt
    table.add_row("TOTAL (sum)", "", f"{grand_total:,}", style="bold")
    console.print(table)

    docs_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ClinicalTrials.gov Data Counts",
        "",
        f"Measured on: {date.today().isoformat()}",
        "",
        "| Area | Status | Count |",
        "|---|---|---:|",
    ]
    for (area, status), cnt in counts.items():
        lines.append(f"| {area} | {status} | {cnt:,} |")
    lines.append(f"| **Total (sum)** | | **{grand_total:,}** |")
    lines.append("")
    lines.append(
        f"Note: `COMPLETED` trials are filtered client-side by `completionDateStruct.date >= {cfg.completed_since}` during ingest/normalization."
    )
    docs_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return counts


def _is_completed_since(study: dict[str, Any], completed_since: str) -> bool:
    """Return True if a COMPLETED study has completionDateStruct.date >= completed_since."""
    status_mod = study.get("protocolSection", {}).get("statusModule", {})
    comp_date = status_mod.get("completionDateStruct", {}).get("date", "")
    if not comp_date:
        return False
    # Dates may be YYYY-MM or YYYY-MM-DD; prefix comparison works for ISO dates
    return comp_date >= completed_since[: len(comp_date)]


def ingest_trials(
    cfg: Config,
    session: Any | None = None,
) -> dict[str, int]:
    """Download studies sequentially with page-level JSONL caching and resume."""
    sess = session or requests.Session()
    raw_dir = cfg.paths.raw
    raw_dir.mkdir(parents=True, exist_ok=True)

    stats = {"requests": 0, "studies_written": 0, "skipped_areas": 0}

    for area in cfg.areas:
        area_slug = slugify(area)
        for status in cfg.statuses:
            done_flag = raw_dir / f"{area_slug}__{status}__done.flag"
            if done_flag.exists():
                stats["skipped_areas"] += 1
                continue

            page_num = 1
            page_token: str | None = None

            # Resume from cached pages if present
            while True:
                page_file = raw_dir / f"{area_slug}__{status}__{page_num:04d}.jsonl"
                meta_file = raw_dir / f"{area_slug}__{status}__{page_num:04d}.meta.json"
                if page_file.exists() and meta_file.exists():
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                    page_token = meta.get("nextPageToken")
                    if not page_token:
                        done_flag.write_text("done\n", encoding="utf-8")
                        break
                    page_num += 1
                else:
                    break

            if done_flag.exists():
                continue

            while True:
                params: dict[str, Any] = {
                    "query.cond": area,
                    "filter.overallStatus": status,
                    "pageSize": cfg.page_size,
                    "format": "json",
                }
                if page_token:
                    params["pageToken"] = page_token

                data = _request_with_retry(sess, CTGOV_BASE_URL, params)
                stats["requests"] += 1

                studies = data.get("studies", [])
                if status == "COMPLETED":
                    studies = [
                        s for s in studies if _is_completed_since(s, cfg.completed_since)
                    ]

                page_file = raw_dir / f"{area_slug}__{status}__{page_num:04d}.jsonl"
                meta_file = raw_dir / f"{area_slug}__{status}__{page_num:04d}.meta.json"

                with open(page_file, "w", encoding="utf-8") as f:
                    for study in studies:
                        f.write(json.dumps(study) + "\n")
                        stats["studies_written"] += 1

                next_token = data.get("nextPageToken")
                meta_file.write_text(
                    json.dumps({"nextPageToken": next_token}), encoding="utf-8"
                )

                if not next_token:
                    done_flag.write_text("done\n", encoding="utf-8")
                    break

                page_token = next_token
                page_num += 1
                if cfg.sleep_seconds > 0:
                    time.sleep(cfg.sleep_seconds)

    return stats
