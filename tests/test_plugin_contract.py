from pathlib import Path

import pytest

from ariadne.graph.store import PropertyGraphStore
from ariadne.ingest.plugin import IngestResult, ParserPlugin, apply_ingest
from ariadne.ingest.terraform import TerraformPlanParser
from ariadne.ingest.codepipeline import CodePipelineParser
from ariadne.schema import EdgeType, NodeLabel


@pytest.fixture
def terraform_fixture() -> Path:
    return Path(__file__).parent / "fixtures" / "terraform_plan_s3.json"


@pytest.fixture
def codepipeline_fixture() -> Path:
    return Path(__file__).parent / "fixtures" / "codepipeline_def.json"


def test_terraform_parser_implements_plugin_contract(terraform_fixture: Path):
    parser = TerraformPlanParser()
    assert isinstance(parser, ParserPlugin)
    assert isinstance(parser.name, str) and parser.name
    assert isinstance(parser.version, str) and parser.version
    raw = terraform_fixture.read_bytes()
    result = parser.parse(raw, source_artifact="tf://acme/logs.tfplan")
    assert isinstance(result, IngestResult)


def test_codepipeline_parser_implements_plugin_contract(codepipeline_fixture: Path):
    parser = CodePipelineParser()
    assert isinstance(parser, ParserPlugin)
    assert isinstance(parser.name, str) and parser.name
    assert isinstance(parser.version, str) and parser.version
    raw = codepipeline_fixture.read_text()
    result = parser.parse(raw, source_artifact="cp://acme/app-deploy.json")
    assert isinstance(result, IngestResult)


def test_apply_ingest_upserts_nodes_then_edges(terraform_fixture: Path):
    parser = TerraformPlanParser()
    result = parser.parse(
        terraform_fixture.read_bytes(), source_artifact="tf://acme/logs.tfplan"
    )
    store = PropertyGraphStore()
    assert store.node_count() == 0
    assert store.edge_count() == 0
    apply_ingest(store, result)
    assert store.node_count() == len(result.nodes)
    assert store.edge_count() == len(result.edges)