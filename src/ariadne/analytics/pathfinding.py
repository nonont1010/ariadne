from __future__ import annotations

from collections import deque

from ariadne.graph.store import PropertyGraphStore
from ariadne.schema import EdgeType

DEFAULT_PATHFINDING_EDGE_TYPES: frozenset[EdgeType] = frozenset(
    {
        EdgeType.ROUTES_TO,
        EdgeType.READS_FROM,
        EdgeType.WRITES_TO,
        EdgeType.ALLOWS_INGRESS,
        EdgeType.ALLOWS_EGRESS,
        EdgeType.ASSUMES_ROLE,
        EdgeType.DEPLOYS,
        EdgeType.PROVISIONS,
    }
)


# Edges that point from a dependent to the thing it depends on.
DEPENDENCY_EDGE_TYPES: frozenset[EdgeType] = frozenset(
    {EdgeType.DEPENDS_ON, EdgeType.ASSUMES_ROLE}
)


def _edge_types(edge_types: set[EdgeType] | None) -> set[EdgeType]:
    if edge_types is None:
        return set(DEFAULT_PATHFINDING_EDGE_TYPES)
    return edge_types


def blast_radius(
    store: PropertyGraphStore,
    start_id: str,
    max_hops: int = 4,
    edge_types: set[EdgeType] | None = None,
    direction: str = "out",
) -> set[str]:
    types = _edge_types(edge_types)
    if store.get_node(start_id) is None:
        return set()

    visited: set[str] = {start_id}
    frontier: deque[tuple[str, int]] = deque([(start_id, 0)])

    while frontier:
        node_id, depth = frontier.popleft()
        if depth >= max_hops:
            continue
        for neighbor in sorted(
            store.neighbors(node_id, edge_types=types, direction=direction),
            key=lambda node: node.id,
        ):
            nid = neighbor.id
            if nid in visited:
                continue
            visited.add(nid)
            frontier.append((nid, depth + 1))

    return visited


def dependents(store: PropertyGraphStore, start_id: str, max_hops: int = 4) -> set[str]:
    """Nodes that depend on `start_id`, directly or transitively, plus itself."""
    return blast_radius(
        store,
        start_id,
        max_hops=max_hops,
        edge_types=set(DEPENDENCY_EDGE_TYPES),
        direction="in",
    )


def shortest_path(
    store: PropertyGraphStore,
    source_id: str,
    target_id: str,
    edge_types: set[EdgeType] | None = None,
) -> list[str] | None:
    if source_id == target_id:
        if store.get_node(source_id) is None:
            return None
        return [source_id]

    types = _edge_types(edge_types)
    if store.get_node(source_id) is None or store.get_node(target_id) is None:
        return None

    parent: dict[str, str | None] = {source_id: None}
    queue: deque[str] = deque([source_id])

    while queue:
        node_id = queue.popleft()
        for neighbor in sorted(
            store.neighbors(node_id, edge_types=types, direction="out"),
            key=lambda node: node.id,
        ):
            nid = neighbor.id
            if nid in parent:
                continue
            parent[nid] = node_id
            if nid == target_id:
                path: list[str] = []
                cur: str | None = target_id
                while cur is not None:
                    path.append(cur)
                    cur = parent[cur]
                path.reverse()
                return path
            queue.append(nid)

    return None


def reachable(
    store: PropertyGraphStore,
    source_id: str,
    target_id: str,
    max_hops: int = 4,
    edge_types: set[EdgeType] | None = None,
) -> bool:
    if source_id == target_id:
        return store.get_node(source_id) is not None
    radius = blast_radius(store, source_id, max_hops=max_hops, edge_types=edge_types)
    return target_id in radius


def dependencies(store: PropertyGraphStore, start_id: str, max_hops: int = 4) -> set[str]:
    """Nodes that `start_id` depends on, directly or transitively, plus itself."""
    return blast_radius(
        store,
        start_id,
        max_hops=max_hops,
        edge_types=set(DEPENDENCY_EDGE_TYPES),
        direction="out",
    )
