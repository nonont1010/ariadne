# Purpose

[← Docs index](README.md) · [← Project README](../README.md)

## Table of Contents

- [Problem statement](#problem-statement)
- [Core tenets](#core-tenets)
- [Threat model (Phase 1)](#threat-model-phase-1)
- [Empirical provenance](#empirical-provenance)
- [Out of scope (Phases 2–4)](#out-of-scope-phases-24)

## Problem statement

Enterprise systems span source code, Infrastructure-as-Code, CI/CD pipelines, live cloud state, and governance catalogs. Operators need a **deterministic** place to track configuration, diagnose impact, and prioritize security work without requiring an LLM or an external ontology.

**Ariadne** is the Phase 1 core of ECASKP (Enterprise Configuration, Architecture & Security Knowledge Platform): a graph-backed engine that mints canonical URIs, ingests Terraform plans and AWS CodePipeline definitions, records bitemporal snapshots, reconciles drift, and computes blast-radius reachability.

## Core tenets

1. **Deterministic foundation, optional AI later.** Graph construction, drift, and pathfinding run with `LLMMode.DISABLED` by default (`NFR-SEC-01` air-gap safe).
2. **Standalone schema with federation readiness.** Phase 1 uses the internal Core Domain Schema and `urn:ecaskp:…` identifiers; LeanIX / ontology adapters are deferred.
3. **Provenance everywhere.** Nodes and edges carry `source_artifact`, `parser_version`, `ingested_at`, and `confidence_score`.
4. **Plugin extensibility.** Parsers implement a versioned `ParserPlugin` interface so new tools can be added without changing graph storage.

## Threat model (Phase 1)

| Concern | Phase 1 posture |
| --- | --- |
| Untrusted plan/pipeline JSON | Parsers treat input as data; no code execution; malformed JSON fails closed at CLI |
| Secret leakage to LLM | Default `DISABLED`; no outbound model calls in core |
| Split-brain SoR sync | Not implemented yet — no LeanIX write path |
| Graph integrity | Frozen pydantic models; URI validation; upsert rejects URI collisions and missing edge endpoints |

## Empirical provenance

Verified against the Phase 1 test suite and live CLI:

```text
$ uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json
{"nodes":3,"edges":2}

$ uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo
["urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs","urn:ecaskp:network:internet"]

$ uv run pytest -q
55 passed
```

## Out of scope (Phases 2–4)

LeanIX / ServiceNow federation, structural Pattern Library, OPA/Rego compliance engine, AST language parsers, live AWS Config/CloudTrail ingest, and GraphRAG / NL2Cypher are intentionally deferred.
