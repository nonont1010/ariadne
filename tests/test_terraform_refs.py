import json
from pathlib import Path

from ariadne.ingest.terraform_refs import resolve_dependencies, strip_indexes

PLAN = json.loads((Path(__file__).parent / "fixtures" / "terraform_plan_deps.json").read_text())
KNOWN = {strip_indexes(c["address"]) for c in PLAN["resource_changes"]}
ENI = "module.db.aws_network_interface.this"


def test_resolves_direct_module_and_depends_on_references():
    pairs, unresolved = resolve_dependencies(PLAN["configuration"], KNOWN)
    assert pairs == {
        ("aws_eip.nat", ENI),
        ("aws_iam_instance_profile.app", "aws_iam_role.app"),
        ("aws_instance.web", "aws_iam_instance_profile.app"),
        ("aws_instance.web", "aws_iam_role.app"),
        (ENI, "aws_security_group.web"),
    }
    assert unresolved == {"local.sg"}


def test_depends_on_module_survives_a_reference_to_its_output():
    plan = json.loads(json.dumps(PLAN))
    root = plan["configuration"]["root_module"]
    eip = next(r for r in root["resources"] if r["address"] == "aws_eip.nat")
    eip["depends_on"] = ["module.db"]
    root["module_calls"]["db"]["module"]["resources"].append(
        {"address": "aws_route.extra", "mode": "managed"}
    )
    pairs, _ = resolve_dependencies(
        plan["configuration"], KNOWN | {"module.db.aws_route.extra"}
    )
    assert ("aws_eip.nat", "module.db.aws_route.extra") in pairs


def test_no_configuration_yields_nothing():
    assert resolve_dependencies({}, KNOWN) == (set(), set())


def test_strip_indexes_handles_keys_containing_brackets():
    assert strip_indexes('module.a["x]y"].aws_x.y[0]') == "module.a.aws_x.y"
