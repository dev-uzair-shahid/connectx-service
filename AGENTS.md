# AGENTS.md: connectx-service

FastAPI AI service of **ConnectX** (task prefix `CX`). Follow the global skills `engineering-standards` (AI section), `git-guardian`, `quality-gate` and `multi-repo-orchestrator`.

- Product context: `../AGENTS.md`. Contract: `../engineering-docs/contracts/ai-service.openapi.yaml`.
- Port 8010. Use `uv` for everything (`uv add`, `uv run`). Python 3.12 (pinned in `.python-version`).
- Routes → services → providers. Prompts are versioned files. LLM output is always parsed into Pydantic models.
- Tests must use `FakeProvider`. Never call paid APIs in tests.
- Before committing: `uv run ruff check . && uv run ruff format --check . && uv run mypy app && uv run pytest`.
