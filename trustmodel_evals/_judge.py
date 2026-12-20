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
    """
    _client = client or _default_client()

    scores: list[float] = []
    rationales: list[str] = []

    for _ in range(max(1, n_judges)):
        resp = _client.chat.completions.create(
            model=model,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=512,
        )
        text = resp.choices[0].message.content or ""
        # Parse SCORE: <float> from the response
        m = re.search(r"SCORE:\s*([01](?:\.\d+)?)", text)
        if m:
            scores.append(float(m.group(1)))
        else:
            scores.append(0.5)  # uncertain — treat as mid
        rationales.append(text.strip())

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
