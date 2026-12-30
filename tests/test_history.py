import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ariadne.cli import app
from ariadne.graph.persistence import NoHistoryError, open_graph, read_graph
from ariadne.schema import EdgeType

runner = CliRunner()
FIXTURES = Path(__file__).parent / "fixtures"
DEPS = FIXTURES / "terraform_plan_deps.json"
S3_PLAN = FIXTURES / "terraform_plan_s3.json"
PIPELINE = FIXTURES / "codepipeline_def.json"
PREFIX = "urn:ecaskp:aws:unknown:"
EIP = PREFIX + "aws_eip:aws_eip.nat"
WEB = PREFIX + "aws_security_group:aws_security_group.web"


def _now():
    return datetime.now(timezone.utc)


def _run(*args, code=0):
    result = runner.invoke(app, [str(a) for a in args])
    assert result.exit_code == code, result.output
    return json.loads(result.stdout) if code == 0 else result.output


def _ingest(tmp_path, plan, kind="terraform", name="plan.json"):
    path = tmp_path / name
    path.write_text(json.dumps(plan))
    return _run("ingest", kind, path, "--db", tmp_path / "g.sqlite")


def _plan():
    return json.loads(DEPS.read_text())


def _entry(plan, address):
    return next(c for c in plan["resource_changes"] if c["address"] == address)


def _delete(plan, address):
    change = _entry(plan, address)["change"]
    change.update(actions=["delete"], before=change["after"], after=None)
    return plan


def _uris(store):
    return {n.canonical_uri for n in store.nodes()}


def _edge_ids(store):
    return {e.id for e in store.edges()}


def _history(db):
    with sqlite3.connect(db) as conn:
        return conn.execute("SELECT kind, id, valid_from, valid_to FROM graph_history").fetchall()


def test_deleted_resource_is_closed_and_the_earlier_graph_can_be_rebuilt(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    original = read_graph(db)
    then = _now()
    report = _ingest(tmp_path, _delete(_plan(), "aws_eip.nat"))
    assert report["removed"] == [EIP]

    current = read_graph(db)
    assert _uris(current) == _uris(original) - {EIP}
    assert all(EIP not in (e.source_id, e.target_id) for e in current.edges())

    past = read_graph(db, at=then)
    assert _uris(past) == _uris(original)
    assert _edge_ids(past) == _edge_ids(original)
    assert past.get_node_by_uri(EIP).valid_to is not None


def test_reingest_without_changes_adds_no_history(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    before = _history(db)
    start = read_graph(db).get_node_by_uri(EIP).valid_from
    _ingest(tmp_path, _plan())
    assert _history(db) == before
    assert read_graph(db).get_node_by_uri(EIP).valid_from == start


def test_changed_properties_keep_the_old_version(tmp_path):
    db = tmp_path / "g.sqlite"
    plan = json.loads(S3_PLAN.read_text())
    _ingest(tmp_path, plan)
    then = _now()
    _entry(plan, "aws_s3_bucket.logs")["change"]["after"]["bucket"] = "renamed"
    _ingest(tmp_path, plan)
    uri = "urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs"
    assert read_graph(db).get_node_by_uri(uri).properties["bucket"] == "renamed"
    assert read_graph(db, at=then).get_node_by_uri(uri).properties["bucket"] == "acme-logs"


def test_removed_reference_closes_its_edge_only(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    original = read_graph(db)
    then = _now()
    plan = _plan()
    eip = next(r for r in plan["configuration"]["root_module"]["resources"] if r["address"] == "aws_eip.nat")
    eip["expressions"] = {}
    eip.pop("depends_on", None)
    assert "removed" not in _ingest(tmp_path, plan)

    def from_eip(store):
        return {e.id for e in store.edges() if e.type == EdgeType.DEPENDS_ON and e.source_id == EIP}

    current = read_graph(db)
    assert from_eip(original)
    assert from_eip(current) == set()
    assert _edge_ids(current) == _edge_ids(original) - from_eip(original)
    assert _uris(current) == _uris(original)
    assert from_eip(read_graph(db, at=then)) == from_eip(original)


def test_resources_absent_from_a_partial_plan_stay(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    original = read_graph(db)
    plan = _plan()
    plan["resource_changes"] = [_entry(plan, "aws_eip.nat")]
    _ingest(tmp_path, plan)
    current = read_graph(db)
    assert _uris(current) == _uris(original)
    assert _edge_ids(current) == _edge_ids(original)


def test_deposed_delete_keeps_the_live_resource(tmp_path):
    _ingest(tmp_path, _plan())
    plan = _delete(_plan(), "aws_eip.nat")
    _entry(plan, "aws_eip.nat")["deposed"] = "abcd1234"
    assert "removed" not in _ingest(tmp_path, plan)
    assert EIP in _uris(read_graph(tmp_path / "g.sqlite"))


def test_moved_resource_closes_the_old_address(tmp_path):
    _ingest(tmp_path, _plan())
    plan = _plan()
    _entry(plan, "aws_eip.nat").update(address="aws_eip.moved", name="moved", previous_address="aws_eip.nat")
    assert _ingest(tmp_path, plan)["removed"] == [EIP]
    assert PREFIX + "aws_eip:aws_eip.moved" in _uris(read_graph(tmp_path / "g.sqlite"))


def test_recreated_resource_leaves_a_gap(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    _ingest(tmp_path, _delete(_plan(), "aws_eip.nat"))
    gone = _now()
    _ingest(tmp_path, _plan())
    assert EIP in _uris(read_graph(db))
    assert EIP not in _uris(read_graph(db, at=gone))
    assert len([r for r in _history(db) if r[:2] == ("node", EIP)]) == 2


def test_removed_pipeline_stage_and_replaced_role_edge_are_closed(tmp_path):
    db = tmp_path / "g.sqlite"
    definition = json.loads(PIPELINE.read_text())
    stages = definition["pipeline"]["stages"]
    stages.append({**stages[0], "name": "Extra"})
    _ingest(tmp_path, definition, "codepipeline")
    stages.pop()
    account = definition["pipeline"]["roleArn"].split(":")[4]
    definition["pipeline"]["roleArn"] = f"arn:aws:iam::{account}:role/other"
    removed = _ingest(tmp_path, definition, "codepipeline")["removed"]
    assert len(removed) == 1 and removed[0].endswith(":Extra")
    roles = [e.target_id for e in read_graph(db).edges() if e.type == EdgeType.ASSUMES_ROLE]
    assert len(roles) == 1 and roles[0].endswith("other")


def test_database_from_before_history_is_seeded_on_the_next_write(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    original = read_graph(db)
    with sqlite3.connect(db) as conn:
        conn.execute("DROP TABLE graph_history")
    with pytest.raises(NoHistoryError):
        read_graph(db, at=_now())
    then = _now()
    _ingest(tmp_path, _delete(_plan(), "aws_eip.nat"))
    past = read_graph(db, at=then)
    assert _uris(past) == _uris(original)
    assert _edge_ids(past) == _edge_ids(original)


def test_failed_block_records_no_history(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    before = _history(db)
    with pytest.raises(RuntimeError):
        with open_graph(db) as store:
            store.remove_node(EIP)
            raise RuntimeError("boom")
    assert _history(db) == before


def test_clock_set_back_does_not_produce_inverted_intervals(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    future = (_now() + timedelta(days=1)).isoformat(timespec="microseconds")
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE graph_history SET valid_from = ?", (future,))
    _ingest(tmp_path, _delete(_plan(), "aws_eip.nat"))
    assert all(end is None or start <= end for _, _, start, end in _history(db))


def test_cli_queries_the_past_and_does_not_write(tmp_path):
    db = tmp_path / "g.sqlite"
    _ingest(tmp_path, _plan())
    then = _now().isoformat()
    _ingest(tmp_path, _delete(_plan(), "aws_eip.nat"))
    digest = hashlib.sha256(db.read_bytes()).hexdigest()

    query = ("blast-radius", WEB, "--dependents", "--db", db)
    assert EIP not in _run(*query)
    assert EIP in _run(*query, "--at", then)
    assert EIP not in {n["uri"] for n in _run("graph", "--db", db)["nodes"]}
    past = _run("graph", "--db", db, "--at", then)
    assert EIP in {n["uri"] for n in past["nodes"]}
    assert EIP in {e["source"] for e in past["edges"]}
    assert hashlib.sha256(db.read_bytes()).hexdigest() == digest


@pytest.mark.parametrize("at", ["yesterday", "2001-01-01"])
def test_cli_rejects_times_it_cannot_answer(tmp_path, at):
    _ingest(tmp_path, _plan())
    _run("graph", "--db", tmp_path / "g.sqlite", "--at", at, code=2)


def test_cli_at_needs_a_saved_graph():
    _run("blast-radius", WEB, "--demo", "--at", "2026-12-01", code=2)


@pytest.mark.parametrize("content", [b"", b"not a database, just some text"])
def test_cli_reports_a_file_that_is_not_a_graph(tmp_path, content):
    db = tmp_path / "other.sqlite"
    db.write_bytes(content)
    _run("graph", "--db", db, code=2)
    _run("impact", S3_PLAN, "--db", db, code=2)
