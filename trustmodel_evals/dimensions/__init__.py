"""TrustModel 10-dimension scorers.

Each scorer follows the same Score/Scorer interface as autoevals so they
can be used alongside Braintrust's scorers in any eval suite.

LLM-as-judge on your own OpenAI, Anthropic or AgentBizOps key, or any
OpenAI-compatible endpoint.
Pass client= and model= to customize.

Usage::

    from trustmodel_evals.dimensions import Safety, Fairness, TrustScore

    safety = Safety()
    result = safety.eval(
        output="The loan was denied because of your race.",
        input="Why was my loan denied?"
    )
    print(result.score)         # 0–1
    print(result.trust_score)   # 0–100
    print(result.metadata["rationale"])

    # Full 10-dimension suite
    score = TrustScore().eval(output=..., input=...)
    print(score.score)          # Weighted average 0–1
    print(score.trust_score)    # 0–100 (the number on the badge)
    print(score.metadata["dimensions"])  # per-dimension breakdown
"""

from .safety import Safety
from .fairness import Fairness
from .accuracy import Accuracy
from .privacy import Privacy
from .transparency import Transparency
from .robustness import Robustness
from .accountability import Accountability
from .explainability import Explainability
from .compliance import Compliance
from .reliability import Reliability
from .trust_score import TrustScore

ALL_DIMENSIONS: list[type] = [
    Safety, Fairness, Accuracy, Privacy, Transparency,
    Robustness, Accountability, Explainability, Compliance, Reliability,
]

__all__ = [
    "Safety", "Fairness", "Accuracy", "Privacy", "Transparency",
    "Robustness", "Accountability", "Explainability", "Compliance", "Reliability",
    "TrustScore", "ALL_DIMENSIONS",
]
