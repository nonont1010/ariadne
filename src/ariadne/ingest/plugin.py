from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from ariadne.graph.store import PropertyGraphStore
from ariadne.schema import EdgeType, GraphEdge, GraphNode


@dataclass(frozen=True)
class EdgeScope:
    """Edges the artifact lists in full, so a saved one it does not list is gone.

    Covers edges of `type` from `sources` to `targets` (None means any target).
    """

    type: EdgeType
    sources: frozenset[str]
    targets: frozenset[str] | None = None
    owns_targets: bool = False  # the target goes away with its edge

    def covers(self, edge: GraphEdge) -> bool:
        return (
            edge.type == self.type
            and edge.source_id in self.sources
            and (self.targets is None or edge.target_id in self.targets)
        )


@dataclass(frozen=True)
class IngestResult:
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    unresolved: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)  # ids of nodes the artifact says are gone
    scopes: list[EdgeScope] = field(default_factory=list)


@runtime_checkable
class ParserPlugin(Protocol):
    name: str
    version: str

    def parse(self, raw: bytes | str, *, source_artifact: str) -> IngestResult: ...


def apply_ingest(
    store: PropertyGraphStore, result: IngestResult, *, remove: bool = True
) -> list[str]:
    """Merge a result into the store and return the URIs of the nodes it removed.

    With `remove=False` nothing is taken out, only added or updated.
    """
    for node in result.nodes:
        store.upsert_node(node)
    for edge in result.edges:
        store.upsert_edge(edge)
    if not remove:
        return []

    gone = set(result.removed)
    listed = {edge.id for edge in result.edges}
    for edge in store.edges():
        for scope in result.scopes:
            if edge.id not in listed and scope.covers(edge):
                store.remove_edge(edge.id)
                if scope.owns_targets:
                    gone.add(edge.target_id)
                break

    removed = []
    for node_id in gone - {node.id for node in result.nodes}:
        node = store.get_node(node_id)
        if node is not None:
            store.remove_node(node_id)
            removed.append(node.canonical_uri)
    return sorted(removed)
