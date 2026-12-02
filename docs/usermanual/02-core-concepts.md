# 02 — Core concepts

[← Back to Project README](../../README.md) · [Manual index](README.md)

## Canonical URIs

`mint_uri("aws", "123456789012", "rds", "prod")` → `urn:ecaskp:aws:123456789012:rds:prod`. Empty kind/parts are rejected. `GraphNode.canonical_uri` must match `^urn:ecaskp:[^:]+:.+$`.

## Provenance

Every node and edge carries `Provenance(source_artifact, parser_version, ingested_at, confidence_score)`.

## Property graph

`PropertyGraphStore` stores typed nodes/edges, looks up by URI, filters neighbors by edge type, and rejects URI collisions or edges with missing endpoints.

## Bitemporal snapshots

`BitemporalDocumentStore.put/get_at/history` reconstruct configuration as of a valid-time instant, choosing the latest transaction time.

## LLM mode

`DEFAULT_LLM_MODE = LLMMode.DISABLED`. Phase 1 never calls an external model.
