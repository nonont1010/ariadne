# 04 — Drift & pathfinding

[← Back to Project README](../../README.md) · [Manual index](README.md)

## Drift

`reconcile_drift` requires the actual node to be a `CloudResource` and the declared node to be an `IaCModule` or `CloudResource`. Unequal hashes upsert `DRIFTED_FROM`; equal hashes remove all `DRIFTED_FROM` edges between the pair.

```bash
uv run ariadne drift --demo \
  --declared-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs \
  --actual-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs \
  --declared-hash aaa --actual-hash bbb
```

## Blast radius

![Blast-radius](../assets/examples/blast-radius-workflow.svg)

Outbound BFS up to `--hops` (default 4) along deploy/network/IAM edge types. Neighbor expansion is sorted by node id for deterministic paths.

```bash
uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo
```
