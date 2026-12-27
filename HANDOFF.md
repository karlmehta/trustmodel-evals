# trustmodel-evals — Handoff & Status

**Last updated:** 2026-12-26
**Branch:** main @ 1048c53e4084372922566a7f236b30a984392394

## Current Status
Initial release v0.1.0 is published to PyPI (`pip install trustmodel-evals`). The library ships all 10 trust dimension scorers (Safety, Fairness, Accuracy, Privacy, Transparency, Robustness, Accountability, Explainability, Compliance, Reliability), the aggregate `TrustScore` with domain presets (lending, healthcare, hiring, customer_support), multi-judge consensus support (`n_judges`), compliance framework presets (FCRA, HIPAA, ECOA, NYC LL144, EU AI Act, NIST AI RMF), and Braintrust autoevals compatibility.

## Open Work
- Open PRs: 0
- Check live: `gh pr list --repo karlmehta/trustmodel-evals`
- Check issues: `gh issue list --repo karlmehta/trustmodel-evals --state open`

## Known Issues
- Scorers require `OPENAI_API_KEY` — no offline/mock mode yet for CI without an API key
- No async `.aeval()` interface yet (synchronous only)
- `n_judges` multi-judge mode is defined in the API but verify implementation completeness in `_judge.py`

## Deployment
This is a PyPI library — deployment = publishing a new version:
1. Bump version in `pyproject.toml`
2. `hatch build` — produces `dist/trustmodel_evals-X.Y.Z.tar.gz` and `.whl`
3. `twine upload dist/*` — requires PyPI credentials (env: `TWINE_USERNAME`, `TWINE_PASSWORD` or `TWINE_API_TOKEN`)
4. Tag the release: `git tag vX.Y.Z && git push origin vX.Y.Z`

## Next Steps
- Add async `.aeval()` support for use in async pipelines
- Add an offline/mock judge mode for CI environments without an OpenAI key
- Publish to Braintrust's registry / example notebooks showing autoevals interop
- Wire `TRUSTMODEL_API_KEY` auto-publish path so eval results flow to trustmodel.ai badge endpoint
- Expand compliance frameworks: add SOC 2, ISO 42001, OWASP LLM Top 10 presets to the `Compliance` scorer
- Add `pytest` fixtures and parametrize tests across all 10 dimensions

## Environment Variables Required
```
OPENAI_API_KEY          # Required for all LLM-as-judge scorers
TRUSTMODEL_API_KEY      # Optional — enables auto_init() tracing to TrustModel platform
TWINE_API_TOKEN         # Required only for PyPI publishing
```
