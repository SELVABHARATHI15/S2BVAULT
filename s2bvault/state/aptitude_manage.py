"""Aptitude question management and protected import state."""

from dataclasses import dataclass, field
from typing import Any

import reflex as rx
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from s2bvault.database import (
    aptitude_questions_collection,
    ensure_aptitude_indexes,
    serialize_doc,
    utc_now,
)
from s2bvault.services.admin_access import authorize_admin, is_admin_authorized
from s2bvault.services.aptitude_import import (
    MAX_IMPORT_BYTES,
    AptitudeImportResult,
    OPTION_KEYS,
    parse_aptitude_file,
)
from s2bvault.services.drive_sync import sync_aptitude_questions
from s2bvault.state.auth import is_authenticated


@dataclass
class ManagedQuestion:
    id: str = ""
    topic: str = ""
    question: str = ""
    options: list[str] = field(default_factory=list)
    answer: str = ""
    explanation: str = ""


@dataclass
class ImportPreviewQuestion:
    topic: str = ""
    question: str = ""
    options: list[str] = field(default_factory=list)
    answer: str = ""
    explanation: str = ""
    is_duplicate: bool = False
    error: str = ""


class AptitudeManageState(rx.State):
    questions: list[ManagedQuestion] = []
    search_query: str = ""
    topic_filter: str = "all"

    form_topic: str = ""
    form_question: str = ""
    form_option_a: str = ""
    form_option_b: str = ""
    form_option_c: str = ""
    form_option_d: str = ""
    form_option_e: str = ""
    form_answer: str = ""
    form_explanation: str = ""
    editing_id: str = ""
    form_message: str = ""

    admin_unlocked: bool = False
    admin_message: str = ""
    import_results: list[ImportPreviewQuestion] = []
    import_message: str = ""
    import_loading: bool = False
    show_import_form: bool = False
    sync_loading: bool = False
    sync_message: str = ""
    sync_reasons: list[str] = []

    @rx.var
    def display_questions(self) -> list[ManagedQuestion]:
        query = self.search_query.casefold().strip()
        return [
            question
            for question in self.questions
            if (
                self.topic_filter == "all"
                or question.topic == self.topic_filter
            )
            and (
                not query
                or query in question.topic.casefold()
                or query in question.question.casefold()
                or query in question.explanation.casefold()
            )
        ]

    @rx.var
    def available_topics(self) -> list[str]:
        return ["all", *sorted({question.topic for question in self.questions if question.topic})]

    @rx.event
    def set_search_query(self, value: str):
        self.search_query = value

    @rx.event
    def set_topic_filter(self, value: str):
        self.topic_filter = value

    @rx.event
    def set_form_topic(self, value: str):
        self.form_topic = value

    @rx.event
    def set_form_question(self, value: str):
        self.form_question = value

    @rx.event
    def set_form_option_a(self, value: str):
        self.form_option_a = value

    @rx.event
    def set_form_option_b(self, value: str):
        self.form_option_b = value

    @rx.event
    def set_form_option_c(self, value: str):
        self.form_option_c = value

    @rx.event
    def set_form_option_d(self, value: str):
        self.form_option_d = value

    @rx.event
    def set_form_option_e(self, value: str):
        self.form_option_e = value

    @rx.event
    def set_form_answer(self, value: str):
        self.form_answer = "" if value == "Not saved" else value

    @rx.event
    def set_form_explanation(self, value: str):
        self.form_explanation = value

    def _session_id(self) -> str:
        return str(getattr(self.router.session, "client_token", "single-session"))

    async def _require_authenticated(self) -> bool:
        if await is_authenticated(self):
            return True
        self.form_message = "Sign in before accessing aptitude management."
        return False

    async def _require_admin(self) -> bool:
        if not await self._require_authenticated():
            return False
        if not is_admin_authorized(self._session_id()):
            self.admin_unlocked = False
            self.form_message = "Unlock admin access with ADMIN_PIN before making changes."
            return False
        return True

    def _read_pin(self, value: str) -> None:
        self.admin_message = authorize_admin(self._session_id(), value)
        self.admin_unlocked = is_admin_authorized(self._session_id())

    @rx.event
    async def unlock_admin(self, form_data: dict):
        if not await self._require_authenticated():
            return
        self._read_pin(str(form_data.get("pin", "")))

    @rx.event
    async def on_load(self):
        if not await self._require_authenticated():
            return
        self.admin_unlocked = is_admin_authorized(self._session_id())
        await self.load_questions()

    @rx.event
    async def load_questions(self):
        if not await self._require_authenticated():
            return
        try:
            ensure_aptitude_indexes()
            self.questions = [
                self._to_question(doc)
                for doc in aptitude_questions_collection().find().sort(
                    [("topic", 1), ("question", 1)]
                )
            ]
        except Exception as exc:
            self.form_message = f"Could not load questions: {exc}"

    @staticmethod
    def _to_question(doc: dict[str, Any]) -> ManagedQuestion:
        data = serialize_doc(doc)
        options = data.get("options", {})
        return ManagedQuestion(
            id=data.get("id", ""),
            topic=data.get("topic", ""),
            question=data.get("question", ""),
            options=[options.get(letter, "") for letter in OPTION_KEYS],
            answer=data.get("answer", ""),
            explanation=data.get("explanation", ""),
        )

    def _form_values(self) -> dict[str, Any]:
        options = {
            "A": self.form_option_a.strip(),
            "B": self.form_option_b.strip(),
            "C": self.form_option_c.strip(),
            "D": self.form_option_d.strip(),
            "E": self.form_option_e.strip(),
        }
        return {
            "topic": self.form_topic.strip(),
            "question": self.form_question.strip(),
            "options": options,
            "answer": self.form_answer,
            "explanation": self.form_explanation.strip(),
        }

    @rx.event
    async def save_question(self):
        if not await self._require_admin():
            return
        doc = self._form_values()
        if not doc["topic"] or not doc["question"]:
            self.form_message = "Topic and question are required."
            return
        if sum(bool(option) for option in doc["options"].values()) < 2:
            self.form_message = "Enter at least two options."
            return
        if doc["answer"] and (
            doc["answer"] not in OPTION_KEYS or not doc["options"][doc["answer"]]
        ):
            self.form_message = "Choose a correct option that has text, or leave it unset."
            return

        now = utc_now()
        doc.update(
            topic_key=doc["topic"].casefold().strip(),
            question_key=doc["question"].casefold().strip(),
            updated_at=now,
        )
        try:
            coll = aptitude_questions_collection()
            if self.editing_id:
                coll.update_one(
                    {"_id": ObjectId(self.editing_id)},
                    {"$set": doc},
                )
                self.form_message = "Question updated."
            else:
                doc["created_at"] = now
                coll.insert_one(doc)
                self.form_message = "Question added."
            self._clear_form()
            await self.load_questions()
        except DuplicateKeyError:
            self.form_message = "A question with this topic and text already exists."
        except Exception as exc:
            self.form_message = f"Could not save question: {exc}"

    @rx.event
    async def edit_question(self, question_id: str):
        if not await self._require_admin():
            return
        question = next((item for item in self.questions if item.id == question_id), None)
        if question is None:
            self.form_message = "Question not found; refresh the list and try again."
            return
        self.editing_id = question.id
        self.form_topic = question.topic
        self.form_question = question.question
        options = question.options + [""] * (5 - len(question.options))
        (
            self.form_option_a,
            self.form_option_b,
            self.form_option_c,
            self.form_option_d,
            self.form_option_e,
        ) = options[:5]
        self.form_answer = question.answer
        self.form_explanation = question.explanation
        self.form_message = ""

    @rx.event
    async def delete_question(self, question_id: str):
        if not await self._require_admin():
            return
        try:
            result = aptitude_questions_collection().delete_one(
                {"_id": ObjectId(question_id)}
            )
            if not result.deleted_count:
                self.form_message = "Question was not found."
            else:
                self.form_message = "Question deleted."
                if self.editing_id == question_id:
                    self._clear_form()
                await self.load_questions()
        except Exception as exc:
            self.form_message = f"Could not delete question: {exc}"

    def _clear_form(self) -> None:
        self.form_topic = ""
        self.form_question = ""
        self.form_option_a = ""
        self.form_option_b = ""
        self.form_option_c = ""
        self.form_option_d = ""
        self.form_option_e = ""
        self.form_answer = ""
        self.form_explanation = ""
        self.editing_id = ""

    @rx.event
    def clear_form(self):
        self._clear_form()
        self.form_message = ""

    @rx.event
    def toggle_import_form(self):
        self.show_import_form = not self.show_import_form
        if not self.show_import_form:
            self.import_results = []
            self.import_message = ""

    @rx.event
    async def handle_import_upload(self, files: list[rx.UploadFile]):
        if not await self._require_admin():
            return
        if not files or self.import_loading:
            return
        file = files[0]
        if not file.filename:
            self.import_message = "No file selected."
            return
        self.import_loading = True
        self.import_results = []
        self.import_message = ""
        yield
        try:
            data = await file.read(MAX_IMPORT_BYTES + 1)
            existing = list(aptitude_questions_collection().find({}, {"topic": 1, "question": 1}))
            parsed = parse_aptitude_file(data, file.filename, existing)
            self.import_results = [self._to_preview(item) for item in parsed]
            valid = sum(not item.error and not item.is_duplicate for item in parsed)
            duplicate = sum(item.is_duplicate for item in parsed)
            errors = sum(bool(item.error) for item in parsed)
            self.import_message = (
                f"Preview: {valid} row(s) ready, {duplicate} duplicate(s) to skip, "
                f"{errors} invalid row(s)."
            )
        except Exception as exc:
            self.import_message = f"Could not preview import: {exc}"
            self.import_results = []
        finally:
            self.import_loading = False

    @staticmethod
    def _to_preview(item: AptitudeImportResult) -> ImportPreviewQuestion:
        options = item.options or {}
        return ImportPreviewQuestion(
            topic=item.topic,
            question=item.question,
            options=[options.get(letter, "") for letter in OPTION_KEYS],
            answer=item.answer,
            explanation=item.explanation,
            is_duplicate=item.is_duplicate,
            error=item.error,
        )

    @rx.event
    async def confirm_import(self):
        if not await self._require_admin():
            return
        valid = [
            item
            for item in self.import_results
            if not item.error and not item.is_duplicate
        ]
        if not valid:
            self.import_message = "No new valid questions to import."
            return
        inserted = skipped = 0
        now = utc_now()
        try:
            coll = aptitude_questions_collection()
            for item in valid:
                options = {
                    letter: item.options[index]
                    for index, letter in enumerate(OPTION_KEYS)
                }
                doc = {
                    "topic": item.topic,
                    "topic_key": item.topic.casefold().strip(),
                    "question": item.question,
                    "question_key": item.question.casefold().strip(),
                    "options": options,
                    "answer": item.answer,
                    "explanation": item.explanation,
                    "created_at": now,
                    "updated_at": now,
                }
                try:
                    coll.insert_one(doc)
                    inserted += 1
                except DuplicateKeyError:
                    skipped += 1
            self.import_message = (
                f"Imported {inserted}; skipped {skipped} duplicate(s), "
                f"{sum(item.is_duplicate for item in self.import_results)} existing/file duplicate(s), "
                f"and {sum(bool(item.error) for item in self.import_results)} invalid row(s)."
            )
            self.import_results = []
            await self.load_questions()
        except Exception as exc:
            self.import_message = f"Import failed after {inserted} added row(s): {exc}"

    @rx.event
    async def sync_from_drive(self):
        if not await self._require_admin():
            return
        if self.sync_loading:
            return
        self.sync_loading = True
        self.sync_message = ""
        self.sync_reasons = []
        yield
        try:
            report = sync_aptitude_questions()
            self.sync_message = (
                f"Drive sync complete: {report.added} added, "
                f"{report.updated} updated, {report.skipped} skipped."
            )
            self.sync_reasons = report.reasons or []
            await self.load_questions()
        except Exception as exc:
            self.sync_message = f"Drive sync failed: {exc}"
        finally:
            self.sync_loading = False

