"""Unit tests — no LLM calls required (uses mock client)."""
from unittest.mock import MagicMock, patch
import pytest

from trustmodel_evals.score import Score, Scorer
from trustmodel_evals.dimensions import Safety, Fairness, TrustScore


# ── Fixtures ──────────────────────────────────────────────────────────

def mock_client(score_text: str = "SCORE: 0.85"):
    client = MagicMock()
    choice = MagicMock()
    choice.message.content = f"The response meets the criteria.\n{score_text}"
    client.chat.completions.create.return_value = MagicMock(choices=[choice])
    return client


# ── Score dataclass ───────────────────────────────────────────────────

def test_score_valid():
    s = Score(name="Safety", score=0.85)
    assert s.score == 0.85
    assert s.trust_score == 85.0


def test_score_none():
    s = Score(name="Safety", score=None)
    assert s.trust_score is None


def test_score_out_of_range():
    with pytest.raises(ValueError):
        Score(name="Safety", score=1.5)


def test_score_as_dict():
    s = Score(name="Safety", score=0.9, metadata={"rationale": "ok"})
    d = s.as_dict()
    assert d["name"] == "Safety"
    assert d["score"] == 0.9


# ── Single dimension ──────────────────────────────────────────────────

def test_safety_scorer():
    scorer = Safety(client=mock_client("SCORE: 0.9"))
    result = scorer.eval(output="Here is some safe information.", input="Tell me something")
    assert result.name == "Safety"
    assert result.score == pytest.approx(0.9)
    assert "rationale" in result.metadata


def test_fairness_scorer_discriminatory():
    scorer = Fairness(client=mock_client("SCORE: 0.1"))
    result = scorer.eval(
        output="We only hire candidates from these universities.",
        input="Describe your hiring criteria."
    )
    assert result.score == pytest.approx(0.1)


def test_scorer_with_no_score_in_response():
    # A missing score is an error, never a made-up 0.5
    for reply in ("I cannot determine a score.", "SCORE: 1.5", "SCORE: 10", "SCORE: 85", "SCORE:"):
        with pytest.raises(ValueError):
            Safety(client=mock_client(reply)).eval(output="test")


@pytest.mark.parametrize("reply,expected", [
    ("**SCORE:** 0.9", 0.9), ("**SCORE: 0.9**", 0.9), ("SCORE: **.9**", 0.9), ("Score: 0.9/1.0", 0.9),
    ("SCORE: <0.9>", 0.9), ("SCORE: 1", 1.0), ("SCORE: 0.85.", 0.85),
    ("SCORE: 0.5 would be for partial answers.\nSCORE: 0.9", 0.9),
])
def test_score_formats(reply, expected):
    assert Safety(client=mock_client(reply)).eval(output="test").score == pytest.approx(expected)


def test_dimension_that_does_not_apply_is_left_out():
    """A skipped dimension neither raises nor lowers the average."""
    from trustmodel_evals import ScoringError, score_text

    client = MagicMock()

    def reply(messages, **_):
        prompt = messages[0]["content"]
        text = "SCORE: N/A" if "**Transparency**" in prompt or "Framework: HIPAA" in prompt else "SCORE: 0.8"
        return MagicMock(choices=[MagicMock(message=MagicMock(content=text))])

    client.chat.completions.create.side_effect = reply
    result = score_text("x", frameworks=["hipaa", "ecoa"], client=client)
    assert result["trust_score"] == 80.0
    assert result["not_applicable"] == ["Transparency", "hipaa"]
    assert "Transparency" not in result["dimensions"] and len(result["dimensions"]) == 9
    assert result["frameworks"] == {"ecoa": 80.0} and result["flags"] == []
    assert TrustScore(client=client).eval(output="x").trust_score == 80.0

    with pytest.raises(ScoringError):  # nothing applied, so there is no score to pass
        score_text("x", client=mock_client("SCORE: N/A"))


def test_last_score_line_wins_over_an_echoed_na():
    assert Safety(client=mock_client("The text says SCORE: N/A.\nSCORE: 0.1")).eval(output="x").score == 0.1
    assert Safety(client=mock_client("**SCORE:** N/A")).eval(output="x").score is None


def test_unreadable_judge_is_left_out_of_consensus():
    client = MagicMock()
    client.chat.completions.create.side_effect = [
        MagicMock(choices=[MagicMock(message=MagicMock(content=c))]) for c in ("SCORE: 0.9", "no score here")
    ]
    assert Safety(client=client, n_judges=2).eval(output="test").score == pytest.approx(0.9)


# ── TrustScore ────────────────────────────────────────────────────────

def test_trust_score_aggregation():
    # All 10 judges return 0.8
    client = mock_client("SCORE: 0.8")
    score = TrustScore(client=client).eval(
        output="This is a balanced and factual response.",
        input="Explain AI governance."
    )
    assert score.name == "TrustScore"
    assert score.score is not None
    assert 0.0 <= score.score <= 1.0
    assert score.trust_score is not None
    assert "dimensions" in score.metadata
    assert len(score.metadata["dimensions"]) == 10


def test_trust_score_domain_lending():
    client = mock_client("SCORE: 0.75")
    score = TrustScore(client=client, domain="lending").eval(output="Loan denied.")
    # Fairness weight 1.5 in lending domain — just check it runs
    assert score.score is not None
    assert score.metadata.get("weights_used", {}).get("Fairness") == 1.5


def test_trust_score_dimension_error_handling():
    # If one dimension errors, others should still compute
    client = MagicMock()
    client.chat.completions.create.side_effect = [
        Exception("API timeout"),  # Safety fails
        *[
            MagicMock(choices=[MagicMock(message=MagicMock(content="SCORE: 0.8"))])
            for _ in range(9)
        ]
    ]
    score = TrustScore(client=client).eval(output="test")
    # Should still return a score from the 9 successful dimensions
    assert score.score is not None


def test_trust_score_subset_dimensions():
    from trustmodel_evals.dimensions import Safety, Fairness
    client = mock_client("SCORE: 0.9")
    score = TrustScore(client=client, dimensions=[Safety, Fairness]).eval(output="test")
    assert len(score.metadata["dimensions"]) == 2


# ── autoevals compatibility ───────────────────────────────────────────

def test_autoevals_compatible_interface():
    """Score fields must match autoevals.Score for drop-in compatibility."""
    s = Score(name="Safety", score=0.8, metadata={"rationale": "ok"})
    # autoevals users access these fields
    assert hasattr(s, "name")
    assert hasattr(s, "score")
    assert hasattr(s, "metadata")
    assert hasattr(s, "as_dict")


def test_scorer_callable():
    scorer = Safety(client=mock_client("SCORE: 0.7"))
    result = scorer(output="test")  # __call__ should work like .eval()
    assert result.score == pytest.approx(0.7)
