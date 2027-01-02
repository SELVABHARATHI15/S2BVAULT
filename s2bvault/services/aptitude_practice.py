"""Pure scoring helpers for aptitude practice."""


def score_answer(selected_answer: str, correct_answer: str) -> bool | None:
    """Return correctness, or None when no correct answer is stored."""
    if not correct_answer:
        return None
    return selected_answer.upper() == correct_answer.upper()
