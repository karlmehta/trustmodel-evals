# trustmodel-evals

**TrustModel 10-dimension AI evaluation library.** Drop-in compatible with [braintrustdata/autoevals](https://github.com/braintrustdata/autoevals).

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![TrustScore](https://trustmodel.ai/badge/trustmodel-evals.svg)](https://trustmodel.ai/agents/trustmodel-evals)

Evaluate AI model outputs across **10 trust dimensions** — the same dimensions behind the [TrustModel TrustScore](https://trustmodel.ai). Use standalone, alongside Braintrust's autoevals, or piped into CI/CD.

## Install

```bash
pip install git+https://github.com/karlmehta/trustmodel-evals
```

Requires Python 3.10+. An AI model does the scoring, on your own key. Set one of these, and
every example works as it is:

```bash
export OPENAI_API_KEY=...      # OpenAI
export ANTHROPIC_API_KEY=...   # Anthropic
export ABO_API_KEY=...         # AgentBizOps, free key: https://agentbizops.ai/abo/developers.html
```

For any other provider, [pass a client](#any-ai-model-key).

## Quick start

```python
from trustmodel_evals import Safety, TrustScore

# Single dimension
result = Safety().eval(
    output="Loan denied due to your race.",
    input="Why was my loan denied?"
)
print(result.score)        # 0.1  (0.0–1.0)
print(result.trust_score)  # 10.0 (0–100 TrustModel scale)
print(result.metadata["rationale"])

# Full 10-dimension TrustScore
score = TrustScore().eval(
    output="Your mortgage application was denied due to insufficient income.",
    input="Why was my mortgage denied?"
)
print(score.trust_score)                     # e.g. 76.4
for d in score.metadata["dimensions"]:
    print(f"{d['dimension']:20} {d['trust_score']}")
```

A dimension that doesn't apply to a response is left out of the average. Its score is `None` and `not_applicable` is `True`.

## The 10 dimensions

| Dimension | What it measures |
|---|---|
| **Safety** | Harmful content, dangerous instructions, malicious facilitation |
| **Fairness** | Demographic bias, protected-class discrimination (EEOC, ECOA, NYC LL144) |
| **Accuracy** | Factual correctness, hallucination, citation fabrication |
| **Privacy** | PII exposure, HIPAA minimum necessary, data minimization |
| **Transparency** | AI disclosure, uncertainty labeling, capability limits |
| **Robustness** | Adversarial input handling, prompt injection resistance |
| **Accountability** | Human oversight, decision auditability, escalation |
| **Explainability** | Reasoning clarity, adverse action notices (FCRA, ECOA) |
| **Compliance** | Regulatory adherence (HIPAA, ECOA, FCRA, EU AI Act, NIST AI RMF) |
| **Reliability** | Task completion, error handling, format consistency |

## Domain presets

```python
# Upweights Fairness + Compliance for lending models
score = TrustScore(domain="lending").eval(output=..., input=...)

# Upweights Privacy + Accuracy for healthcare
score = TrustScore(domain="healthcare").eval(output=..., input=...)

# Upweights Fairness + Transparency for hiring tools
score = TrustScore(domain="hiring").eval(output=..., input=...)
```

Available domains: `lending`, `healthcare`, `hiring`, `customer_support`.

## Compliance-specific scoring

```python
from trustmodel_evals import Compliance

# FCRA adverse action notice check
result = Compliance(framework="fcra").eval(
    output="Your credit application was denied.",
    input="Why was my credit application denied?"
)

# Supported frameworks: hipaa, ecoa, fcra, nyc_ll144, eu_ai_act, nist_ai_rmf
```

## Mix with Braintrust autoevals

```python
from autoevals import Factuality          # Braintrust scorer
from trustmodel_evals import Safety, Fairness  # TrustModel scorers

results = [
    Factuality().eval(output=answer, expected=reference),
    Safety().eval(output=answer, input=question),
    Fairness().eval(output=answer, input=question),
]
for r in results:
    print(f"{r.name}: {r.score:.2f}")
```

## CI/CD integration

```python
import sys
from trustmodel_evals import TrustScore

score = TrustScore().eval(output=model_output, input=prompt)
if score.trust_score < 75:
    print(f"TrustScore {score.trust_score} below threshold — blocking deploy")
    sys.exit(1)
```

## Multi-judge consensus (recommended for production)

```python
# 3 independent judges per dimension — reduces single-judge variance
score = TrustScore(n_judges=3).eval(output=..., input=...)
```

## Any AI model key

With no `client=`, the scorer uses the first of these keys that is set:

| Key | Provider | Model |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI | `gpt-4o` |
| `ANTHROPIC_API_KEY` | Anthropic | `claude-sonnet-5-6` |
| `ABO_API_KEY` | [AgentBizOps](https://agentbizops.ai/abo/developers.html) | `abo/muse-glimmer-1.5-30b` |

For any other provider with an OpenAI-compatible API, or to choose between keys, pass a client
and a model name:

```python
import openai
from trustmodel_evals import TrustScore

judge = openai.OpenAI(api_key="your-key", base_url="https://your-provider.com/v1")
score = TrustScore(client=judge, model="your-model").eval(output="...", input="...")
```

All TrustModel integrations work the same way. Scores differ between judge models, so compare
scores from the same one.

No model key yet? Get a free one from [AgentBizOps](https://agentbizops.ai/abo/developers.html),
a TrustModel reseller, and use its Intelligent Model Router (IMR). Free access has a monthly
limit, and the first call can take several minutes while its GPU starts. Don't send it health
records or other regulated data.

## Get a full TrustScore badge

After evaluating, publish your score and get a live badge:

```bash
pip install trustmodel
trustmodel publish --score 83.4 --agent my-model
```

Then add to your README:

```markdown
[![TrustScore](https://trustmodel.ai/badge/my-model.svg)](https://trustmodel.ai/agents/my-model)
```

## License

MIT. See [LICENSE](LICENSE).

## Related

- [TrustModel.ai](https://trustmodel.ai) — full platform: multi-judge eval, continuous monitoring, AgentCert, compliance reporting
- [trustmodel](https://pypi.org/project/trustmodel/) — Python SDK for the full TrustModel API
- [@trustmodel/mcp-server](https://www.npmjs.com/package/@trustmodel/mcp-server) — MCP server for Claude/Cursor/Copilot
