import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ariadne.cli import app
from ariadne.graph.persistence import open_graph
from ariadne.ingest.plugin import apply_ingest
from ariadne.ingest.terraform import TerraformPlanParser
from ariadne.schema import EdgeType

runner = CliRunner()
FIXTURES = Path(__file__).parent / "fixtures"
PLAN = FIXTURES / "terraform_plan_s3.json"
S3 = "urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs"


def _result():
    return TerraformPlanParser().parse(PLAN.read_bytes(), source_artifact="tf://t")


def _ingest(db, kind="terraform", path=PLAN):
    result = runner.invoke(app, ["ingest", kind, str(path), "--db", str(db)])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


def _module_uri(db):
    with open_graph(db) as store:
        return next(e.source_id for e in store.edges() if e.type == EdgeType.PROVISIONS)


def test_round_trip_preserves_nodes_and_edges(tmp_path):
    db = tmp_path / "g.sqlite"
    ingested = _result()
    with open_graph(db) as store:
        apply_ingest(store, ingested)
    def content(nodes):
        # valid_from becomes the time of the save.
        return {n.id: n.model_dump(exclude={"valid_from"}) for n in nodes}

    with open_graph(db) as store:
        assert content(store.nodes()) == content(ingested.nodes)
        assert {e.id: e for e in store.edges()} == {e.id: e for e in ingested.edges}


def test_error_inside_block_writes_nothing(tmp_path):
    db = tmp_path / "g.sqlite"
    with pytest.raises(RuntimeError):
        with open_graph(db) as store:
            apply_ingest(store, _result())
            raise RuntimeError("boom")
    with open_graph(db) as store:
        assert store.node_count() == 0


def test_reingest_is_idempotent_and_sources_accumulate(tmp_path):
    db = tmp_path / "g.sqlite"
    first = _ingest(db)
    assert _ingest(db) == first
    both = _ingest(db, "codepipeline", FIXTURES / "codepipeline_def.json")
    assert both["nodes"] > first["nodes"]


def test_blast_radius_reads_ingested_graph(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(db)
    result = runner.invoke(app, ["blast-radius", _module_uri(db), "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert S3 in json.loads(result.stdout)


def test_drift_edge_is_persisted_and_cleared(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(db)

    def drift(actual_hash):
        result = runner.invoke(
            app,
            ["drift", "--declared-uri", S3, "--actual-uri", S3, "--declared-hash", "a",
             "--actual-hash", actual_hash, "--db", str(db)],
        )
        assert result.exit_code == 0, result.output
        with open_graph(db) as store:
            return [e for e in store.edges() if e.type == EdgeType.DRIFTED_FROM]

    assert len(drift("b")) == 1
    assert drift("a") == []


@pytest.mark.parametrize("flags", [[], ["--demo", "--db", "DB"]])
def test_needs_exactly_one_graph_source(tmp_path, flags):
    db = tmp_path / "g.sqlite"
    _ingest(db)
    flags = [str(db) if f == "DB" else f for f in flags]
    result = runner.invoke(app, ["blast-radius", S3, *flags])
    assert result.exit_code == 2


def test_missing_db_is_rejected_and_not_created(tmp_path):
    db = tmp_path / "absent.sqlite"
    result = runner.invoke(app, ["blast-radius", S3, "--db", str(db)])
    assert result.exit_code == 2
    assert not db.exists()


def test_drift_unknown_uri_is_a_usage_error(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(db)
    result = runner.invoke(
        app,
        ["drift", "--declared-uri", "urn:ecaskp:x:nope", "--actual-uri", S3,
         "--declared-hash", "a", "--actual-hash", "b", "--db", str(db)],
    )
    assert result.exit_code == 2
