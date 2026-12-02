# 03 — Ingesting artifacts

[← Back to Project README](../../README.md) · [Manual index](README.md)

![Ingest workflow](../assets/examples/ingest-workflow.svg)

## Terraform plans

```bash
uv run ariadne ingest terraform path/to/plan.json
```

- Emits `IaCModule` + `CloudResource` + `PROVISIONS`
- Resource identity includes Terraform `address` (module-safe)
- Skips `mode != "managed"`

## CodePipeline definitions

```bash
uv run ariadne ingest codepipeline path/to/pipeline.json
```

Emits `Pipeline`, one `PipelineStage` per stage, and an `IAMPrincipal` for `roleArn`. Pipeline properties include `execution_role_arn` and `role_principal_id`.

## Optional snapshot DB

```bash
uv run ariadne ingest terraform plan.json --db ./snapshots.db
```

Stores each node's `properties` under its `canonical_uri`.
