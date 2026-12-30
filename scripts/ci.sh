#!/usr/bin/env bash
# Local CI: run before pushing. No hosted CI minutes used.
set -euo pipefail
cd "$(dirname "$0")/.."

uv sync --locked --extra dev
uv run pytest -q

out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
uv build --quiet --out-dir "$out"

db="$out/smoke.sqlite"
uv run ariadne ingest terraform tests/fixtures/terraform_plan_s3.json --db "$db"
uv run ariadne drift --db "$db" \
  --declared-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs \
  --actual-uri urn:ecaskp:aws:123456789012:aws_s3_bucket:aws_s3_bucket.logs \
  --declared-hash a --actual-hash b
uv run ariadne impact tests/fixtures/terraform_plan_changes.json --db "$db" >/dev/null
uv run ariadne graph --db "$db" --at 2100-01-01 >/dev/null
echo "local CI passed"
