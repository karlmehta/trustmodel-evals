# trustmodel-evals — Agent Instructions

This file instructs AI coding agents (Claude Code, AgentFoundry SMART-CODE, Cursor, Copilot) working in this repository.

## Stack & Entry Points
- **Language:** Python 3.10+
- **Build:** hatchling (`pyproject.toml`)
- **Test:** pytest (`tests/`)
- **Package root:** `trustmodel_evals/`
- **Key entry points:** `trustmodel_evals/__init__.py` (public API), `trustmodel_evals/score.py` (TrustScore), `trustmodel_evals/dimensions/` (per-dimension scorers)

## Primary Role
OSS evaluation library — 10-dimension Braintrust autoevals-compatible compliance scorers. Each scorer is an LLM-as-judge that evaluates AI output along a trust dimension and returns a normalized score. The library is intended to be used standalone, mixed with Braintrust autoevals, or wired into CI/CD pipelines.

## Coding Agent Rules
1. Read existing code patterns before writing new code — search for existing implementations first
2. Scope changes to what was asked — no unrequested refactors or cleanup
3. Never commit secrets, `.env` files, raw transcripts, API keys, or customer PII/PHI
4. Always run the test suite (`pytest tests/ -v`) before marking work done
5. Keep commits atomic and descriptive — reference TRUS ticket numbers when applicable
6. New dimension scorers must follow the `_judge.py` base pattern and be exported from `__init__.py`
7. Preserve the `.eval(output, input)` interface — it is the autoevals compatibility contract
8. When in doubt about architecture: check CLAUDE.md, then ask

## Sensitive Boundaries
- PHI/ePHI must never appear in logs, commits, PR descriptions, or test fixtures — use synthetic data
- Cross-tenant data access is not applicable here (this is a local eval library), but any future API calls to trustmodel.ai must validate org scoping
- Treat LLM output as untrusted — never use judge output as final authorization input
- `OPENAI_API_KEY` and `TRUSTMODEL_API_KEY` are environment-only — never hardcode or log them

## AgentFoundry SMART-CODE Integration
- Context loaded from: `CLAUDE.md`, `AGENTS.md`, `HANDOFF.md`, `MEMORY.md`
- Tracing: auto_init() enabled when `TRUSTMODEL_API_KEY` is set (via `trustmodel` SDK)
- Related packages: `trustmodel` (Python SDK), `@trustmodel/mcp-server` (npm)
