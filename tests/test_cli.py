import json
from pathlib import Path

from typer.testing import CliRunner

from ariadne.cli import app

runner = CliRunner()
FIXTURES = Path(__file__).parent / "fixtures"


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
            "urn:ecaskp:aws:123456789012:aws_s3_bucket:logs",
            "--actual-uri",
            "urn:ecaskp:aws:123456789012:aws_s3_bucket:logs",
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
            "urn:ecaskp:aws:123456789012:aws_s3_bucket:logs",
            "--actual-uri",
            "urn:ecaskp:aws:123456789012:aws_s3_bucket:logs",
            "--declared-hash",
            "same",
            "--actual-hash",
            "same",
            "--demo",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {"drifted": False}