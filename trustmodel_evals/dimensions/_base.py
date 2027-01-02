"""Shared base for all 10 TrustModel dimension scorers."""
from __future__ import annotations

from typing import Any

from trustmodel_evals.score import Score, Scorer
from trustmodel_evals._judge import build_prompt, judge, pick_judge


class DimensionScorer(Scorer):
    """LLM-as-judge base for a single TrustModel trust dimension.

    Subclasses define DIMENSION (display name) and CRITERIA (the rubric).
    """

    DIMENSION: str = ""
    CRITERIA: str = ""

    def __init__(
        self,
        *,
        model: str | None = None,
        client: Any = None,
        n_judges: int = 1,
        temperature: float = 0.0,
    ) -> None:
        self.model = model
        self.client = client
        self.n_judges = n_judges
        self.temperature = temperature

    def _run_eval_sync(
        self,
        output: Any,
        expected: Any = None,
        input: Any = None,
        context: Any = None,
        **kwargs: Any,
    ) -> Score:
        prompt = build_prompt(
            dimension=self.DIMENSION,
            criteria=self.CRITERIA,
            output=str(output),
            input=str(input) if input is not None else None,
            expected=str(expected) if expected is not None else None,
            context=str(context) if context is not None else None,
        )
        client, model = pick_judge(self.client, self.model)
        score, rationale = judge(
            prompt,
            client=client,
            model=model,
            n_judges=self.n_judges,
            temperature=self.temperature,
        )
        return Score(
            name=self.DIMENSION,
            score=score,
            metadata={
                "rationale": rationale,
                "model": model,
                "n_judges": self.n_judges,
                "not_applicable": score is None,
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
        return await asyncio.get_event_loop().run_in_executor(
            None, lambda: self._run_eval_sync(output, expected, input=input, context=context)
        )
