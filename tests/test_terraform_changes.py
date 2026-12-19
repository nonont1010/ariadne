import json
from pathlib import Path

import pytest

from ariadne.ingest.terraform_changes import classify, planned_changes

PLAN = json.loads((Path(__file__).parent / "fixtures" / "terraform_plan_changes.json").read_text())


@pytest.mark.parametrize(
    ("actions", "expected"),
    [
        (["create"], "create"),
        (["update"], "update"),
        (["delete"], "delete"),
        (["delete", "create"], "replace"),
        (["create", "delete"], "replace"),
        (["no-op"], None),
        (["read"], None),
        ([], None),
    ],
)
def test_classify(actions, expected):
    assert classify(actions) == expected


def test_planned_changes_skip_noops_and_data_sources_and_cover_deletes():
    changes = planned_changes(PLAN)
    assert [(c.address, c.action) for c in changes] == [
        ("aws_eip.nat", "delete"),
        ("aws_iam_role.app", "replace"),
        ("aws_s3_bucket.gone", "delete"),
        ("aws_security_group.web", "update"),
    ]
    assert changes[0].uri == "urn:ecaskp:aws:unknown:aws_eip:aws_eip.nat"


def test_a_delete_takes_its_account_from_the_prior_state():
    plan = {
        "resource_changes": [
            {
                "address": "aws_s3_bucket.old",
                "mode": "managed",
                "type": "aws_s3_bucket",
                "name": "old",
                "change": {
                    "actions": ["delete"],
                    "before": {"tags": {"AccountId": "123456789012"}},
                    "after": None,
                },
            }
        ]
    }
    assert planned_changes(plan)[0].uri == "urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.old"
