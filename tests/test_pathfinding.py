from __future__ import annotations

import os
import time
from datetime import datetime, timezone

import pytest

from ariadne.analytics.pathfinding import blast_radius, reachable, shortest_path
from ariadne.graph.store import PropertyGraphStore
from ariadne.provenance import Provenance
from ariadne.schema import EdgeType, GraphEdge, GraphNode, NodeLabel
from ariadne.uri import mint_uri


def _prov() -> Provenance:
    return Provenance(
        source_artifact="t://pathfinding",
        parser_version="0.1.0",
        ingested_at=datetime.now(timezone.utc),
        confidence_score=1.0,
    )


def _node(node_id: str) -> GraphNode:
    now = datetime.now(timezone.utc)
    return GraphNode(
        id=node_id,
        label=NodeLabel.CLOUD_RESOURCE,
        canonical_uri=mint_uri("aws", "1", "s3", node_id),
        properties={},
        provenance=_prov(),
        valid_from=now,
        valid_to=None,
    )


def _edge(edge_id: str, source_id: str, target_id: str, edge_type: EdgeType) -> GraphEdge:
    return GraphEdge(
        id=edge_id,
        type=edge_type,
        source_id=source_id,
        target_id=target_id,
        properties={},
        provenance=_prov(),
    )


def _diamond_store(*, reverse_edges: bool = False) -> PropertyGraphStore:
    """ingress -> a -> jewel; ingress -> b -> jewel."""
    store = PropertyGraphStore()
    for nid in ("ingress", "a", "b", "jewel", "island"):
        store.upsert_node(_node(nid))
    edges = (
        ("e-ia", "ingress", "a"),
        ("e-aj", "a", "jewel"),
        ("e-ib", "ingress", "b"),
        ("e-bj", "b", "jewel"),
    )
    if reverse_edges:
        edges = tuple(reversed(edges))
    for eid, src, tgt in edges:
        store.upsert_edge(_edge(eid, src, tgt, EdgeType.ROUTES_TO))
    return store


def test_shortest_path_diamond():
    store = _diamond_store()
    path = shortest_path(store, "ingress", "jewel")
    assert path == ["ingress", "a", "jewel"]


def test_shortest_path_diamond_reverse_edge_order():
    store = _diamond_store(reverse_edges=True)
    path = shortest_path(store, "ingress", "jewel")
    assert path == ["ingress", "a", "jewel"]


def test_blast_radius_within_two_hops():
    store = _diamond_store()
    radius = blast_radius(store, "ingress", max_hops=2)
    assert radius == {"ingress", "a", "b", "jewel"}


def test_reachable_and_unreachable():
    store = _diamond_store()
    assert reachable(store, "ingress", "jewel", max_hops=4) is True
    assert reachable(store, "ingress", "jewel", max_hops=1) is False
    assert reachable(store, "ingress", "island", max_hops=4) is False


def test_shortest_path_returns_none_when_missing():
    store = _diamond_store()
    assert shortest_path(store, "ingress", "island") is None
    assert shortest_path(store, "missing", "jewel") is None


def test_blast_radius_respects_edge_type_filter():
    store = PropertyGraphStore()
    store.upsert_node(_node("x"))
    store.upsert_node(_node("y"))
    store.upsert_edge(_edge("e1", "x", "y", EdgeType.CONTAINS))
    assert blast_radius(store, "x", max_hops=2, edge_types={EdgeType.CONTAINS}) == {
        "x",
        "y",
    }
    assert blast_radius(store, "x", max_hops=2) == {"x"}


def test_blast_radius_perf_smoke():
    store = PropertyGraphStore()
    n = 500
    for i in range(n):
        store.upsert_node(_node(f"n{i}"))
    for i in range(n - 1):
        store.upsert_edge(
            _edge(f"e{i}", f"n{i}", f"n{i + 1}", EdgeType.ROUTES_TO)
        )
    t0 = time.perf_counter()
    result = blast_radius(store, "n0", max_hops=4)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert result == {f"n{i}" for i in range(5)}
    if os.environ.get("ARIADNE_SKIP_PERF") != "1":
        assert elapsed_ms < 250, f"blast_radius took {elapsed_ms:.1f}ms"