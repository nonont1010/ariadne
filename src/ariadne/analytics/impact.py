"""Which nodes does a Terraform plan touch, and what depends on them."""

from __future__ import annotations

from ariadne.analytics.pathfinding import dependencies, dependents
from ariadne.graph.store import PropertyGraphStore
from ariadne.ingest.terraform_changes import PlannedChange


def _uris(store: PropertyGraphStore, ids: set[str]) -> list[str]:
    return sorted(n.canonical_uri for i in ids if (n := store.get_node(i)) is not None)


def assess_impact(
    store: PropertyGraphStore, changes: list[PlannedChange], max_hops: int = 4
) -> dict:
    """Changed nodes with what depends on each, plus the combined affected and upstream sets.

    `unknown` lists changed addresses that are not in the graph (nothing can be said about them).
    """
    changed_ids: set[str] = set()
    affected: set[str] = set()
    upstream: set[str] = set()
    entries: list[dict] = []
    unknown: list[str] = []
    for change in changes:
        node = store.get_node_by_uri(change.uri)
        if node is None:
            unknown.append(change.address)
            continue
        downstream = dependents(store, node.id, max_hops=max_hops) - {node.id}
        changed_ids.add(node.id)
        affected |= downstream
        upstream |= dependencies(store, node.id, max_hops=max_hops) - {node.id}
        entries.append(
            {
                "uri": change.uri,
                "address": change.address,
                "action": change.action,
                "affected": _uris(store, downstream),
            }
        )
    return {
        "changed": entries,
        "affected": _uris(store, affected - changed_ids),
        "upstream": _uris(store, upstream - changed_ids),
        "unknown": sorted(unknown),
    }
