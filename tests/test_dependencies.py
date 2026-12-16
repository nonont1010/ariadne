import json
from pathlib import Path

from typer.testing import CliRunner

from ariadne.analytics.pathfinding import dependents
from ariadne.cli import app
from ariadne.graph.store import PropertyGraphStore
from ariadne.ingest.codepipeline import CodePipelineParser
from ariadne.ingest.plugin import apply_ingest
from ariadne.ingest.terraform import TerraformPlanParser
from ariadne.schema import EdgeType

runner = CliRunner()
FIXTURES = Path(__file__).parent / "fixtures"
PLAN = FIXTURES / "terraform_plan_deps.json"
SG = "urn:ecaskp:aws:unknown:aws_security_group:aws_security_group.web"
ROLE = "urn:ecaskp:aws:unknown:aws_iam_role:aws_iam_role.app"


def _graph(name, parser):
    store = PropertyGraphStore()
    apply_ingest(store, parser.parse((FIXTURES / name).read_bytes(), source_artifact="t://x"))
    return store


def _dependent_addresses(store, uri):
    start = store.get_node_by_uri(uri)
    return {store.get_node(n).properties["address"] for n in dependents(store, start.id)}


def test_security_group_change_reaches_its_users():
    store = _graph(PLAN.name, TerraformPlanParser())
    assert _dependent_addresses(store, SG) == {
        "aws_security_group.web",
        "module.db.aws_network_interface.this",
        "aws_eip.nat",
    }


def test_role_change_reaches_every_instance():
    store = _graph(PLAN.name, TerraformPlanParser())
    assert {"aws_instance.web[0]", "aws_instance.web[1]"} <= _dependent_addresses(store, ROLE)


def test_fanned_out_edges_have_lower_confidence():
    plan = json.loads(PLAN.read_text())
    plan["configuration"]["root_module"]["resources"].append(
        {
            "address": "aws_security_group.web2",
            "mode": "managed",
            "expressions": {"x": {"references": ["aws_instance.web"]}},
        }
    )
    plan["resource_changes"].append(
        {"address": "aws_security_group.web2", "type": "aws_security_group",
         "name": "web2", "change": {"after": {}}}
    )
    result = TerraformPlanParser().parse(json.dumps(plan), source_artifact="t://x")
    scores = {
        e.provenance.confidence_score
        for e in result.edges
        if e.type == EdgeType.DEPENDS_ON and e.source_id.endswith(".web2")
    }
    assert scores == {0.8}


def test_pipeline_assumes_its_role():
    store = _graph("codepipeline_def.json", CodePipelineParser())
    role = store.get_node_by_uri("urn:ecaskp:aws:123456789012:iam-role:pipeline-role")
    assert len(dependents(store, role.id)) == 2


def test_cli_reports_unresolved_and_lists_dependents(tmp_path):
    db = str(tmp_path / "g.sqlite")
    ingest = runner.invoke(app, ["ingest", "terraform", str(PLAN), "--db", db])
    assert json.loads(ingest.stdout)["unresolved"] == ["local.sg"]
    result = runner.invoke(app, ["blast-radius", SG, "--db", db, "--dependents"])
    assert result.exit_code == 0, result.output
    assert "urn:ecaskp:aws:unknown:aws_eip:aws_eip.nat" in json.loads(result.stdout)
