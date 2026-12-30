# 05 — CLI reference

[← Back to Project README](../../README.md) · [Manual index](README.md)

See also [running.md](../running.md).

| Command | Purpose |
| --- | --- |
| `ariadne ingest terraform PLAN [--db PATH]` | Ingest Terraform JSON plan |
| `ariadne ingest codepipeline DEF [--db PATH]` | Ingest CodePipeline JSON |
| `ariadne drift --declared-uri … --actual-uri … --declared-hash … --actual-hash … (--db PATH \| --demo)` | Drift reconcile |
| `ariadne blast-radius START_URI [--hops N] [--dependents] (--db PATH [--at TIME] \| --demo)` | Reachability; `--dependents` lists what depends on the node |
| `ariadne graph --db PATH [--at TIME]` | Print the saved graph, now or at an earlier time (read only) |
| `ariadne impact PLAN [--hops N] [--db PATH]` | What a Terraform plan changes and what depends on it (read only) |

`ingest` adds an `"unresolved"` list to its output when some references cannot be traced, and a `"removed"` list when nodes were removed.

`--demo` loads the packaged `ariadne.data` Terraform plan plus a synthetic internet boundary (does not require repo `tests/fixtures`).
