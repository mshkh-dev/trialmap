"""Tests for the Phase 10 demo_region slice and status coverage."""

from __future__ import annotations

import relate

from trialmap.config import load_config


def test_scenario_centres_inside_demo_region() -> None:
    cfg = load_config("config.yaml")
    assert cfg.demo_region is not None
    min_lat = float(cfg.demo_region["min_lat"])
    max_lat = float(cfg.demo_region["max_lat"])
    min_lon = float(cfg.demo_region["min_lon"])
    max_lon = float(cfg.demo_region["max_lon"])

    centres = [
        ("Boston", 42.3601, -71.0589),
        ("New York", 40.7128, -74.0060),
    ]
    for name, lat, lon in centres:
        assert min_lat <= lat <= max_lat, f"{name} lat {lat} outside [{min_lat}, {max_lat}]"
        assert min_lon <= lon <= max_lon, f"{name} lon {lon} outside [{min_lon}, {max_lon}]"


def test_demo_store_has_all_six_statuses() -> None:
    db = relate.connect("store/trialmap_demo.rl", read_only=True)
    rows = list(db.execute("MATCH (t:Trial) RETURN DISTINCT t.status AS status"))
    db.close()
    statuses = {r["status"] for r in rows}
    expected = {
        "RECRUITING",
        "NOT_YET_RECRUITING",
        "ACTIVE_NOT_RECRUITING",
        "COMPLETED",
        "TERMINATED",
        "WITHDRAWN",
    }
    assert expected.issubset(statuses)
