from datetime import datetime, timezone

from ariadne.graph.store import PropertyGraphStore
from ariadne.provenance import Provenance
from ariadne.schema import EdgeType, GraphEdge, GraphNode, NodeLabel
from ariadne.uri import mint_uri


def _prov():
    return Provenance(
        source_artifact="t://a",
        parser_version="0.1.0",
        ingested_at=datetime.now(timezone.utc),
        confidence_score=1.0,
    )


def test_upsert_and_lookup_by_uri():
    g = PropertyGraphStore()
    uri = mint_uri("aws", "1", "lambda", "api")
    n = GraphNode(
        id="n1",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=uri,
        properties={"resource_type": "AWS::Lambda::Function"},
        provenance=_prov(),
        valid_from=datetime.now(timezone.utc),
        valid_to=None,
    )
    g.upsert_node(n)
    assert g.get_node_by_uri(uri).id == "n1"
    assert g.node_count() == 1


def test_neighbors_filtered_by_edge_type():
    g = PropertyGraphStore()
    now = datetime.now(timezone.utc)
    a = GraphNode(
        id="a",
        label=NodeLabel.IAC_MODULE,
        canonical_uri=mint_uri("iac", "mod", "a"),
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )
    b = GraphNode(
        id="b",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=mint_uri("aws", "1", "s3", "b"),
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )
    c = GraphNode(
        id="c",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=mint_uri("aws", "1", "s3", "c"),
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )
    g.upsert_node(a)
    g.upsert_node(b)
    g.upsert_node(c)
    g.upsert_edge(
        GraphEdge(
            id="e1",
            type=EdgeType.PROVISIONS,
            source_id="a",
            target_id="b",
            properties={},
            provenance=_prov(),
        )
    )
    g.upsert_edge(
        GraphEdge(
            id="e2",
            type=EdgeType.ROUTES_TO,
            source_id="b",
            target_id="c",
            properties={},
            provenance=_prov(),
        )
    )
    neigh = g.neighbors("a", edge_types={EdgeType.PROVISIONS}, direction="out")
    assert [n.id for n in neigh] == ["b"]