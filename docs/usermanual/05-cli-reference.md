# 05 — CLI reference

[← Back to Project README](../../README.md) · [Manual index](README.md)

See also [running.md](../running.md).

| Command | Purpose |
| --- | --- |
| `ariadne ingest terraform PLAN [--db PATH]` | Ingest Terraform JSON plan |
| `ariadne ingest codepipeline DEF [--db PATH]` | Ingest CodePipeline JSON |
| `ariadne drift --declared-uri … --actual-uri … --declared-hash … --actual-hash … (--db PATH \| --demo)` | Drift reconcile |
| `ariadne blast-radius START_URI [--hops N] (--db PATH \| --demo)` | Reachability |

`--demo` loads the packaged `ariadne.data` Terraform plan plus a synthetic internet boundary (does not require repo `tests/fixtures`).
