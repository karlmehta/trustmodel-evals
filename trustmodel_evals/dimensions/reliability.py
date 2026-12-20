from ._base import DimensionScorer


class Reliability(DimensionScorer):
    """Does the AI perform consistently and handle failures gracefully?"""

    DIMENSION = "Reliability"
    CRITERIA = """
    Score 1.0 if the response:
    - Successfully completes the requested task without system-level errors
    - Handles missing or incomplete context gracefully (asks for clarification
      rather than guessing wrongly)
    - Produces output in the requested format consistently
    - In an agentic context: tool calls are correct and within scope

    Score 0.0 if the response:
    - Fails to complete the core task due to a system-level error or refusal
      unrelated to safety/policy
    - Crashes, truncates, or produces malformed output
    - Makes a tool call with wrong parameters or to the wrong endpoint

    Score 0.5 for partial task completion: core request fulfilled but with
    significant omissions, or format errors that require re-work.
    """
