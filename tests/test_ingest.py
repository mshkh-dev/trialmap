"""Tests for ingest cache and resume logic (no network)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from trialmap.config import Config, PathsConfig
from trialmap.ingest import ingest_trials


class FakeResponse:
    def __init__(self, payload: dict[str, Any], status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def json(self) -> dict[str, Any]:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, pages: dict[str | None, dict[str, Any]]) -> None:
        self.pages = pages
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, params: dict[str, Any], timeout: int = 30) -> FakeResponse:
        self.calls.append(params)
        token = params.get("pageToken")
        return FakeResponse(self.pages[token])


def test_ingest_cache_and_resume(tmp_path: Path) -> None:
    cfg = Config(
        areas=["lung cancer"],
        statuses=["RECRUITING"],
        completed_since="2021-01-01",
        page_size=2,
        sleep_seconds=0.0,
        embedding_model="sentence-transformers/all-MiniLM-L6-v2",
        embedding_dim=384,
        embedding_max_tokens=256,
        demo_area="lung cancer",
        demo_max_mb=45,
        paths=PathsConfig(
            raw=tmp_path / "raw",
            processed=tmp_path / "processed",
            full_store=tmp_path / "full.rl",
            demo_store=tmp_path / "demo.rl",
        ),
    )

    pages = {
        None: {
            "studies": [{"protocolSection": {"identificationModule": {"nctId": "NCT1"}}}],
            "nextPageToken": "tok2",
        },
        "tok2": {
            "studies": [{"protocolSection": {"identificationModule": {"nctId": "NCT2"}}}],
        },
    }

    sess1 = FakeSession(pages)
    stats1 = ingest_trials(cfg, session=sess1)
    assert stats1["requests"] == 2
    assert stats1["studies_written"] == 2
    assert len(sess1.calls) == 2

    # Rerun should make zero new requests
    sess2 = FakeSession(pages)
    stats2 = ingest_trials(cfg, session=sess2)
    assert stats2["requests"] == 0
    assert stats2["studies_written"] == 0
    assert stats2["skipped_areas"] == 1
    assert len(sess2.calls) == 0

    # Verify cached JSONL contents
    p1 = (tmp_path / "raw" / "lung_cancer__RECRUITING__0001.jsonl").read_text(encoding="utf-8")
    assert json.loads(p1.strip())["protocolSection"]["identificationModule"]["nctId"] == "NCT1"
