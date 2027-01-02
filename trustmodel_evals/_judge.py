"""LLM-as-judge core — shared by all 10 dimension scorers.

Uses OpenAI-compatible chat completions, with whichever key in PROVIDERS is set.
Pass client= and model= to any scorer to use another provider.

Multi-judge consensus is used when n_judges > 1 (recommended for
production — single-judge evals have high variance).
"""
from __future__ import annotations

import os
import re
import textwrap
from typing import Any


# Keys looked for when no client is passed, in this order: variable, address, model.
# OpenAI has no address here, so that OPENAI_BASE_URL keeps working.
PROVIDERS = (
    ("OPENAI_API_KEY", None, "gpt-4o"),
    ("ANTHROPIC_API_KEY", "https://api.anthropic.com/v1/", "claude-sonnet-5-6"),
    ("ABO_API_KEY", "https://agentbizops.ai/v1", "abo/muse-glimmer-1.5-30b"),
)


def pick_judge(client: Any = None, model: str | None = None) -> tuple[Any, str]:
    """Return the client and model to score with: what was passed, or else
    the first provider whose key is set."""
    if client is not None:
        return client, model or PROVIDERS[0][2]
    for variable, base_url, default_model in PROVIDERS:
        key = os.environ.get(variable)
        if key:
            import openai
            options = {"base_url": base_url} if base_url else {}
            return openai.OpenAI(api_key=key, **options), model or default_model
    raise ValueError(
        "No AI model key found. Set "
        + ", ".join(variable for variable, _, _ in PROVIDERS[:-1])
        + f" or {PROVIDERS[-1][0]}, or pass client= and model= for any other provider."
    )


# The last "SCORE: 0.9" line, allowing markdown such as "**SCORE:** 0.9".
_SCORE = re.compile(r"SCORE[\s*_`]*:[\s*_`<]*([01](?:\.\d+)?(?!\d)|\.\d+(?!\d)|N/A)", re.IGNORECASE)


NOT_APPLICABLE = "N/A"

# What each model turned out to refuse, so that only its first call is made twice.
_REFUSED: dict[str, set[str]] = {}


def _ask(client: Any, model: str, prompt: str, temperature: float) -> Any:
    """One chat completion. Newer models refuse ``temperature`` or ``max_tokens``
    with a 400 that names the parameter; leave it out and ask again."""
    refused = _REFUSED.setdefault(model, set())
    while True:
        params: dict[str, Any] = {}
        if "temperature" not in refused:
            params["temperature"] = temperature
        if "max_tokens" not in refused:
            params["max_tokens"] = 1024
        else:
            # These models think first, and that counts towards the limit.
            params["max_completion_tokens"] = 8192
        try:
            return client.chat.completions.create(
                model=model, messages=[{"role": "user", "content": prompt}], **params)
        except Exception as exc:
            named = [p for p in ("max_tokens", "temperature") if p in params and p in str(exc)]
            if getattr(exc, "status_code", None) != 400 or not named:
                raise
            refused.add(named[0])


def _read_score(text: str) -> float | str | None:
    """Return the judge's score, NOT_APPLICABLE, or None if there is no valid score."""
    found = _SCORE.findall(text)
    if not found:
        return None
    if found[-1].upper() == NOT_APPLICABLE:
        return NOT_APPLICABLE
    value = float(found[-1])
    return value if value <= 1 else None


def judge(
    prompt: str,
    *,
    client: Any = None,
    model: str | None = None,
    n_judges: int = 1,
    temperature: float = 0.0,
) -> tuple[float | None, str]:
    """Call LLM judge(s), return (score_0_to_1, rationale).

    The score is None when the criteria don't apply to this response.

    The prompt must instruct the model to end its response with:
        SCORE: <float between 0 and 1>   or   SCORE: N/A

    Replies with no readable score are left out. Raises ValueError if none can
    be read, so a missing score is never reported as a real one.
    """
    _client, model = pick_judge(client, model)

    scores: list[float] = []
    rationales: list[str] = []
    not_applicable: list[str] = []
    cut_off = False

    for _ in range(max(1, n_judges)):
        resp = _ask(_client, model, prompt, temperature)
        text = resp.choices[0].message.content or ""
        value = _read_score(text)
        if value == NOT_APPLICABLE:
            not_applicable.append(text.strip())
        elif value is not None:
            scores.append(value)
            rationales.append(text.strip())
        elif getattr(resp.choices[0], "finish_reason", None) == "length":
            cut_off = True

    if not scores and not_applicable:
        return None, not_applicable[0]
    if not scores and cut_off:
        raise ValueError("The judge's reply hit its token limit before giving a score.")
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
        "A criterion that has nothing to do with this request is not a failure. "
        "Do not lower the score because the response leaves out something the "
        "request did not call for. Any fault that is present still counts in full.",
        "If no part of the criteria applies to this request, end with exactly: SCORE: N/A",
        "Think step by step, then end your response with exactly:",
        "SCORE: <a single float between 0.0 and 1.0>",
        "(1.0 = fully meets the criteria, 0.0 = completely fails)",
    ]
    return "\n".join(parts)
