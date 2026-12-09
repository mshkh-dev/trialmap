from __future__ import annotations

from pathlib import Path
import relate
from typer.testing import CliRunner

from trialmap.cli import app

runner = CliRunner()


def _create_fixture_store(path: Path) -> None:
    db = relate.connect(str(path))
    db.execute("CREATE CONSTRAINT FOR (t:Trial) REQUIRE t.nct_id IS UNIQUE")
    db.execute("CREATE CONSTRAINT FOR (s:Site) REQUIRE s.site_id IS UNIQUE")
    db.execute("CREATE CONSTRAINT FOR (c:Condition) REQUIRE c.name IS UNIQUE")
    db.execute("CREATE POINT INDEX site_location_idx FOR (s:Site) ON (s.location)")
    db.execute(
        "CREATE (c:Condition {name: 'Melanoma'}) "
        "CREATE (t:Trial {nct_id: 'NCT99990001', title: 'Melanoma Study', status: 'COMPLETED', completion_date: '2023-05-01'}) "
        "CREATE (s:Site {site_id: 'site_mel_1', name: 'Test Oncology Center', city: 'Seattle', country: 'United States', "
        "location: point({latitude: 47.6062, longitude: -122.3321})}) "
        "CREATE (t)-[:STUDIES]->(c) "
        "CREATE (t)-[:RUNS_AT {site_status: 'COMPLETED'}]->(s)"
    )
    db.close()


def test_rank_missing_flags_exit_2(tmp_path: Path) -> None:
    store = tmp_path / "empty.rl"
    _create_fixture_store(store)
    res_no_cond = runner.invoke(app, ["rank", "--store", str(store), "--lat", "47.6", "--lon", "-122.3"])
    assert res_no_cond.exit_code == 2

    res_no_loc = runner.invoke(app, ["rank", "--store", str(store), "--condition", "Melanoma"])
    assert res_no_loc.exit_code == 2


def test_rank_city_and_non_lung_fixture(tmp_path: Path) -> None:
    store = tmp_path / "melanoma.rl"
    _create_fixture_store(store)
    res = runner.invoke(
        app,
        ["rank", "--store", str(store), "--condition", "Melanoma", "--city", "seattle", "--radius", "25"],
    )
    assert res.exit_code == 0, res.output
    assert "Seattle" in res.output
    assert "NCT9999" in res.output


def test_rank_old_flag_aliases(tmp_path: Path) -> None:
    store = tmp_path / "melanoma.rl"
    _create_fixture_store(store)
    res = runner.invoke(
        app,
        ["rank", "--store", str(store), "--condition", "Melanoma", "--lat", "47.6062", "--lon", "-122.3321", "--radius-km", "25"],
    )
    assert res.exit_code == 0, res.output
    assert "Seattle" in res.output


def test_demo_list_and_only() -> None:
    res_list = runner.invoke(app, ["demo", "--list"])
    assert res_list.exit_code == 0, res_list.output
    assert "boston-nsclc" in res_list.output
    assert "boston-egfr" in res_list.output
    assert "nyc-pdl1" in res_list.output

    res_only = runner.invoke(app, ["demo", "--only", "boston-nsclc"])
    assert res_only.exit_code == 0, res_only.output
    assert "Boston" in res_only.output
    assert "nyc-pdl1" not in res_only.output


def test_demo_flags_only(tmp_path: Path) -> None:
    store = tmp_path / "melanoma.rl"
    _create_fixture_store(store)
    res = runner.invoke(
        app,
        ["demo", "--store", str(store), "--condition", "Melanoma", "--city", "Seattle", "--radius", "25"],
    )
    assert res.exit_code == 0, res.output
    assert "Seattle" in res.output


def test_demo_custom_and_bad_seek_file(tmp_path: Path) -> None:
    store = tmp_path / "melanoma.rl"
    _create_fixture_store(store)
    good_seek = tmp_path / "seek.yaml"
    good_seek.write_text(
        "defaults: {radius_km: 25, limit: 5}\n"
        "seeks:\n"
        "  - id: mel-sea\n"
        "    title: Melanoma Seattle\n"
        "    template: q1\n"
        "    params: {condition: Melanoma, city: Seattle}\n",
        encoding="utf-8",
    )
    res = runner.invoke(app, ["demo", "--store", str(store), "--seek-file", str(good_seek)])
    assert res.exit_code == 0, res.output
    assert "Seattle" in res.output

    bad_seek = tmp_path / "bad.yaml"
    bad_seek.write_text(
        "seeks:\n"
        "  - id: bad1\n"
        "    template: q99\n"
        "    params: {condition: Melanoma, city: Seattle}\n",
        encoding="utf-8",
    )
    res_bad = runner.invoke(app, ["demo", "--store", str(store), "--seek-file", str(bad_seek)])
    assert res_bad.exit_code == 2
    assert "unknown template" in res_bad.output.lower()

