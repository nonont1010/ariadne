from datetime import datetime, timezone

import pytest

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


def _node(node_id: str, uri_suffix: str) -> GraphNode:
    now = datetime.now(timezone.utc)
    return GraphNode(
        id=node_id,
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=mint_uri("aws", "1", "s3", uri_suffix),
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )


def test_upsert_edge_rejects_missing_endpoints():
    g = PropertyGraphStore()
    g.upsert_node(_node("a", "a"))
    edge = GraphEdge(
        id="e1",
        type=EdgeType.PROVISIONS,
        source_id="a",
        target_id="missing",
        properties={},
        provenance=_prov(),
    )
    with pytest.raises(KeyError, match="missing target node"):
        g.upsert_edge(edge)
    assert g.node_count() == 1
    assert g.edge_count() == 0


def test_upsert_edge_replaces_by_id_when_endpoints_change():
    g = PropertyGraphStore()
    g.upsert_node(_node("a", "a"))
    g.upsert_node(_node("b", "b"))
    g.upsert_node(_node("c", "c"))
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
    assert g.edge_count() == 1
    g.upsert_edge(
        GraphEdge(
            id="e1",
            type=EdgeType.ROUTES_TO,
            source_id="a",
            target_id="c",
            properties={},
            provenance=_prov(),
        )
    )
    assert g.edge_count() == 1
    neigh_b = g.neighbors("b", edge_types={EdgeType.PROVISIONS}, direction="in")
    neigh_c = g.neighbors("c", edge_types={EdgeType.ROUTES_TO}, direction="in")
    assert [n.id for n in neigh_b] == []
    assert [n.id for n in neigh_c] == ["a"]


def test_upsert_node_rejects_uri_collision():
    g = PropertyGraphStore()
    uri = mint_uri("aws", "1", "lambda", "shared")
    g.upsert_node(
        GraphNode(
            id="n1",
            label=NodeLabel.CLOUD_RESOURCE,
            canonical_uri=uri,
            properties={},
            provenance=_prov(),
            valid_from=datetime.now(timezone.utc),
            valid_to=None,
        )
    )
    other = GraphNode(
        id="n2",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=uri,
        properties={},
        provenance=_prov(),
        valid_from=datetime.now(timezone.utc),
        valid_to=None,
    )
    with pytest.raises(ValueError, match="already owned"):
        g.upsert_node(other)
    assert g.get_node_by_uri(uri).id == "n1"


def test_upsert_node_uri_collision_preserves_existing_uri_index():
    g = PropertyGraphStore()
    uri_a = mint_uri("aws", "1", "s3", "a")
    uri_b = mint_uri("aws", "1", "s3", "b")
    now = datetime.now(timezone.utc)
    n1 = GraphNode(
        id="n1",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=uri_a,
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )
    n2 = GraphNode(
        id="n2",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=uri_b,
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )
    g.upsert_node(n1)
    g.upsert_node(n2)
    n1_steal_b = GraphNode(
        id="n1",
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=uri_b,
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )
    with pytest.raises(ValueError, match="already owned"):
        g.upsert_node(n1_steal_b)
    assert g.get_node_by_uri(uri_a).id == "n1"
    assert g.get_node_by_uri(uri_b).id == "n2"


def test_remove_edge_by_id():
    g = PropertyGraphStore()
    g.upsert_node(_node("a", "a"))
    g.upsert_node(_node("b", "b"))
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
    assert g.edge_count() == 1
    g.remove_edge("e1")
    assert g.edge_count() == 0


def test_remove_edge_raises_when_missing():
    g = PropertyGraphStore()
    with pytest.raises(KeyError, match="missing edge"):
        g.remove_edge("no-such-edge")


def test_remove_edges_between():
    g = PropertyGraphStore()
    g.upsert_node(_node("a", "a"))
    g.upsert_node(_node("b", "b"))
    g.upsert_edge(
        GraphEdge(
            id="drift-1",
            type=EdgeType.DRIFTED_FROM,
            source_id="a",
            target_id="b",
            properties={},
            provenance=_prov(),
        )
    )
    g.upsert_edge(
        GraphEdge(
            id="other-type",
            type=EdgeType.PROVISIONS,
            source_id="a",
            target_id="b",
            properties={},
            provenance=_prov(),
        )
    )
    assert g.edge_count() == 2
    removed = g.remove_edges_between("a", "b", EdgeType.DRIFTED_FROM)
    assert removed == 1
    assert g.edge_count() == 1
    assert g.remove_edges_between("a", "b", EdgeType.DRIFTED_FROM) == 0


def test_neighbors_inbound():
    g = PropertyGraphStore()
    g.upsert_node(_node("a", "a"))
    g.upsert_node(_node("b", "b"))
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
    neigh = g.neighbors("b", edge_types={EdgeType.PROVISIONS}, direction="in")
    assert [n.id for n in neigh] == ["a"]