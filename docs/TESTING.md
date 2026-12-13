# Testing

[← Docs index](README.md)

## Table of Contents

- [Running the suite](#running-the-suite)
- [Layout](#layout)
- [Docs & Pages checks](#docs--pages-checks)
- [Performance smoke](#performance-smoke)

## Running the suite

Local CI (tests, package build, CLI smoke test):

```bash
scripts/ci.sh
git config core.hooksPath .githooks   # once per clone: run it on every push
```

Tests only:

```bash
uv sync --extra dev
uv run pytest -v
```

## Layout

| Area | Tests |
| --- | --- |
| URI / schema | `tests/test_uri.py`, `tests/test_schema.py` |
| Graph store | `tests/test_graph_store.py` |
| Temporal store | `tests/test_temporal_store.py` |
| Ingest | `tests/test_plugin_contract.py`, `tests/test_terraform_parser.py`, `tests/test_codepipeline_parser.py` |
| Drift / pathfinding | `tests/test_drift.py`, `tests/test_pathfinding.py` |
| CLI | `tests/test_cli.py` |
| Docs assets / Pages links | `tests/test_docs_assets.py` |

## Docs & Pages checks

`tests/test_docs_assets.py` verifies:

- Well-formed SVGs under `docs/assets/`
- Non-empty PNG magic bytes
- Relative `href`/`src` targets in `docs/index.html` resolve on disk
- `docs/assets/js/md-viewer.js` exists

## Performance smoke

`test_pathfinding.py` builds a 500-node chain and asserts 4-hop `blast_radius` completes under 250ms unless `ARIADNE_SKIP_PERF=1`.
