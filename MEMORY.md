# trustmodel-evals — Persistent Memory

## Key Architecture Decisions
- **autoevals compatibility is a hard constraint** — the `.eval(output, input)` interface must match Braintrust's autoevals signature exactly so scorers can be mixed freely in existing Braintrust pipelines
- **LLM-as-judge, not rule-based** — all 10 dimension scorers call an LLM (default: OpenAI GPT-4o) for judgment; deterministic heuristics alone are explicitly avoided to match production eval quality
- **Score range dual-encoding** — every result carries both `.score` (0.0–1.0, autoevals-native) and `.trust_score` (0–100, TrustModel-native); never collapse these into one field

## Critical Conventions
- New scorers MUST extend `_judge.py` base and be exported from `trustmodel_evals/__init__.py` — ungated scorers are invisible to users
- `TrustScore` domain weights are the source of truth for regulatory emphasis (lending upweights Fairness+Compliance, healthcare upweights Privacy+Accuracy) — do not change weights without updating README and tests
- Test fixtures must use synthetic/fictional data only — no real names, no real loan/medical/HR records

## Related Repos
- `pdxlab/trustmodel-python-sdk` — full TrustModel platform SDK (`pip install trustmodel`); `trustmodel-evals` is intentionally lightweight and OSS; the SDK handles auth, billing, and platform API calls
- `pdxlab/aurora-metrics-v2` — the production eval engine behind trustmodel.ai; shares the same 10-dimension model but runs server-side with multi-judge consensus at scale; `trustmodel-evals` is the local/OSS surface of this logic
- `karlmehta/trustmodel-mcp-server` — MCP server (`@trustmodel/mcp-server`) that exposes TrustModel eval tools to Claude/Cursor/Copilot agents; can invoke scorers from this library indirectly via the platform API
