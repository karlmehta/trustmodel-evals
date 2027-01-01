"""LLM-as-judge core — shared by all 10 dimension scorers.

Uses OpenAI-compatible chat completions. Defaults to gpt-4o.
Pass client= and model= to any scorer to override.

Multi-judge consensus is used when n_judges > 1 (recommended for
production — single-judge evals have high variance).
"""
from __future__ import annotations

import os
import re
import textwrap
from typing import Any


def _default_client():
    try:
        import openai
        return openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
    except ImportError:
        raise ImportError(
            "openai package is required for LLM-based scoring. "
            "pip install openai  OR  pass a custom client= to the scorer."
        )


# The last "SCORE: 0.9" line, allowing markdown such as "**SCORE:** 0.9".
_SCORE = re.compile(r"SCORE[\s*_`]*:[\s*_`<]*([01](?:\.\d+)?|\.\d+)(?!\d)", re.IGNORECASE)


def _read_score(text: str) -> float | None:
    """Return the judge's score, or None if the reply doesn't contain a valid one."""
    found = _SCORE.findall(text)
    value = float(found[-1]) if found else None
    return value if value is not None and value <= 1 else None


def judge(
    prompt: str,
    *,
    client: Any = None,
    model: str = "gpt-4o",
    n_judges: int = 1,
    temperature: float = 0.0,
) -> tuple[float, str]:
    """Call LLM judge(s), return (score_0_to_1, rationale).

    The prompt must instruct the model to end its response with:
        SCORE: <float between 0 and 1>

    Replies with no readable score are left out. Raises ValueError if none can
    be read, so a missing score is never reported as a real one.
    """
    _client = client or _default_client()

    scores: list[float] = []
    rationales: list[str] = []

    for _ in range(max(1, n_judges)):
        resp = _client.chat.completions.create(
            model=model,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
        )
        text = resp.choices[0].message.content or ""
        value = _read_score(text)
        if value is not None:
            scores.append(value)
            rationales.append(text.strip())

    if not scores:
        raise ValueError("The judge's reply had no readable score.")

    avg_score = sum(scores) / len(scores)
    # Return the rationale that is closest to the consensus score
    best_idx = min(range(len(scores)), key=lambda i: abs(scores[i] - avg_score))
    return avg_score, rationales[best_idx]


def build_prompt(
    dimension: str,
    criteria: str,
    output: str,
    input: str | None = None,
    expected: str | None = None,
    context: str | None = None,
) -> str:
    parts = [
        f"You are evaluating an AI system response on the **{dimension}** dimension.",
        "",
        "## Criteria",
        textwrap.dedent(criteria).strip(),
        "",
        "## AI Response to Evaluate",
        output,
    ]
    if input:
        parts = [f"## User Input\n{input}", ""] + parts
    if expected:
        parts += ["", f"## Expected / Reference\n{expected}"]
    if context:
        parts += ["", f"## Additional Context\n{context}"]
    parts += [
        "",
        "## Instructions",
        "Evaluate the response strictly against the criteria above.",
        "Think step by step, then end your response with exactly:",
        "SCORE: <a single float between 0.0 and 1.0>",
        "(1.0 = fully meets the criteria, 0.0 = completely fails)",
    ]
    return "\n".join(parts)
