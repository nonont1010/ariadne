"""SQLite persistence for the property graph and its history.

`graph_nodes` and `graph_edges` hold the current graph. `graph_history` holds one row
per version of a node or edge, with the interval in which it was the saved state.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from ariadne.graph.store import PropertyGraphStore
from ariadne.schema import GraphEdge, GraphNode

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS graph_nodes (id TEXT PRIMARY KEY, body TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS graph_edges (id TEXT PRIMARY KEY, body TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS graph_history (kind TEXT NOT NULL, id TEXT NOT NULL, "
    "body TEXT NOT NULL, valid_from TEXT NOT NULL, valid_to TEXT)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_graph_history_open "
    "ON graph_history(kind, id) WHERE valid_to IS NULL",
)

# Reading the same configuration again, or from another path, is not a change.
_NOT_CONTENT = {
    "valid_from": True,
    "valid_to": True,
    "provenance": {"ingested_at", "source_artifact"},
}


class NoHistoryError(LookupError):
    """The database holds no history for the requested time."""


def _iso(moment: datetime) -> str:
    """Fixed-width UTC text, so that text order is time order. Naive times are UTC."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).isoformat(timespec="microseconds")


def _load(conn: sqlite3.Connection) -> PropertyGraphStore:
    store = PropertyGraphStore()
    for (body,) in conn.execute("SELECT body FROM graph_nodes"):
        store.upsert_node(GraphNode.model_validate_json(body))
    for (body,) in conn.execute("SELECT body FROM graph_edges"):
        store.upsert_edge(GraphEdge.model_validate_json(body))
    return store


def _load_at(conn: sqlite3.Connection, at: datetime) -> PropertyGraphStore:
    has_table = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'graph_history'").fetchone()
    first = conn.execute("SELECT MIN(valid_from) FROM graph_history").fetchone()[0] if has_table else None
    if first is None:
        raise NoHistoryError("no history recorded yet; the next ingest --db starts it")
    moment = _iso(at)
    if moment < first:
        raise NoHistoryError(f"no history before {first}")

    def bodies(kind: str) -> Iterator[tuple[str, str, str | None]]:
        return conn.execute(
            "SELECT body, valid_from, valid_to FROM graph_history "
            "WHERE kind = ? AND valid_from <= ? AND (valid_to IS NULL OR ? < valid_to)",
            (kind, moment, moment),
        )

    store = PropertyGraphStore()
    for body, start, end in bodies("node"):
        interval = {
            "valid_from": datetime.fromisoformat(start),
            "valid_to": datetime.fromisoformat(end) if end else None,
        }
        store.upsert_node(GraphNode.model_validate_json(body).model_copy(update=interval))
    for body, _, _ in bodies("edge"):
        store.upsert_edge(GraphEdge.model_validate_json(body))
    return store


def read_graph(db_path: str | Path, at: datetime | None = None) -> PropertyGraphStore:
    """Load the graph, as it is or as it was at `at`, without locking or saving anything."""
    conn = sqlite3.connect(f"{Path(db_path).resolve().as_uri()}?mode=ro", uri=True, isolation_level=None)
    try:
        # One transaction, so a concurrent ingest cannot land between the two reads.
        conn.execute("BEGIN")
        return _load(conn) if at is None else _load_at(conn, at)
    finally:
        conn.close()


def _seed_history(conn: sqlite3.Connection, store: PropertyGraphStore) -> None:
    """Start the history of a graph saved before history was kept."""
    if conn.execute("SELECT 1 FROM graph_history LIMIT 1").fetchone():
        return
    starts = {node.id: node.valid_from for node in store.nodes()}
    rows = [("node", n.id, n.model_dump_json(), _iso(n.valid_from)) for n in store.nodes()]
    for e in store.edges():
        # An edge cannot start before both of its ends.
        start = max(e.provenance.ingested_at, starts[e.source_id], starts[e.target_id])
        rows.append(("edge", e.id, e.model_dump_json(), _iso(start)))
    conn.executemany("INSERT INTO graph_history VALUES (?, ?, ?, ?, NULL)", rows)


def _content(item: GraphNode | GraphEdge) -> dict:
    return item.model_dump(exclude=_NOT_CONTENT)


def _record(
    conn: sqlite3.Connection,
    kind: str,
    before: dict[str, GraphNode] | dict[str, GraphEdge],
    after: dict[str, GraphNode] | dict[str, GraphEdge],
    stamp: str,
) -> set[str]:
    """Close versions that ended and open new ones. Returns the ids that did not change."""
    same = {i for i in before.keys() & after.keys() if _content(before[i]) == _content(after[i])}
    conn.executemany(
        "UPDATE graph_history SET valid_to = ? WHERE kind = ? AND id = ? AND valid_to IS NULL",
        [(stamp, kind, i) for i in before.keys() - same],
    )
    conn.executemany(
        "INSERT INTO graph_history VALUES (?, ?, ?, ?, NULL)",
        [(kind, i, item.model_dump_json(), stamp) for i, item in after.items() if i not in same],
    )
    return same


@contextmanager
def open_graph(db_path: str | Path) -> Iterator[PropertyGraphStore]:
    """Load the graph, yield it, and save it back if the block succeeds.

    What the block changed is added to the history. The write lock is held for the
    whole block so concurrent writers cannot overwrite each other.
    """
    conn = sqlite3.connect(db_path, isolation_level=None)
    try:
        conn.execute("BEGIN IMMEDIATE")
        for statement in _SCHEMA:
            conn.execute(statement)

        store = _load(conn)
        _seed_history(conn, store)
        old_nodes = {node.id: node for node in store.nodes()}
        old_edges = {edge.id: edge for edge in store.edges()}

        yield store

        # Never earlier than what is recorded, even if the clock was set back.
        latest = conn.execute("SELECT MAX(MAX(valid_from), MAX(COALESCE(valid_to, ''))) FROM graph_history")
        stamp = max(_iso(datetime.now(timezone.utc)), latest.fetchone()[0] or "")
        nodes = {node.id: node for node in store.nodes()}
        edges = {edge.id: edge for edge in store.edges()}
        same = _record(conn, "node", old_nodes, nodes, stamp)
        _record(conn, "edge", old_edges, edges, stamp)
        for i, node in nodes.items():
            start = old_nodes[i].valid_from if i in same else datetime.fromisoformat(stamp)
            nodes[i] = node.model_copy(update={"valid_from": start})

        conn.execute("DELETE FROM graph_nodes")
        conn.execute("DELETE FROM graph_edges")
        conn.executemany(
            "INSERT INTO graph_nodes VALUES (?, ?)",
            ((node.id, node.model_dump_json()) for node in nodes.values()),
        )
        conn.executemany(
            "INSERT INTO graph_edges VALUES (?, ?)",
            ((edge.id, edge.model_dump_json()) for edge in edges.values()),
        )
        conn.execute("COMMIT")
    finally:
        # Closing without COMMIT rolls the transaction back.
        conn.close()
