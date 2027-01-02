"""Question generation and answer parsing for the quick-math drill."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import random

OPERATIONS = (
    "addition",
    "subtraction",
    "multiplication",
    "division",
    "percentages",
    "squares",
    "cubes",
)
DIFFICULTIES = ("easy", "medium", "hard")


@dataclass
class MathQuestion:
    prompt: str
    answer: str
    operation: str


def generate_question(
    operation: str, difficulty: str, rng: random.Random | None = None
) -> MathQuestion:
    """Generate a supported arithmetic problem with an exact answer."""
    rng = rng or random
    if operation != "mixed" and operation not in OPERATIONS:
        raise ValueError(f"Unsupported question type: {operation}")
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Unsupported difficulty: {difficulty}")

    low, high = {
        "easy": (1, 20),
        "medium": (10, 100),
        "hard": (50, 999),
    }[difficulty]
    selected = rng.choice(OPERATIONS) if operation == "mixed" else operation

    if selected == "addition":
        left, right = rng.randint(low, high), rng.randint(low, high)
        return MathQuestion(f"{left} + {right}", str(left + right), selected)
    if selected == "subtraction":
        left, right = rng.randint(low, high), rng.randint(low, high)
        left, right = max(left, right), min(left, right)
        return MathQuestion(f"{left} − {right}", str(left - right), selected)
    if selected == "multiplication":
        ceiling = {"easy": 10, "medium": 20, "hard": 50}[difficulty]
        left, right = rng.randint(2, ceiling), rng.randint(2, ceiling)
        return MathQuestion(f"{left} × {right}", str(left * right), selected)
    if selected == "division":
        divisor = rng.randint(2, {"easy": 10, "medium": 25, "hard": 50}[difficulty])
        quotient = rng.randint(2, {"easy": 12, "medium": 50, "hard": 100}[difficulty])
        return MathQuestion(
            f"{divisor * quotient} ÷ {divisor}", str(quotient), selected
        )
    if selected == "percentages":
        percent = rng.randint(1, {"easy": 50, "medium": 75, "hard": 99}[difficulty])
        base = rng.randint(1, {"easy": 10, "medium": 50, "hard": 100}[difficulty]) * 100
        answer = Decimal(percent * base) / Decimal(100)
        return MathQuestion(
            f"{percent}% of {base}", _decimal_text(answer), selected
        )

    ceiling = {"easy": 12, "medium": 30, "hard": 60}[difficulty]
    value = rng.randint(2, ceiling)
    power = 2 if selected == "squares" else 3
    return MathQuestion(
        f"{value}{'²' if power == 2 else '³'}",
        str(value**power),
        selected,
    )


def _decimal_text(value: Decimal) -> str:
    return format(value.normalize(), "f")


def answers_match(submitted: str, expected: str) -> bool:
    """Compare numeric input exactly, allowing thousands separators."""
    try:
        value = Decimal(submitted.strip().replace(",", ""))
        target = Decimal(expected)
    except (InvalidOperation, ValueError):
        return False
    return value.is_finite() and target.is_finite() and value == target
