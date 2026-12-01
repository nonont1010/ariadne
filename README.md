# Ariadne

Enterprise Configuration, Architecture & Security Knowledge Platform (ECASKP) — Phase 1 deterministic core.

Python 3.12+ package providing canonical URI minting, labeled property graph schema, and provenance models. LLM integration is disabled by default (`LLMMode.DISABLED`).

## Development

```bash
uv sync --extra dev
uv run pytest -v
```