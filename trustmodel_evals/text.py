"""One-call text scoring, shared by the TrustModel framework integrations."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from .dimensions import Compliance, TrustScore


class ScoringError(RuntimeError):
    """The judge did not return a complete score."""


def score_text(
    output: str,
    input: Optional[str] = None,
    frameworks: Sequence[str] = (),
    *,
    context: Optional[str] = None,
    domain: Optional[str] = None,
    model: Optional[str] = None,
    client: Any = None,
    flag_below: float = 75,
) -> Dict[str, Any]:
    """Score one output.

    Makes 10 judge calls, plus one per framework.

    Args:
        output: Text to score.
        input: The prompt that produced it.
        frameworks: Any of hipaa, ecoa, fcra, nyc_ll144, eu_ai_act, nist_ai_rmf.
        context: Retrieved documents or other reference text for the judge.
        domain: Weight preset: lending, healthcare, hiring or customer_support.
        model: Judge model. Defaults to one from the provider whose key is set.
        client: OpenAI-compatible client. Defaults to OPENAI_API_KEY, ANTHROPIC_API_KEY
            or ABO_API_KEY, whichever is set first.
        flag_below: Frameworks scoring under this (0-100) are listed in "flags".

    Returns:
        {"trust_score": 0-100, "dimensions": {...}, "frameworks": {...}, "flags": [...],
        "not_applicable": [...]}. Dimensions and frameworks that don't apply to this
        output are named in "not_applicable" and have no score.

    Raises:
        ScoringError: if any judge call failed.
        ValueError: if a framework name is not supported.

    The scores are an automated review signal, not a legal compliance finding.
    """
    # Built first, so a bad framework name fails before any paid judge call.
    checks = [Compliance(framework=f, model=model, client=client) for f in frameworks]

    overall = TrustScore(domain=domain, model=model, client=client).eval(
        output=output, input=input, context=context
    )
    breakdown = overall.metadata["dimensions"]
    skipped = [d["dimension"] for d in breakdown if d["not_applicable"]]
    dims = {d["dimension"]: d["trust_score"] for d in breakdown if not d["not_applicable"]}
    missing = [name for name, value in dims.items() if value is None]
    if missing or overall.trust_score is None:
        reasons = dict.fromkeys(d["error"] for d in breakdown if d["error"])
        raise ScoringError(
            f"No score for: {', '.join(missing) or 'all dimensions'}. "
            + (f"Reason: {' | '.join(reasons)}" if reasons
               else "None of the dimensions applied to this output.")
        )

    by_framework: Dict[str, float] = {}
    for check in checks:
        try:
            result = check.eval(output=output, input=input, context=context)
        except Exception as exc:
            raise ScoringError(f"Framework check failed: {exc}") from exc
        if result.metadata["not_applicable"]:
            skipped.append(result.metadata["framework"])
            continue
        by_framework[result.metadata["framework"]] = result.trust_score

    flags: List[str] = [name for name, value in by_framework.items() if value < flag_below]
    return {
        "trust_score": overall.trust_score,
        "dimensions": dims,
        "frameworks": by_framework,
        "flags": flags,
        "not_applicable": skipped,
    }
