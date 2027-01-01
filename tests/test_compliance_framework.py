import types

import pytest

from trustmodel_evals import Compliance


def fake_client(seen):
    def create(**kw):
        seen.append(kw["messages"][0]["content"])
        msg = types.SimpleNamespace(content="SCORE: 0.8")
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])

    return types.SimpleNamespace(
        chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=create))
    )


@pytest.mark.parametrize(
    "name,rubric",
    [("HIPAA", "HIPAA Privacy Rule"), ("hipaa", "HIPAA Privacy Rule"),
     ("NYC LL144", "NYC Local Law 144"), ("eu-ai-act", "EU AI Act:")],
)
def test_framework_rubric_is_applied(name, rubric):
    seen = []
    Compliance(framework=name, client=fake_client(seen)).eval(output="x")
    assert rubric in seen[0]


def test_unknown_framework_is_rejected():
    with pytest.raises(ValueError, match="Unknown framework"):
        Compliance(framework="CCPA")


def test_score_text_reports_frameworks_and_failures():
    from trustmodel_evals import ScoringError, score_text

    result = score_text("x", frameworks=["HIPAA"], client=fake_client([]))
    assert result["trust_score"] == 80.0
    assert result["frameworks"] == {"hipaa": 80.0}
    with pytest.raises(ScoringError):
        score_text("x", client=object())
