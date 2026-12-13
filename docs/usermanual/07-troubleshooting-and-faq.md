# 07 — Troubleshooting & FAQ

[← Back to Project README](../../README.md) · [Manual index](README.md)

## Common errors

| Symptom | Cause | Remedy |
| --- | --- | --- |
| `ModuleNotFoundError: ariadne` | Env not synced | `uv sync --extra dev` |
| `unknown start URI` or `missing … node` | URI is not in the graph | Check the URI, and that you passed the `--db` file you ingested into (or `--demo`) |
| `ValueError` on URI | Empty kind/parts or invalid `canonical_uri` | Follow `urn:ecaskp:<kind>:<opaque…>` |
| `FileNotFoundError` on ingest | Bad path | Pass an existing plan/pipeline JSON file |
| Perf test flaky | Slow host | Set `ARIADNE_SKIP_PERF=1` |

## FAQ

**Does Phase 1 call an LLM?** No. `DEFAULT_LLM_MODE` is `DISABLED`.

**Does `--demo` need the git checkout?** No. The Terraform plan is packaged under `ariadne.data`.

**Where is LeanIX?** Phase 2 — see the SRS roadmap in `spec/`.
