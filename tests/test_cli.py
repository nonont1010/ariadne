import json
from datetime import datetime, timezone
from importlib import resources
from pathlib import Path

from typer.testing import CliRunner

from ariadne.cli import app
from ariadne.temporal.store import BitemporalDocumentStore
from ariadne.data import DEMO_TERRAFORM_PLAN

runner = CliRunner()
FIXTURES = Path(__file__).parent / "fixtures"


def test_ingest_terraform_db_stores_node_properties_snapshot(tmp_path):
    plan = FIXTURES / "terraform_plan_s3.json"
    db_path = tmp_path / "snapshots.sqlite"
    uri = "urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs"
    result = runner.invoke(
        app, ["ingest", "terraform", str(plan), "--db", str(db_path)]
    )
    assert result.exit_code == 0, result.output
    assert db_path.is_file()

    store = BitemporalDocumentStore(db_path)
    payload = store.get_at(uri, datetime.now(timezone.utc))
    assert payload is not None
    assert payload.get("resource_type") == "AWS::S3::Bucket"
    assert payload.get("terraform_name") == "logs"
    assert "format_version" not in payload
    assert "resource_changes" not in payload


def test_ingest_terraform_fixture_prints_counts():
    plan = FIXTURES / "terraform_plan_s3.json"
    result = runner.invoke(app, ["ingest", "terraform", str(plan)])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["nodes"] > 0
    assert payload["edges"] > 0


def test_ingest_codepipeline_fixture_prints_counts():
    definition = FIXTURES / "codepipeline_def.json"
    result = runner.invoke(app, ["ingest", "codepipeline", str(definition)])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["nodes"] > 0
    assert payload["edges"] > 0


def test_packaged_demo_terraform_plan_resource():
    ref = resources.files("ariadne.data") / DEMO_TERRAFORM_PLAN
    assert ref.is_file()
    assert len(ref.read_bytes()) > 0


def test_demo_commands_work_outside_repo_root(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "blast-radius",
            "urn:ecaskp:network:internet",
            "--hops",
            "4",
            "--demo",
        ],
    )
    assert result.exit_code == 0, result.output


def test_blast_radius_demo_exit_zero():
    result = runner.invoke(
        app,
        [
            "blast-radius",
            "urn:ecaskp:network:internet",
            "--hops",
            "4",
            "--demo",
        ],
    )
    assert result.exit_code == 0, result.output
    uris = json.loads(result.stdout)
    assert isinstance(uris, list)
    assert len(uris) >= 1


def test_drift_demo_reports_drifted():
    result = runner.invoke(
        app,
        [
            "drift",
            "--declared-uri",
            "urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs",
            "--actual-uri",
            "urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs",
            "--declared-hash",
            "aaa",
            "--actual-hash",
            "bbb",
            "--demo",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {"drifted": True}


def test_drift_demo_reports_no_drift_when_hashes_match():
    result = runner.invoke(
        app,
        [
            "drift",
            "--declared-uri",
            "urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs",
            "--actual-uri",
            "urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs",
            "--declared-hash",
            "same",
            "--actual-hash",
            "same",
            "--demo",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {"drifted": False}