from types import SimpleNamespace as NS

import pytest

from trustmodel_evals.text import ScoringError, score_text


def _client(create):
    return NS(chat=NS(completions=NS(create=create)))


def _reply(text, finish_reason):
    return lambda **_: NS(choices=[NS(message=NS(content=text), finish_reason=finish_reason)])


def test_says_when_the_reply_was_cut_off():
    with pytest.raises(ScoringError, match="token limit"):
        score_text("a", "q", client=_client(_reply("Let me think", "length")), model="m")


def test_says_what_the_provider_answered():
    def refuse(**_):
        raise RuntimeError("429 capacity reached")

    with pytest.raises(ScoringError, match="429 capacity reached") as exc:
        score_text("a", "q", client=_client(refuse), model="m")
    assert str(exc.value).count("429") == 1


def test_says_when_nothing_applied():
    with pytest.raises(ScoringError, match="None of the dimensions applied"):
        score_text("a", "q", client=_client(_reply("SCORE: N/A", "stop")), model="m")
