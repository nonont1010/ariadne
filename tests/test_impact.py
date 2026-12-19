import hashlib
import json
from pathlib import Path

from typer.testing import CliRunner

from ariadne.analytics.impact import assess_impact
from ariadne.analytics.pathfinding import dependencies
from ariadne.cli import app
from ariadne.graph.persistence import open_graph, read_graph
from ariadne.graph.store import PropertyGraphStore
from ariadne.ingest.plugin import apply_ingest
from ariadne.ingest.terraform import TerraformPlanParser
from ariadne.ingest.terraform_changes import planned_changes

runner = CliRunner()
FIXTURES = Path(__file__).parent / "fixtures"
DEPS = FIXTURES / "terraform_plan_deps.json"
CHANGES = FIXTURES / "terraform_plan_changes.json"
S3_PLAN = FIXTURES / "terraform_plan_s3.json"
PREFIX = "urn:ecaskp:aws:unknown:"


def _saved(tmp_path) -> Path:
    db = tmp_path / "g.sqlite"
    result = runner.invoke(app, ["ingest", "terraform", str(DEPS), "--db", str(db)])
    assert result.exit_code == 0, result.output
    return db


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_read_graph_loads_the_saved_graph_and_leaves_the_file_alone(tmp_path):
    db = _saved(tmp_path)
    before = _digest(db)
    store = read_graph(db)
    assert _digest(db) == before
    with open_graph(db) as locked:
        assert (store.node_count(), store.edge_count()) == (locked.node_count(), locked.edge_count())


def test_dependencies_walks_towards_what_a_node_uses():
    store = PropertyGraphStore()
    apply_ingest(store, TerraformPlanParser().parse(DEPS.read_bytes(), source_artifact="t://x"))
    eip = store.get_node_by_uri(PREFIX + "aws_eip:aws_eip.nat")
    reached = {store.get_node(n).canonical_uri for n in dependencies(store, eip.id)}
    assert reached == {
        PREFIX + "aws_eip:aws_eip.nat",
        PREFIX + "aws_network_interface:module.db.aws_network_interface.this",
        PREFIX + "aws_security_group:aws_security_group.web",
    }


def test_impact_lists_changed_and_affected_nodes(tmp_path):
    store = read_graph(_saved(tmp_path))
    report = assess_impact(store, planned_changes(json.loads(CHANGES.read_text())))
    by_address = {c["address"]: c for c in report["changed"]}
    assert {a: c["action"] for a, c in by_address.items()} == {
        "aws_eip.nat": "delete",
        "aws_iam_role.app": "replace",
        "aws_security_group.web": "update",
    }
    assert by_address["aws_security_group.web"]["affected"] == [
        PREFIX + "aws_eip:aws_eip.nat",
        PREFIX + "aws_network_interface:module.db.aws_network_interface.this",
    ]
    assert report["affected"] == [
        PREFIX + "aws_iam_instance_profile:aws_iam_instance_profile.app",
        PREFIX + "aws_instance:aws_instance.web[0]",
        PREFIX + "aws_instance:aws_instance.web[1]",
        PREFIX + "aws_network_interface:module.db.aws_network_interface.this",
    ]
    assert report["upstream"] == [PREFIX + "aws_network_interface:module.db.aws_network_interface.this"]
    assert report["unknown"] == ["aws_s3_bucket.gone"]


def test_cli_impact_does_not_alter_the_saved_graph(tmp_path):
    db = _saved(tmp_path)
    before = _digest(db)
    result = runner.invoke(app, ["impact", str(CHANGES), "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["unknown"] == ["aws_s3_bucket.gone"]
    assert _digest(db) == before


def test_cli_impact_counts_resources_created_by_the_plan_itself():
    result = runner.invoke(app, ["impact", str(S3_PLAN)])
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert [c["action"] for c in report["changed"]] == ["create", "create"]
    assert report["unknown"] == []


def test_cli_impact_without_a_saved_graph_reports_deletes_as_unknown():
    result = runner.invoke(app, ["impact", str(CHANGES)])
    assert json.loads(result.stdout)["unknown"] == ["aws_eip.nat", "aws_s3_bucket.gone"]


def test_cli_impact_update_missing_from_the_saved_graph_is_unknown(tmp_path):
    plan = json.loads(CHANGES.read_text())
    for change in plan["resource_changes"]:
        if change["address"] == "aws_security_group.web":
            # A different account than the saved graph's, as when tags are unknown.
            change["change"]["after"] = {"tags": {"AccountId": "999999999999"}}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan))
    result = runner.invoke(app, ["impact", str(path), "--db", str(_saved(tmp_path))])
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert "aws_security_group.web" in report["unknown"]
    assert "aws_security_group.web" not in [c["address"] for c in report["changed"]]
