from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from ariadne.llm import DEFAULT_LLM_MODE, LLMMode
from ariadne.provenance import Provenance
from ariadne.schema import EdgeType, GraphEdge, GraphNode, NodeLabel
from ariadne.uri import mint_uri


def test_default_llm_disabled():
    assert DEFAULT_LLM_MODE == LLMMode.DISABLED


def test_graph_node_requires_canonical_uri():
    now = datetime.now(timezone.utc)
    prov = Provenance(
        source_artifact="test://x",
        parser_version="0.1.0",
        ingested_at=now,
        confidence_score=1.0,
    )
    uri = mint_uri("aws", "111", "s3", "bucket-a")
    node = GraphNode(
        id="n1",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=uri,
        properties={"resource_type": "AWS::S3::Bucket"},
        provenance=prov,
        valid_from=now,
        valid_to=None,
    )
    assert node.canonical_uri.startswith("urn:ecaskp:")
    edge = GraphEdge(
        id="e1",
        type=EdgeType.PROVISIONS,
        source_id="n0",
        target_id="n1",
        properties={},
        provenance=prov,
    )
    assert edge.type == EdgeType.PROVISIONS


def _sample_node(canonical_uri: str) -> GraphNode:
    now = datetime.now(timezone.utc)
    prov = Provenance(
        source_artifact="test://x",
        parser_version="0.1.0",
        ingested_at=now,
        confidence_score=1.0,
    )
    return GraphNode(
        id="n1",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=canonical_uri,
        properties={},
        provenance=prov,
        valid_from=now,
        valid_to=None,
    )


@pytest.mark.parametrize(
    "bad_uri",
    [
        "urn:ecaskp::x",
        "urn:ecaskp:aws",
        "not-a-urn",
        "urn:ecaskp:",
    ],
)
def test_graph_node_rejects_malformed_canonical_uri(bad_uri):
    with pytest.raises(ValidationError):
        _sample_node(bad_uri)


def test_graph_node_canonical_uri_immutable():
    node = _sample_node(mint_uri("aws", "1", "s3", "b"))
    with pytest.raises(ValidationError):
        node.canonical_uri = mint_uri("aws", "2", "s3", "b")