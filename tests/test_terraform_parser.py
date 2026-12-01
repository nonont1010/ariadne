from pathlib import Path

from ariadne.graph.store import PropertyGraphStore
from ariadne.ingest.plugin import apply_ingest
from ariadne.ingest.terraform import TerraformPlanParser
from ariadne.schema import EdgeType, NodeLabel


def test_terraform_plan_emits_module_resources_and_provisions():
    fixture = Path(__file__).parent / "fixtures" / "terraform_plan_s3.json"
    parser = TerraformPlanParser()
    result = parser.parse(fixture.read_bytes(), source_artifact="tf://acme/main.tfplan")

    modules = [n for n in result.nodes if n.label == NodeLabel.IAC_MODULE]
    resources = [n for n in result.nodes if n.label == NodeLabel.CLOUD_RESOURCE]
    provisions = [e for e in result.edges if e.type == EdgeType.PROVISIONS]

    assert len(modules) >= 1
    assert len(resources) >= 2
    assert len(provisions) >= 2

    s3 = next(
        n
        for n in resources
        if n.properties.get("resource_type") == "AWS::S3::Bucket"
    )
    assert s3.canonical_uri == "urn:ecaskp:aws:123456789012:aws_s3_bucket:logs"

    role = next(
        n for n in resources if n.properties.get("resource_type") == "AWS::IAM::Role"
    )
    assert role.canonical_uri == "urn:ecaskp:aws:unknown:aws_iam_role:pipeline"

    module_ids = {m.id for m in modules}
    for edge in provisions:
        assert edge.source_id in module_ids
        assert any(r.id == edge.target_id for r in resources)

    assert modules[0].canonical_uri != "urn:ecaskp:iac:terraform:root"


def test_different_source_artifacts_yield_distinct_iac_modules_after_apply_ingest():
    fixture = Path(__file__).parent / "fixtures" / "terraform_plan_s3.json"
    parser = TerraformPlanParser()
    raw = fixture.read_bytes()

    result_a = parser.parse(raw, source_artifact="tf://acme/plan-a.tfplan")
    result_b = parser.parse(raw, source_artifact="tf://acme/plan-b.tfplan")

    modules_a = [n for n in result_a.nodes if n.label == NodeLabel.IAC_MODULE]
    modules_b = [n for n in result_b.nodes if n.label == NodeLabel.IAC_MODULE]
    assert len(modules_a) == 1
    assert len(modules_b) == 1
    assert modules_a[0].id != modules_b[0].id

    store = PropertyGraphStore()
    apply_ingest(store, result_a)
    apply_ingest(store, result_b)

    assert store.get_node(modules_a[0].id) is not None
    assert store.get_node(modules_b[0].id) is not None