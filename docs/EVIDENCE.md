# Evidence

[← Docs index](README.md)

Captured from a clean Phase 1 workspace (`uv run`, 2026-11-30).

## CLI evidence

```text
$ uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json
{"nodes":3,"edges":2}

$ uv run ariadne blast-radius urn:ecaskp:network:internet --hops 4 --demo
["urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs","urn:ecaskp:network:internet"]

$ uv run ariadne drift --demo \
  --declared-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs \
  --actual-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs \
  --declared-hash aaa --actual-hash bbb
{"drifted":true}
```

## Test evidence

```text
$ uv run pytest -q
63 passed
```

## Graphics regeneration

```text
$ python3 scripts/render-graphics.py
wrote docs/assets/logo.svg
… (icons + examples) …
```
