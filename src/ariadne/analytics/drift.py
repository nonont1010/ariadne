from __future__ import annotations

import hashlib
import json

from ariadne.graph.store import PropertyGraphStore, _EDGE_ATTR
from ariadne.provenance import Provenance
from ariadne.schema import EdgeType, GraphEdge


def hash_payload(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _drift_edge_id(source_id: str, target_id: str) -> str:
    return f"drift:{source_id}:{target_id}"


def _remove_drifted_from_between(
    store: PropertyGraphStore, source_id: str, target_id: str
) -> None:
    g = store._g
    for u, v, key in list(g.edges(keys=True)):
        if u != source_id or v != target_id:
            continue
        edge_data = g.edges[u, v, key]
        edge = edge_data.get(_EDGE_ATTR)
        if edge is None or edge.type != EdgeType.DRIFTED_FROM:
            continue
        g.remove_edge(u, v, key)


def reconcile_drift(
    store: PropertyGraphStore,
    *,
    declared_uri: str,
    actual_uri: str,
    declared_hash: str,
    actual_hash: str,
    provenance: Provenance,
) -> GraphEdge | None:
    declared = store.get_node_by_uri(declared_uri)
    if declared is None:
        raise KeyError(f"missing declared node: {declared_uri!r}")
    actual = store.get_node_by_uri(actual_uri)
    if actual is None:
        raise KeyError(f"missing actual node: {actual_uri!r}")

    if declared_hash == actual_hash:
        _remove_drifted_from_between(store, actual.id, declared.id)
        return None

    new_props = {
        **actual.properties,
        "declared_hash": declared_hash,
        "actual_hash": actual_hash,
    }
    store.upsert_node(actual.model_copy(update={"properties": new_props}))

    edge = GraphEdge(
        id=_drift_edge_id(actual.id, declared.id),
        type=EdgeType.DRIFTED_FROM,
        source_id=actual.id,
        target_id=declared.id,
        properties={
            "attribute_diff": {
                "declared_hash": declared_hash,
                "actual_hash": actual_hash,
            }
        },
        provenance=provenance,
    )
    store.upsert_edge(edge)
    return edge