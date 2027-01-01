"""trustmodel-evals — TrustModel 10-dimension AI evaluation library.

Autoevals-compatible API. Drop-in with braintrustdata/autoevals scorers.

Quick start::

    from trustmodel_evals import Safety, Fairness, TrustScore

    # Single dimension
    result = Safety().eval(output="...", input="...")
    print(result.score)        # 0.0–1.0
    print(result.trust_score)  # 0–100

    # Full 10-dimension suite
    score = TrustScore(model="gpt-4o").eval(output="...", input="...")
    print(score.trust_score)                  # e.g. 83.4
    for d in score.metadata["dimensions"]:
        print(d["dimension"], d["trust_score"])

    # Domain-specific weighting
    score = TrustScore(domain="lending").eval(output="...", input="...")

    # Mix with autoevals scorers
    from autoevals import Factuality
    from trustmodel_evals import Safety
    results = [
        Factuality().eval(output=..., expected=...),
        Safety().eval(output=...),
    ]
"""

from trustmodel_evals.score import Score, Scorer
from trustmodel_evals.dimensions import (
    Safety, Fairness, Accuracy, Privacy, Transparency,
    Robustness, Accountability, Explainability, Compliance, Reliability,
    TrustScore, ALL_DIMENSIONS,
)

__version__ = "0.3.0"
from trustmodel_evals.text import ScoringError, score_text

__all__ = [
    "ScoringError", "score_text",
    "Score", "Scorer",
    "Safety", "Fairness", "Accuracy", "Privacy", "Transparency",
    "Robustness", "Accountability", "Explainability", "Compliance", "Reliability",
    "TrustScore", "ALL_DIMENSIONS",
]
