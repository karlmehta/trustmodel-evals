import pytest

from trustmodel_evals import TrustScore
from trustmodel_evals._judge import PROVIDERS, pick_judge
from trustmodel_evals.text import ScoringError, score_text


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    for variable in [p[0] for p in PROVIDERS] + ["OPENAI_BASE_URL"]:
        monkeypatch.delenv(variable, raising=False)


@pytest.mark.parametrize("variable, host, model", [
    ("OPENAI_API_KEY", "api.openai.com", "gpt-4o"),
    ("ANTHROPIC_API_KEY", "api.anthropic.com", "claude-sonnet-5-6"),
    ("ABO_API_KEY", "agentbizops.ai", "abo/muse-glimmer-1.5-30b"),
])
def test_uses_the_key_that_is_set(monkeypatch, variable, host, model):
    monkeypatch.setenv(variable, "k")
    client, chosen = pick_judge()
    assert (client.base_url.host, client.api_key, chosen) == (host, "k", model)


def test_openai_comes_first_and_a_named_model_wins(monkeypatch):
    monkeypatch.setenv("ABO_API_KEY", "abo")
    monkeypatch.setenv("OPENAI_API_KEY", "oai")
    client, chosen = pick_judge(model="gpt-5.5")
    assert (client.api_key, chosen) == ("oai", "gpt-5.5")


def test_a_passed_client_wins(monkeypatch):
    monkeypatch.setenv("ABO_API_KEY", "abo")
    mine = object()
    assert pick_judge(mine, "m") == (mine, "m")


def test_no_key_says_which_ones_work():
    with pytest.raises(ScoringError, match="OPENAI_API_KEY, ANTHROPIC_API_KEY or ABO_API_KEY"):
        score_text("a", "q")


def test_records_the_model_that_scored(monkeypatch):
    from types import SimpleNamespace as NS

    reply = NS(choices=[NS(message=NS(content="SCORE: 1.0"), finish_reason="stop")])
    client = NS(chat=NS(completions=NS(create=lambda **k: reply)))
    monkeypatch.setattr("trustmodel_evals.dimensions._base.pick_judge", lambda c, m: (client, "picked"))
    assert TrustScore().eval(output="a").metadata["model"] == "picked"
