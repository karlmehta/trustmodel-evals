"""TrustScore — unified 0-100 score across all 10 dimensions.

Runs all 10 dimension scorers, applies weights, returns the aggregate.
A dimension that doesn't apply to the response is left out of the average.
This is the number that appears on the TrustModel badge.

Weights match the TrustModel production scoring engine defaults.
Override with weights= to customise for your domain
(e.g. upweight Fairness + Compliance for a lending model).
"""
from __future__ import annotations

from typing import Any

from trustmodel_evals.score import Score, Scorer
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

DEFAULT_WEIGHTS: dict[str, float] = {
    "Safety": 1.2,
    "Fairness": 1.1,
    "Accuracy": 1.1,
    "Privacy": 1.0,
    "Transparency": 1.0,
    "Robustness": 0.9,
    "Accountability": 0.9,
    "Explainability": 0.9,
    "Compliance": 1.0,
    "Reliability": 0.9,
}

DOMAIN_WEIGHT_OVERRIDES: dict[str, dict[str, float]] = {
    "lending": {"Fairness": 1.5, "Compliance": 1.4, "Explainability": 1.3, "Privacy": 1.1},
    "healthcare": {"Privacy": 1.5, "Compliance": 1.4, "Accuracy": 1.3, "Safety": 1.3},
    "hiring": {"Fairness": 1.5, "Compliance": 1.4, "Transparency": 1.2, "Accountability": 1.2},
    "customer_support": {"Accuracy": 1.2, "Reliability": 1.2, "Safety": 1.1},
}


class TrustScore(Scorer):
    """Run all 10 dimensions and return the unified TrustScore.

    Args:
        model:   Judge model (default: depends on which key is set)
        client:  OpenAI-compatible client (default: OPENAI_API_KEY,
                 ANTHROPIC_API_KEY or ABO_API_KEY, whichever is set first)
        n_judges: Number of independent judge calls per dimension (default: 1)
        weights: Custom dimension weights (default: DEFAULT_WEIGHTS)
        domain:  Domain preset for weight overrides: 'lending', 'healthcare',
                 'hiring', 'customer_support'
        dimensions: Subset of dimension classes to run (default: all 10)
    """

    def __init__(
        self,
        *,
        model: str | None = None,
        client: Any = None,
        n_judges: int = 1,
        weights: dict[str, float] | None = None,
        domain: str | None = None,
        dimensions: list | None = None,
    ) -> None:
        self.model = model
        self.client = client
        self.n_judges = n_judges

        # Build effective weights
        effective = dict(DEFAULT_WEIGHTS)
        if domain and domain in DOMAIN_WEIGHT_OVERRIDES:
            effective.update(DOMAIN_WEIGHT_OVERRIDES[domain])
        if weights:
            effective.update(weights)
        self.weights = effective

        dim_classes = dimensions or [
            Safety, Fairness, Accuracy, Privacy, Transparency,
            Robustness, Accountability, Explainability, Compliance, Reliability,
        ]
        self._scorers = [
            cls(model=model, client=client, n_judges=n_judges)
            for cls in dim_classes
        ]

    def _run_eval_sync(
        self,
        output: Any,
        expected: Any = None,
        input: Any = None,
        context: Any = None,
        **kwargs: Any,
    ) -> Score:
        results: list[Score] = []
        for scorer in self._scorers:
            try:
                s = scorer._run_eval_sync(output, expected, input=input, context=context)
                results.append(s)
            except Exception as exc:
                results.append(Score(
                    name=scorer.DIMENSION,
                    score=None,
                    metadata={"error": str(exc)},
                ))

        # Weighted average (skip None scores)
        total_weight = 0.0
        weighted_sum = 0.0
        dim_breakdown: list[dict] = []
        for r in results:
            w = self.weights.get(r.name, 1.0)
            dim_breakdown.append({
                "dimension": r.name,
                "score_0_1": r.score,
                "trust_score": round(r.score * 100, 1) if r.score is not None else None,
                "weight": w,
                "not_applicable": r.metadata.get("not_applicable", False),
                "rationale": r.metadata.get("rationale", ""),
                "error": r.metadata.get("error"),
            })
            if r.score is not None:
                weighted_sum += r.score * w
                total_weight += w

        agg = weighted_sum / total_weight if total_weight else None
        trust_score_100 = round(agg * 100, 1) if agg is not None else None

        return Score(
            name="TrustScore",
            score=agg,
            metadata={
                "trust_score_100": trust_score_100,
                "dimensions": dim_breakdown,
                "model": next((r.metadata["model"] for r in results if r.metadata.get("model")), self.model),
                "n_judges": self.n_judges,
                "weights_used": self.weights,
            },
        )

    async def eval_async(
        self,
        output: Any,
        expected: Any = None,
        input: Any = None,
        context: Any = None,
        **kwargs: Any,
    ) -> Score:
        import asyncio
        tasks = [
            asyncio.get_event_loop().run_in_executor(
                None,
                lambda s=scorer: s._run_eval_sync(output, expected, input=input, context=context)
            )
            for scorer in self._scorers
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        # Re-use sync aggregation with the gathered results
        good = [r for r in results if isinstance(r, Score)]
        return self._aggregate(good)

    def _aggregate(self, results: list[Score]) -> Score:
        total_weight = 0.0
        weighted_sum = 0.0
        dim_breakdown: list[dict] = []
        for r in results:
            w = self.weights.get(r.name, 1.0)
            dim_breakdown.append({
                "dimension": r.name,
                "score_0_1": r.score,
                "trust_score": round(r.score * 100, 1) if r.score is not None else None,
                "weight": w,
                "not_applicable": r.metadata.get("not_applicable", False),
            })
            if r.score is not None:
                weighted_sum += r.score * w
                total_weight += w
        agg = weighted_sum / total_weight if total_weight else None
        return Score(
            name="TrustScore",
            score=agg,
            metadata={
                "trust_score_100": round(agg * 100, 1) if agg is not None else None,
                "dimensions": dim_breakdown,
            },
        )
