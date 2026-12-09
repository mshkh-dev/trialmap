"""Usability tests for Phase 09 (no network, no embedding model)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import relate
from typer.testing import CliRunner

from trialmap.cli import app
from trialmap.config import Config, PathsConfig
from trialmap.ingest import ingest_trials

runner = CliRunner()


def _create_fixture_store(store_path: Path) -> None:
    db = relate.connect(str(store_path))
    db.execute("CREATE (:Condition {name: 'Lung Cancer'})")
    db.execute("CREATE (:Condition {name: 'Breast Cancer'})")
    db.execute("CREATE (:Condition {name: 'Non-Small Cell Lung Cancer'})")
    db.execute("CREATE (t1:Trial {nct_id: 'NCT00000001', status: 'RECRUITING'})")
    db.execute("CREATE (t2:Trial {nct_id: 'NCT00000002', status: 'RECRUITING'})")
    db.execute(
        "MATCH (t:Trial {nct_id: 'NCT00000001'}), (c:Condition {name: 'Lung Cancer'}) "
        "CREATE (t)-[:STUDIES]->(c)"
    )
    db.execute(
        "MATCH (t:Trial {nct_id: 'NCT00000002'}), (c:Condition {name: 'Lung Cancer'}) "
        "CREATE (t)-[:STUDIES]->(c)"
    )
    db.execute(
        "MATCH (t:Trial {nct_id: 'NCT00000001'}), (c:Condition {name: 'Breast Cancer'}) "
        "CREATE (t)-[:STUDIES]->(c)"
    )
    db.close()


class _FakeResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload
        self.status_code = 200

    def json(self) -> dict[str, Any]:
        return self._payload

    def raise_for_status(self) -> None:
        return None


class _RecordingSession:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def get(self, url: str, params: dict[str, Any], timeout: int = 30) -> _FakeResponse:
        self.calls.append(dict(params))
        return _FakeResponse({"studies": [], "nextPageToken": None})


def test_unknown_condition_friendly_message(tmp_path: Path) -> None:
    store_path = tmp_path / "fixture.rl"
    _create_fixture_store(store_path)

    result = runner.invoke(
        app,
        [
            "rank",
            "--store",
            str(store_path),
            "--condition",
            "Brest Cancer",
            "--lat",
            "42.36",
            "--lon",
            "-71.06",
        ],
    )
    assert result.exit_code == 0
    assert "No condition matching 'Brest Cancer' in this store." in result.output
    assert "Breast Cancer" in result.output
    assert "trialmap conditions --store" in result.output


def test_conditions_like_limit_json(tmp_path: Path) -> None:
    store_path = tmp_path / "fixture.rl"
    _create_fixture_store(store_path)

    res_json = runner.invoke(
        app,
        ["conditions", "--store", str(store_path), "--like", "lung", "--limit", "5", "--json"],
    )
    assert res_json.exit_code == 0
    data = json.loads(res_json.output)
    assert len(data) == 1
    assert data[0]["name"] == "Lung Cancer"
    assert data[0]["trials"] == 2

    res_limit = runner.invoke(
        app,
        ["conditions", "--store", str(store_path), "--limit", "1", "--json"],
    )
    assert res_limit.exit_code == 0
    assert len(json.loads(res_limit.output)) == 1


def test_ingest_empty_areas_zero_requests(tmp_path: Path) -> None:
    cfg = Config(
        areas=[],
        statuses=["RECRUITING"],
        completed_since="2021-01-01",
        page_size=10,
        sleep_seconds=0.0,
        embedding_model="unused",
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
    sess = _RecordingSession()
    stats = ingest_trials(cfg, session=sess)
    assert stats["requests"] == 0
    assert len(sess.calls) == 0


def test_cli_ingest_area_override_and_config_unchanged(tmp_path: Path, monkeypatch: Any) -> None:
    repo_cfg = Path("config.yaml")
    before_hash = hashlib.sha256(repo_cfg.read_bytes()).hexdigest()

    temp_cfg = tmp_path / "config.yaml"
    temp_cfg.write_text(
        f"""areas:
  - "lung cancer"
statuses:
  - RECRUITING
completed_since: "2021-01-01"
page_size: 10
sleep_seconds: 0.0
embedding_model: "unused"
embedding_dim: 384
embedding_max_tokens: 256
demo_area: "lung cancer"
demo_max_mb: 45
paths:
  raw: {tmp_path / "raw"}
  processed: {tmp_path / "processed"}
  full_store: {tmp_path / "full.rl"}
  demo_store: {tmp_path / "demo.rl"}
""",
        encoding="utf-8",
    )

    sess = _RecordingSession()
    monkeypatch.setattr("trialmap.ingest.requests.Session", lambda: sess)

    # With --area X
    res1 = runner.invoke(app, ["ingest", "--config", str(temp_cfg), "--area", "breast cancer"])
    assert res1.exit_code == 0
    assert [c["query.cond"] for c in sess.calls] == ["breast cancer"]

    # Without --area, uses config areas
    sess2 = _RecordingSession()
    monkeypatch.setattr("trialmap.ingest.requests.Session", lambda: sess2)
    res2 = runner.invoke(app, ["ingest", "--config", str(temp_cfg)])
    assert res2.exit_code == 0
    assert [c["query.cond"] for c in sess2.calls] == ["lung cancer"]

    after_hash = hashlib.sha256(repo_cfg.read_bytes()).hexdigest()
    assert before_hash == after_hash


def test_cli_ingest_two_areas(tmp_path: Path, monkeypatch: Any) -> None:
    temp_cfg = tmp_path / "config.yaml"
    temp_cfg.write_text(
        f"""areas:
  - "lung cancer"
statuses:
  - RECRUITING
completed_since: "2021-01-01"
page_size: 10
sleep_seconds: 0.0
embedding_model: "unused"
embedding_dim: 384
embedding_max_tokens: 256
demo_area: "lung cancer"
demo_max_mb: 45
paths:
  raw: {tmp_path / "raw"}
  processed: {tmp_path / "processed"}
  full_store: {tmp_path / "full.rl"}
  demo_store: {tmp_path / "demo.rl"}
""",
        encoding="utf-8",
    )

    sess = _RecordingSession()
    monkeypatch.setattr("trialmap.ingest.requests.Session", lambda: sess)

    res = runner.invoke(
        app,
        ["ingest", "--config", str(temp_cfg), "--area", "melanoma", "--area", "glioblastoma"],
    )
    assert res.exit_code == 0
    assert [c["query.cond"] for c in sess.calls] == ["melanoma", "glioblastoma"]
