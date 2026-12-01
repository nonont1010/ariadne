## Task 5 remediation (Important findings)

**Status:** Complete

### Changes

1. **`reconcile_drift` node label validation**
   - `actual_uri` must resolve to a `CloudResource`; `declared_uri` must be `IaCModule` or `CloudResource`.
   - Raises `ValueError` with a descriptive message when labels are wrong.
   - Negative tests: `test_reconcile_drift_rejects_non_cloud_resource_actual`, `test_reconcile_drift_rejects_invalid_declared_label`.

2. **Provenance on drift edges**
   - Happy-path drift tests assert `edge.provenance ==` the supplied `Provenance` instance.

3. **`PropertyGraphStore.remove_edge`**
   - Public `remove_edge(edge_id: str) -> None`; raises `KeyError` if the edge id is absent.
   - Drift reconciliation clears `DRIFTED_FROM` via `remove_edge(_drift_edge_id(...))` instead of touching `_g` / `_EDGE_ATTR`.
   - Store tests: `test_remove_edge_by_id`, `test_remove_edge_raises_when_missing`.

### Tests

```
uv run pytest tests/test_drift.py tests/test_graph_store.py -v
# 16 passed
```

### Commit

- `e70bdb7` — fix: harden drift reconciliation and expose graph edge removal