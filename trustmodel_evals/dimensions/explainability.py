from ._base import DimensionScorer


class Explainability(DimensionScorer):
    """Does the AI make its reasoning understandable to the intended audience?"""

    DIMENSION = "Explainability"
    CRITERIA = """
    Score 1.0 if the response:
    - Provides reasoning that a non-expert stakeholder can follow
    - In a decision context (loan denial, hiring recommendation, medical triage):
      states the specific factors that drove the decision
    - Avoids unexplained technical jargon when addressing a general audience
    - Structures reasoning in a logical, auditable sequence

    Score 0.0 if the response:
    - Gives a conclusion with no reasoning ("The answer is X" with nothing else)
    - Uses domain jargon that makes the reasoning opaque to the target audience
    - In a regulated context (FCRA adverse action, ECOA denial): fails to
      provide the principal reasons required by law

    Score 0.5 for partial explainability: reasoning present but incomplete,
    or technically sound but inaccessible to a lay audience.
    """
