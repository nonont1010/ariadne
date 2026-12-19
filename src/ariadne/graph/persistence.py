"""SQLite persistence for the property graph."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from ariadne.graph.store import PropertyGraphStore
from ariadne.schema import GraphEdge, GraphNode

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS graph_nodes (id TEXT PRIMARY KEY, body TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS graph_edges (id TEXT PRIMARY KEY, body TEXT NOT NULL)",
)


def _load(conn: sqlite3.Connection) -> PropertyGraphStore:
    store = PropertyGraphStore()
    for (body,) in conn.execute("SELECT body FROM graph_nodes"):
        store.upsert_node(GraphNode.model_validate_json(body))
    for (body,) in conn.execute("SELECT body FROM graph_edges"):
        store.upsert_edge(GraphEdge.model_validate_json(body))
    return store


def read_graph(db_path: str | Path) -> PropertyGraphStore:
    """Load the graph without taking the write lock or saving anything."""
    conn = sqlite3.connect(f"{Path(db_path).resolve().as_uri()}?mode=ro", uri=True, isolation_level=None)
    try:
        # One transaction, so a concurrent ingest cannot land between the two reads.
        conn.execute("BEGIN")
        return _load(conn)
    finally:
        conn.close()


@contextmanager
def open_graph(db_path: str | Path) -> Iterator[PropertyGraphStore]:
    """Load the graph, yield it, and save it back if the block succeeds.

    The write lock is held for the whole block so concurrent writers cannot
    overwrite each other.
    """
    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        conn.execute("BEGIN IMMEDIATE")
        for statement in _SCHEMA:
            conn.execute(statement)

        store = _load(conn)

        yield store

        conn.execute("DELETE FROM graph_nodes")
        conn.execute("DELETE FROM graph_edges")
        conn.executemany(
            "INSERT INTO graph_nodes VALUES (?, ?)",
            ((node.id, node.model_dump_json()) for node in store.nodes()),
        )
        conn.executemany(
            "INSERT INTO graph_edges VALUES (?, ?)",
            ((edge.id, edge.model_dump_json()) for edge in store.edges()),
        )
        conn.execute("COMMIT")
    finally:
        # Closing without COMMIT rolls the transaction back.
        conn.close()
