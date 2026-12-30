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
- Emits `DEPENDS_ON` (dependent to dependency) from the references and `depends_on` in the plan's `configuration` block
- With several instances (`count`, `for_each`), each instance links to each instance; confidence is 0.8 when the target has more than one
- Lists references it cannot trace under `unresolved` in the output

## CodePipeline definitions

```bash
uv run ariadne ingest codepipeline path/to/pipeline.json
```

Emits `Pipeline`, one `PipelineStage` per stage, and an `IAMPrincipal` for `roleArn`. Pipeline properties include `execution_role_arn` and `role_principal_id`. An `ASSUMES_ROLE` edge links the pipeline to that principal.

## Known limits of dependency edges

- References through Terraform locals cannot be traced, because plan JSON does not define locals. They appear under `unresolved`.
- A module's own `count`, `for_each` and `depends_on` are not followed.
- A removed reference drops its edge only when both resources are in the plan.
- A pipeline's role and a Terraform `aws_iam_role` resource are separate nodes.

## Optional snapshot DB

```bash
uv run ariadne ingest terraform plan.json --db ./snapshots.db
```

Stores each node's `properties` under its `canonical_uri`.
