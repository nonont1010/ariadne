from __future__ import annotations

import networkx as nx

from ariadne.schema import EdgeType, GraphEdge, GraphNode

_NODE_ATTR = "graph_node"
_EDGE_ATTR = "graph_edge"


class PropertyGraphStore:
    def __init__(self) -> None:
        self._g: nx.MultiDiGraph = nx.MultiDiGraph()
        self._uri_to_node_id: dict[str, str] = {}

    def upsert_node(self, node: GraphNode) -> None:
        existing = self.get_node(node.id)
        prev_uri_owner = self._uri_to_node_id.get(node.canonical_uri)
        if prev_uri_owner is not None and prev_uri_owner != node.id:
            raise ValueError(
                f"canonical_uri {node.canonical_uri!r} already owned by node "
                f"{prev_uri_owner!r}"
            )
        if existing is not None and existing.canonical_uri != node.canonical_uri:
            self._uri_to_node_id.pop(existing.canonical_uri, None)

        self._g.add_node(node.id)
        self._g.nodes[node.id][_NODE_ATTR] = node
        self._uri_to_node_id[node.canonical_uri] = node.id

    def upsert_edge(self, edge: GraphEdge) -> None:
        if self.get_node(edge.source_id) is None:
            raise KeyError(f"missing source node: {edge.source_id!r}")
        if self.get_node(edge.target_id) is None:
            raise KeyError(f"missing target node: {edge.target_id!r}")

        for u, v, key in list(self._g.edges(keys=True)):
            if key == edge.id:
                self._g.remove_edge(u, v, key)
                break

        self._g.add_edge(edge.source_id, edge.target_id, key=edge.id)
        self._g.edges[edge.source_id, edge.target_id, edge.id][_EDGE_ATTR] = edge

    def get_node(self, node_id: str) -> GraphNode | None:
        if node_id not in self._g:
            return None
        return self._g.nodes[node_id].get(_NODE_ATTR)

    def get_node_by_uri(self, canonical_uri: str) -> GraphNode | None:
        node_id = self._uri_to_node_id.get(canonical_uri)
        if node_id is None:
            return None
        return self.get_node(node_id)

    def neighbors(
        self,
        node_id: str,
        edge_types: set[EdgeType] | None = None,
        direction: str = "out",
    ) -> list[GraphNode]:
        if node_id not in self._g:
            return []

        neighbor_ids: list[str] = []
        seen: set[str] = set()

        def accept_edge(edge_data: dict) -> bool:
            edge: GraphEdge | None = edge_data.get(_EDGE_ATTR)
            if edge is None:
                return False
            if edge_types is not None and edge.type not in edge_types:
                return False
            return True

        if direction in ("out", "both"):
            for _, target, edge_data in self._g.out_edges(node_id, data=True, keys=False):
                if not accept_edge(edge_data):
                    continue
                if target not in seen:
                    seen.add(target)
                    neighbor_ids.append(target)

        if direction in ("in", "both"):
            for source, _, edge_data in self._g.in_edges(node_id, data=True, keys=False):
                if not accept_edge(edge_data):
                    continue
                if source not in seen:
                    seen.add(source)
                    neighbor_ids.append(source)

        result: list[GraphNode] = []
        for nid in neighbor_ids:
            node = self.get_node(nid)
            if node is not None:
                result.append(node)
        return result

    def subgraph(self, node_ids: set[str]) -> PropertyGraphStore:
        sub = PropertyGraphStore()
        for node_id in node_ids:
            node = self.get_node(node_id)
            if node is not None:
                sub.upsert_node(node)

        for source, target, key in self._g.edges(keys=True):
            if source not in node_ids or target not in node_ids:
                continue
            edge_data = self._g.edges[source, target, key]
            edge = edge_data.get(_EDGE_ATTR)
            if edge is not None:
                sub.upsert_edge(edge)

        return sub

    def nodes(self) -> list[GraphNode]:
        return [data[_NODE_ATTR] for _, data in self._g.nodes(data=True)]

    def edges(self) -> list[GraphEdge]:
        return [data[_EDGE_ATTR] for _, _, data in self._g.edges(data=True)]

    def node_count(self) -> int:
        return self._g.number_of_nodes()

    def edge_count(self) -> int:
        return self._g.number_of_edges()

    def remove_node(self, node_id: str) -> None:
        """Remove a node and every edge attached to it."""
        node = self.get_node(node_id)
        if node is None:
            raise KeyError(f"missing node: {node_id!r}")
        self._uri_to_node_id.pop(node.canonical_uri, None)
        self._g.remove_node(node_id)

    def remove_edge(self, edge_id: str) -> None:
        for u, v, key in list(self._g.edges(keys=True)):
            if key == edge_id:
                self._g.remove_edge(u, v, key)
                return
        raise KeyError(f"missing edge: {edge_id!r}")

    def remove_edges_between(
        self, source_id: str, target_id: str, edge_type: EdgeType
    ) -> int:
        removed = 0
        for u, v, key in list(self._g.edges(keys=True)):
            if u != source_id or v != target_id:
                continue
            edge_data = self._g.edges[u, v, key]
            edge: GraphEdge | None = edge_data.get(_EDGE_ATTR)
            if edge is None or edge.type != edge_type:
                continue
            self._g.remove_edge(u, v, key)
            removed += 1
        return removed