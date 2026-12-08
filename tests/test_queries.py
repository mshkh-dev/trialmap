"""Integration tests for q1-q4 Cypher templates against store/trialmap_demo.rl."""

from __future__ import annotations

from pathlib import Path

import pytest
import relate

DEMO_STORE = Path("store/trialmap_demo.rl")


@pytest.fixture(scope="module")
def demo_db() -> relate.Connection:
    assert DEMO_STORE.exists(), "Demo store must exist before running query tests"
    db = relate.connect(str(DEMO_STORE), read_only=True)
    yield db
    db.close()


def test_q1_site_evidence(demo_db: relate.Connection) -> None:
    cypher = Path("queries/q1_site_evidence.cypher").read_text(encoding="utf-8")
    rows = list(
        demo_db.execute(
            cypher,
            {
                "lat": 42.3601,
                "lon": -71.0589,
                "radius_km": 50.0,
                "condition": "lung",
                "limit": 10,
            },
        )
    )
    assert len(rows) > 0
    for r in rows:
        assert r["distance_km"] <= 50.0
        assert len(r["nct_ids"]) >= 1
        for col in (
            "site_id",
            "site_name",
            "completed_since_2021",
            "terminated_or_withdrawn",
            "active_competing",
        ):
            assert col in r


def test_q2_semantic_competing(demo_db: relate.Connection) -> None:
    cypher = Path("queries/q2_semantic_competing.cypher").read_text(encoding="utf-8")
    qvec = [1.0] + [0.0] * 383
    rows = list(
        demo_db.execute(
            cypher,
            {
                "lat": 42.3601,
                "lon": -71.0589,
                "radius_km": 50.0,
                "condition": "lung",
                "query_vec": qvec,
                "k": 200,
                "limit": 10,
            },
        )
    )
    assert len(rows) > 0
    for r in rows:
        assert r["distance_km"] <= 50.0
        assert len(r["nct_ids"]) >= 1
        assert "max_sim" in r


def test_q3_exclusion_keyword(demo_db: relate.Connection) -> None:
    cypher = Path("queries/q3_exclusion_keyword.cypher").read_text(encoding="utf-8")
    qvec = [1.0] + [0.0] * 383
    rows = list(
        demo_db.execute(
            cypher,
            {
                "lat": 42.3601,
                "lon": -71.0589,
                "radius_km": 50.0,
                "condition": "lung",
                "query_vec": qvec,
                "k": 200,
                "exclude_term": "pregnancy",
                "limit": 10,
            },
        )
    )
    assert len(rows) > 0
    for r in rows:
        assert r["distance_km"] <= 50.0
        assert len(r["nct_ids"]) >= 1


def test_q4_site_profile(demo_db: relate.Connection) -> None:
    q1 = Path("queries/q1_site_evidence.cypher").read_text(encoding="utf-8")
    sites = list(
        demo_db.execute(
            q1,
            {
                "lat": 42.3601,
                "lon": -71.0589,
                "radius_km": 50.0,
                "condition": "lung",
                "limit": 1,
            },
        )
    )
    site_id = sites[0]["site_id"]
    q4 = Path("queries/q4_site_profile.cypher").read_text(encoding="utf-8")
    rows = list(demo_db.execute(q4, {"site_id": site_id, "limit": 10}))
    assert len(rows) > 0
    for r in rows:
        assert len(r["nct_ids"]) >= 1
        assert "status" in r and "trial_count" in r


def test_q1_ocean_negative(demo_db: relate.Connection) -> None:
    cypher = Path("queries/q1_site_evidence.cypher").read_text(encoding="utf-8")
    rows = list(
        demo_db.execute(
            cypher,
            {
                "lat": 0.0,
                "lon": 0.0,
                "radius_km": 0.1,
                "condition": "lung",
                "limit": 10,
            },
        )
    )
    assert rows == []
