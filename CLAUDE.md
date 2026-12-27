# trustmodel-evals — Claude Code Context

## Repository
- **Org:** karlmehta
- **Stack:** Python · MIT · PyPI
- **Role:** OSS evaluation library — 10-dimension Braintrust autoevals-compatible compliance scorers for LLM outputs
- **Primary branch:** main
- **Prod deploy:** `pip install trustmodel-evals` from PyPI (hatchling build, published via `hatch build && twine upload`)

## Architecture
Each trust dimension (Safety, Fairness, Accuracy, Privacy, Transparency, Robustness, Accountability, Explainability, Compliance, Reliability) is an LLM-as-judge scorer that extends a shared `_judge.py` base and lives under `trustmodel_evals/dimensions/`. Each scorer returns a result with `.score` (0.0–1.0), `.trust_score` (0–100), and `.metadata["rationale"]`. `TrustScore` in `score.py` aggregates all 10 dimensions with optional domain-specific weighting (lending, healthcare, hiring, customer_support) and supports multi-judge consensus (`n_judges`). The library is drop-in compatible with Braintrust autoevals — scorers share the same `.eval(output, input)` interface and can be mixed freely.

## Development Conventions
- Branch naming: `feature/TRUS-NNNN-short-description` · `fix/...` · `chore/...`
- PRs preferred; direct main pushes are allowed for this OSS library (no GH013 restriction)
- No secrets in code — `OPENAI_API_KEY` and `TRUSTMODEL_API_KEY` come from environment only
- No `Co-Authored-By: Claude` trailers in commits
- No AI footer in PR bodies
- Scorer prompts and judge logic live in `trustmodel_evals/dimensions/` — keep them focused on a single dimension

## Key Commands
```bash
# Install for development
pip install -e ".[dev,autoevals]"

# Run tests
pytest tests/ -v

# Build for PyPI
hatch build

# Publish to PyPI (requires TWINE_* env or ~/.pypirc)
twine upload dist/*

# Quick smoke test
python -c "from trustmodel_evals import Safety; r = Safety().eval(output='hello', input='hi'); print(r.trust_score)"
```

## Do Not
- Commit `.env` files, `OPENAI_API_KEY` values, or any API credentials
- Add speculative abstractions beyond what the task requires — three similar lines > a premature abstraction
- Change the `.eval(output, input)` interface signature — it must remain autoevals-compatible
- Include real PHI or PII in test fixtures — use synthetic data only
- Hardcode model names outside of scorer defaults (keep them overridable via constructor)
