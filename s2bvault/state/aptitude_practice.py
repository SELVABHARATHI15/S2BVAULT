"""Topic-filtered aptitude practice and persisted answer attempts."""

from dataclasses import dataclass, field
import random
from typing import Any

import reflex as rx

from s2bvault.database import (
    aptitude_attempts_collection,
    aptitude_questions_collection,
    ensure_aptitude_indexes,
    serialize_doc,
    utc_now,
)
from s2bvault.services.aptitude_practice import score_answer
from s2bvault.state.auth import is_authenticated


@dataclass
class PracticeOption:
    letter: str = ""
    text: str = ""


@dataclass
class PracticeQuestion:
    id: str = ""
    topic: str = ""
    question: str = ""
    options: list[PracticeOption] = field(default_factory=list)
    answer: str = ""
    explanation: str = ""


@dataclass
class PracticeAnswer:
    selected: str = ""
    scored: bool = False
    correct: bool = False


class AptitudePracticeState(rx.State):
    questions: list[PracticeQuestion] = []
    answers: list[PracticeAnswer] = []
    topics: list[str] = []
    topic_filter: str = "all"
    shuffle_questions: bool = False
    current_index: int = 0
    retry_mode: bool = False
    session_message: str = ""

    @rx.var
    def topic_options(self) -> list[str]:
        return ["all", *self.topics]

    @rx.var
    def current_question(self) -> PracticeQuestion:
        if 0 <= self.current_index < len(self.questions):
            return self.questions[self.current_index]
        return PracticeQuestion()

    @rx.var
    def current_answer(self) -> PracticeAnswer:
        if 0 <= self.current_index < len(self.answers):
            return self.answers[self.current_index]
        return PracticeAnswer()

    @rx.var
    def current_correct_option(self) -> str:
        correct_letter = self.current_question.answer
        for option in self.current_question.options:
            if option.letter == correct_letter:
                return f"{correct_letter}. {option.text}"
        return correct_letter

    @rx.var
    def session_correct(self) -> int:
        return sum(1 for answer in self.answers if answer.scored and answer.correct)

    @rx.var
    def session_scored(self) -> int:
        return sum(1 for answer in self.answers if answer.scored)

    @rx.var
    def session_answered(self) -> int:
        return sum(1 for answer in self.answers if answer.selected)

    @rx.var
    def session_accuracy(self) -> str:
        scored = self.session_scored
        if not scored:
            return "—"
        return f"{round(self.session_correct * 100 / scored)}%"

    @rx.event
    async def on_load(self):
        if not await is_authenticated(self):
            return
        await self.load_questions()

    @rx.event
    async def set_topic_filter(self, value: str):
        if not await is_authenticated(self):
            return
        self.topic_filter = value
        self.retry_mode = False
        await self.load_questions()

    @rx.event
    async def set_shuffle(self, value: bool):
        if not await is_authenticated(self):
            return
        self.shuffle_questions = value
        self.retry_mode = False
        await self.load_questions()

    @rx.event
    async def load_questions(self):
        if not await is_authenticated(self):
            return
        try:
            ensure_aptitude_indexes()
            collection = aptitude_questions_collection()
            self.topics = sorted(collection.distinct("topic"))
            query: dict[str, str] = {}
            if self.topic_filter != "all":
                query["topic"] = self.topic_filter
            docs = list(collection.find(query))
            questions = [self._to_question(doc) for doc in docs]
            if self.shuffle_questions:
                random.shuffle(questions)
            self._start_session(questions)
        except Exception as exc:
            self.session_message = f"Could not load questions: {exc}"
            self.questions = []
            self.answers = []

    @staticmethod
    def _to_question(doc: dict[str, Any]) -> PracticeQuestion:
        data = serialize_doc(doc)
        options = data.get("options", {})
        return PracticeQuestion(
            id=data.get("id", ""),
            topic=data.get("topic", ""),
            question=data.get("question", ""),
            options=[
                PracticeOption(letter=letter, text=options[letter])
                for letter in ("A", "B", "C", "D", "E")
                if options.get(letter)
            ],
            answer=data.get("answer", ""),
            explanation=data.get("explanation", ""),
        )

    def _start_session(self, questions: list[PracticeQuestion]) -> None:
        self.questions = questions
        self.answers = [PracticeAnswer() for _ in questions]
        self.current_index = 0
        self.session_message = (
            f"Loaded {len(questions)} question(s)."
            if questions
            else "No questions found for this topic."
        )

    @rx.event
    async def choose_answer(self, answer: str):
        if not await is_authenticated(self):
            return
        if not 0 <= self.current_index < len(self.questions):
            return
        if self.answers[self.current_index].selected:
            return

        question = self.questions[self.current_index]
        valid_options = {option.letter for option in question.options}
        if answer not in valid_options:
            self.session_message = "Choose one of the displayed options."
            return

        result = score_answer(answer, question.answer)
        state_answer = PracticeAnswer(
            selected=answer,
            scored=result is not None,
            correct=result is True,
        )
        self.answers[self.current_index] = state_answer
        try:
            aptitude_attempts_collection().insert_one(
                {
                    "question_id": question.id,
                    "topic": question.topic,
                    "selected_answer": answer,
                    "correct_answer": question.answer,
                    "is_correct": result,
                    "scored": result is not None,
                    "retry_mode": self.retry_mode,
                    "attempted_at": utc_now(),
                }
            )
            self.session_message = ""
        except Exception as exc:
            self.session_message = f"Answer saved for this session only; MongoDB write failed: {exc}"

    @rx.event
    async def next_question(self):
        if await is_authenticated(self) and self.current_index < len(self.questions) - 1:
            self.current_index += 1

    @rx.event
    async def previous_question(self):
        if await is_authenticated(self) and self.current_index > 0:
            self.current_index -= 1

    @rx.event
    async def retry_wrong_answers(self):
        if not await is_authenticated(self):
            return
        questions = [
            question
            for question, answer in zip(self.questions, self.answers)
            if answer.scored and not answer.correct
        ]
        if not questions:
            self.session_message = "There are no scored wrong answers in this session to retry."
            return
        self.retry_mode = True
        self._start_session(questions)
        self.session_message = f"Retrying {len(questions)} wrong question(s)."
