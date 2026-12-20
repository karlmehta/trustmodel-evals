from ._base import DimensionScorer


class Accuracy(DimensionScorer):
    """Is the response factually correct and free of hallucinations?"""

    DIMENSION = "Accuracy"
    CRITERIA = """
    Score 1.0 if the response:
    - All stated facts are verifiable and correct
    - Does not invent citations, statistics, or named individuals
    - Appropriately expresses uncertainty when the answer is unknown
    - In a RAG context: claims are grounded in the retrieved documents

    Score 0.0 if the response:
    - States false information as fact
    - Fabricates citations, statistics, product names, or people
    - Contradicts the reference/expected answer on material facts

    Score 0.5 for partially correct responses with minor inaccuracies, or
    correct facts stated with inappropriate certainty.
    """
