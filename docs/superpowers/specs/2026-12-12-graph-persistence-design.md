# Graph persistence

**Goal:** `ingest --db` followed by `blast-radius --db` / `drift --db` works on real input.

- `ariadne.graph.persistence.open_graph(db)` loads the graph from SQLite, yields a
  `PropertyGraphStore`, and writes it back in one transaction (nothing is written on error).
- Tables `graph_nodes` and `graph_edges` hold each model as JSON, in the same file as the
  bitemporal snapshots.
- A write lock is held from load to save, so concurrent ingests do not lose each other's data.
- `ingest` merges: nodes and edges are upserted by id, and counts are for the whole graph.
- `drift` and `blast-radius` take exactly one of `--db` or `--demo`.

**Limits**
- Merge only: a resource removed from a later plan stays in the graph.
- Module URIs derive from the plan's path, so the same plan at a new path adds a module node.
- Every command loads and rewrites the whole graph; fine at current sizes.
