"""Core Score and Scorer primitives — autoevals-compatible.

Drop-in compatible with braintrustdata/autoevals: Score fields match,
Scorer ABC matches. Existing autoevals scorers can be mixed with
TrustModel dimension scorers in the same eval suite.
"""
from __future__ import annotations

import dataclasses
from abc import ABC, abstractmethod
from typing import Any


@dataclasses.dataclass
class Score:
    """Evaluation result. score is 0-1 (or None to skip).

    Fully compatible with braintrustdata/autoevals.Score.
    """
    name: str
    score: float | None = None
    metadata: dict[str, Any] = dataclasses.field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.score is not None and not (0.0 <= self.score <= 1.0):
            raise ValueError(f"score must be in [0, 1], got {self.score}")

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "score": self.score, "metadata": self.metadata}

    # Convenience: scale to TrustModel's 0-100 range
    @property
    def trust_score(self) -> float | None:
        return round(self.score * 100, 1) if self.score is not None else None


class Scorer(ABC):
    """Base evaluator. Sync and async paths — same as autoevals.Scorer."""

    def eval(self, output: Any, expected: Any = None, **kwargs: Any) -> Score:
        return self._run_eval_sync(output, expected, **kwargs)

    async def eval_async(self, output: Any, expected: Any = None, **kwargs: Any) -> Score:
        return self._run_eval_sync(output, expected, **kwargs)

    def __call__(self, output: Any, expected: Any = None, **kwargs: Any) -> Score:
        return self.eval(output, expected, **kwargs)

    @abstractmethod
    def _run_eval_sync(self, output: Any, expected: Any = None, **kwargs: Any) -> Score: ...

    def _name(self) -> str:
        return self.__class__.__name__


__all__ = ["Score", "Scorer"]
