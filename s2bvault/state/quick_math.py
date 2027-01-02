"""Quick-math drill state and persistent session summaries."""

from dataclasses import dataclass
import time
import uuid

import reflex as rx

from s2bvault.database import (
    ensure_aptitude_indexes,
    math_sessions_collection,
    utc_now,
)
from s2bvault.services.math_drill import (
    OPERATIONS,
    answers_match,
    generate_question,
)
from s2bvault.state.auth import is_authenticated


@dataclass
class MathQuestionItem:
    prompt: str = ""
    expected_answer: str = ""
    operation: str = ""


@dataclass
class MathAnswerItem:
    submitted: str = ""
    correct: bool = False
    elapsed_seconds: float = 0.0


@dataclass
class MathMistake:
    prompt: str = ""
    submitted: str = ""
    expected: str = ""


@dataclass
class SavedMathSession:
    question_type: str = ""
    difficulty: str = ""
    question_count: int = 0
    score: int = 0
    accuracy: float = 0.0
    average_time: float = 0.0
    completed_at: str = ""


class QuickMathState(rx.State):
    question_type: str = "mixed"
    difficulty: str = "easy"
    question_count: str = "10"
    questions: list[MathQuestionItem] = []
    answers: list[MathAnswerItem] = []
    current_index: int = 0
    answer_input: str = ""
    active: bool = False
    question_started_at: float = 0.0
    result_message: str = ""
    was_correct: bool = False
    best_score: int = 0
    best_accuracy: float = 0.0
    recent_sessions: list[SavedMathSession] = []

    @rx.var
    def current_question(self) -> MathQuestionItem:
        if self.active and 0 <= self.current_index < len(self.questions):
            return self.questions[self.current_index]
        return MathQuestionItem()

    @rx.var
    def current_answer(self) -> MathAnswerItem:
        if self.active and 0 <= self.current_index < len(self.answers):
            return self.answers[self.current_index]
        return MathAnswerItem()

    @rx.var
    def score(self) -> int:
        return sum(1 for answer in self.answers if answer.submitted and answer.correct)

    @rx.var
    def answered_count(self) -> int:
        return sum(1 for answer in self.answers if answer.submitted)

    @rx.var
    def accuracy(self) -> str:
        answered = self.answered_count
        if not answered:
            return "0%"
        return f"{round(self.score * 100 / answered)}%"

    @rx.var
    def average_time(self) -> str:
        completed = [answer for answer in self.answers if answer.submitted]
        if not completed:
            return "0.0s"
        average = sum(answer.elapsed_seconds for answer in completed) / len(completed)
        return f"{average:.1f}s"

    @rx.var
    def mistakes(self) -> list[MathMistake]:
        return [
            MathMistake(
                prompt=self.questions[index].prompt,
                submitted=answer.submitted,
                expected=self.questions[index].expected_answer,
            )
            for index, answer in enumerate(self.answers)
            if answer.submitted and not answer.correct
        ]

    @rx.event
    def set_question_type(self, value: str):
        self.question_type = value

    @rx.event
    def set_difficulty(self, value: str):
        self.difficulty = value

    @rx.event
    def set_question_count(self, value: str):
        self.question_count = value

    @rx.event
    def set_answer_input(self, value: str):
        self.answer_input = value

    @rx.event
    async def on_load(self):
        if not await is_authenticated(self):
            return
        await self.load_best_results()

    @rx.event
    async def load_best_results(self):
        if not await is_authenticated(self):
            return
        try:
            ensure_aptitude_indexes()
            coll = math_sessions_collection()
            docs = list(
                coll.find(
                    {},
                    {
                        "question_type": 1,
                        "difficulty": 1,
                        "question_count": 1,
                        "score": 1,
                        "accuracy": 1,
                        "average_time": 1,
                        "completed_at": 1,
                    },
                )
                .sort("completed_at", -1)
                .limit(5)
            )
            self.recent_sessions = [
                SavedMathSession(
                    question_type=doc.get("question_type", ""),
                    difficulty=doc.get("difficulty", ""),
                    question_count=doc.get("question_count", 0),
                    score=doc.get("score", 0),
                    accuracy=doc.get("accuracy", 0.0),
                    average_time=doc.get("average_time", 0.0),
                    completed_at=doc.get("completed_at", utc_now()).strftime("%Y-%m-%d"),
                )
                for doc in docs
            ]
            best_score = coll.find_one({}, sort=[("score", -1), ("completed_at", -1)])
            best_accuracy = coll.find_one(
                {}, sort=[("accuracy", -1), ("completed_at", -1)]
            )
            self.best_score = best_score.get("score", 0) if best_score else 0
            self.best_accuracy = (
                best_accuracy.get("accuracy", 0.0) if best_accuracy else 0.0
            )
        except Exception as exc:
            self.result_message = f"Could not load saved results: {exc}"

    @rx.event
    async def start_session(self):
        if not await is_authenticated(self):
            return
        if self.question_type != "mixed" and self.question_type not in OPERATIONS:
            self.result_message = "Choose a valid question type."
            return
        if self.difficulty not in {"easy", "medium", "hard"}:
            self.result_message = "Choose a valid difficulty."
            return
        if self.question_count not in {"10", "20", "50"}:
            self.result_message = "Choose 10, 20, or 50 questions."
            return
        try:
            count = int(self.question_count)
            generated = [
                generate_question(self.question_type, self.difficulty)
                for _ in range(count)
            ]
            self.questions = [
                MathQuestionItem(
                    prompt=item.prompt,
                    expected_answer=item.answer,
                    operation=item.operation,
                )
                for item in generated
            ]
            self.answers = [MathAnswerItem() for _ in self.questions]
            self.current_index = 0
            self.answer_input = ""
            self.active = True
            self.question_started_at = time.monotonic()
            self.was_correct = False
            self.result_message = ""
        except Exception as exc:
            self.active = False
            self.result_message = f"Could not start math session: {exc}"

    @rx.event
    async def submit_answer(self):
        if not await is_authenticated(self):
            return
        if not self.active or self.answered_count >= len(self.questions):
            return
        if self.answers[self.current_index].submitted:
            return
        submitted = self.answer_input.strip()
        if not submitted:
            self.result_message = "Enter an answer first."
            return

        question = self.questions[self.current_index]
        correct = answers_match(submitted, question.expected_answer)
        elapsed = max(0.0, time.monotonic() - self.question_started_at)
        self.answers[self.current_index] = MathAnswerItem(
            submitted=submitted,
            correct=correct,
            elapsed_seconds=elapsed,
        )
        self.answer_input = ""
        self.was_correct = correct
        self.result_message = "Correct!" if correct else "Not quite. Review the correct answer below."
        if self.answered_count == len(self.questions):
            await self._save_completed_session()

    @rx.event
    async def handle_answer_key(self, key: str):
        if key == "Enter":
            await self.submit_answer()

    @rx.event
    async def next_question(self):
        if not await is_authenticated(self) or not self.active:
            return
        if self.current_index < len(self.questions) - 1:
            if not self.answers[self.current_index].submitted:
                self.result_message = "Submit an answer before continuing."
                return
            self.current_index += 1
            self.question_started_at = time.monotonic()
            self.result_message = ""
            self.was_correct = False

    async def _save_completed_session(self):
        try:
            completed = [answer for answer in self.answers if answer.submitted]
            score = sum(1 for answer in completed if answer.correct)
            accuracy = score * 100 / len(completed) if completed else 0.0
            average_time = (
                sum(answer.elapsed_seconds for answer in completed) / len(completed)
                if completed
                else 0.0
            )
            now = utc_now()
            math_sessions_collection().insert_one(
                {
                    "session_id": uuid.uuid4().hex,
                    "question_type": self.question_type,
                    "difficulty": self.difficulty,
                    "question_count": len(self.questions),
                    "score": score,
                    "accuracy": accuracy,
                    "average_time": average_time,
                    "mistakes": [
                        {
                            "question": self.questions[index].prompt,
                            "submitted": answer.submitted,
                            "expected": self.questions[index].expected_answer,
                        }
                        for index, answer in enumerate(self.answers)
                        if not answer.correct
                    ],
                    "completed_at": now,
                }
            )
            self.best_score = max(self.best_score, score)
            self.best_accuracy = max(self.best_accuracy, accuracy)
            self.active = False
            self.result_message = ""
            await self.load_best_results()
        except Exception as exc:
            self.active = False
            self.result_message = f"Session complete, but it could not be saved to MongoDB: {exc}"
