from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from ariadne.graph.store import PropertyGraphStore
from ariadne.schema import GraphEdge, GraphNode


@dataclass(frozen=True)
class IngestResult:
    nodes: list[GraphNode]
    edges: list[GraphEdge]


@runtime_checkable
class ParserPlugin(Protocol):
    name: str
    version: str

    def parse(self, raw: bytes | str, *, source_artifact: str) -> IngestResult: ...


def apply_ingest(store: PropertyGraphStore, result: IngestResult) -> None:
    for node in result.nodes:
        store.upsert_node(node)
    for edge in result.edges:
        store.upsert_edge(edge)