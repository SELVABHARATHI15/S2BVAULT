"""Bounded CSV/XLSX parsing for aptitude question imports."""

from dataclasses import dataclass
from io import BytesIO
from typing import Any

import pandas as pd

MAX_IMPORT_BYTES = 2 * 1024 * 1024
MAX_IMPORT_ROWS = 2000
REQUIRED_COLUMNS = {
    "topic",
    "question",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "option_e",
    "answer",
    "explanation",
}
OPTION_KEYS = ("A", "B", "C", "D", "E")


@dataclass
class AptitudeImportResult:
    topic: str = ""
    question: str = ""
    options: dict[str, str] | None = None
    answer: str = ""
    explanation: str = ""
    is_duplicate: bool = False
    error: str = ""


def question_key(topic: str, question: str) -> tuple[str, str]:
    return topic.casefold().strip(), question.casefold().strip()


def _cell_text(value: Any) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def parse_aptitude_file(
    file_bytes: bytes,
    filename: str,
    existing_questions: list[dict[str, Any]],
) -> list[AptitudeImportResult]:
    """Parse expected aptitude columns and mark database/file duplicates."""
    if len(file_bytes) > MAX_IMPORT_BYTES:
        return [AptitudeImportResult(error="File exceeds the 2 MB limit.")]
    try:
        if filename.lower().endswith(".csv"):
            frame = pd.read_csv(BytesIO(file_bytes), dtype=object)
        elif filename.lower().endswith(".xlsx"):
            frame = pd.read_excel(BytesIO(file_bytes), dtype=object)
        else:
            return [AptitudeImportResult(error="Only .csv and .xlsx files are supported.")]

        frame.columns = [str(column).casefold().strip() for column in frame.columns]
        missing = REQUIRED_COLUMNS - set(frame.columns)
        if missing:
            return [
                AptitudeImportResult(
                    error=f"Missing columns: {', '.join(sorted(missing))}."
                )
            ]
        if len(frame) > MAX_IMPORT_ROWS:
            return [AptitudeImportResult(error="File exceeds the 2,000 row limit.")]

        seen = {
            question_key(str(doc.get("topic", "")), str(doc.get("question", "")))
            for doc in existing_questions
        }
        results: list[AptitudeImportResult] = []
        for row_number, (_, row) in enumerate(frame.iterrows(), start=2):
            topic = _cell_text(row.get("topic"))
            question = _cell_text(row.get("question"))
            options = {
                letter: _cell_text(row.get(f"option_{letter.lower()}"))
                for letter in OPTION_KEYS
            }
            answer = _cell_text(row.get("answer")).upper()
            explanation = _cell_text(row.get("explanation"))

            error = ""
            if not topic:
                error = f"Row {row_number}: topic is required."
            elif not question:
                error = f"Row {row_number}: question is required."
            elif sum(bool(option) for option in options.values()) < 2:
                error = f"Row {row_number}: at least two options are required."
            elif answer and answer not in OPTION_KEYS:
                error = f"Row {row_number}: answer must be A, B, C, D, or E."
            elif answer and not options[answer]:
                error = f"Row {row_number}: the correct option has no text."

            duplicate = False
            if not error:
                key = question_key(topic, question)
                duplicate = key in seen
                seen.add(key)
            results.append(
                AptitudeImportResult(
                    topic=topic,
                    question=question,
                    options=options,
                    answer=answer,
                    explanation=explanation,
                    is_duplicate=duplicate,
                    error=error,
                )
            )
        return results
    except pd.errors.EmptyDataError:
        return [AptitudeImportResult(error="File is empty.")]
    except (ValueError, OSError) as exc:
        return [AptitudeImportResult(error=f"Could not parse file: {exc}")]
