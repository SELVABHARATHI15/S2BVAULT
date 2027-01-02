"""Command vault and AI agent state."""

from dataclasses import dataclass

import reflex as rx

from s2bvault.database import (
    commands_collection,
    ensure_indexes,
    ping_mongodb,
    seed_default_commands,
    serialize_doc,
    utc_now,
)
from s2bvault.services.ai_agent import (
    AI_PROVIDER,
    GROQ_MODEL,
    OLLAMA_MODEL,
    build_page_insight,
    chat_with_agent,
    check_ollama_available,
    generate_command_description,
    generate_command_tip,
    generate_welcome_message,
    get_ollama_status,
    get_suggested_prompts,
    select_relevant_commands,
)
from s2bvault.services.bulk_import import (
    ImportResult,
    filter_import_results,
    parse_import_file,
)
from s2bvault.state.auth import is_authenticated

COMMAND_TYPES = ["network", "git", "window"]


@dataclass
class CommandItem:
    id: str = ""
    command: str = ""
    type: str = ""
    description: str = ""
    ai_tip: str = ""


@dataclass
class ChatMessage:
    role: str = ""
    content: str = ""


@dataclass
class BulkImportItem:
    command: str = ""
    type: str = ""
    description: str = ""
    is_duplicate: bool = False
    error: str = ""


class CommandsState(rx.State):
    commands: list[CommandItem] = []
    filter_type: str = "all"
    db_connected: bool = False
    ollama_connected: bool = False
    ollama_model: str = GROQ_MODEL if AI_PROVIDER == "groq" else OLLAMA_MODEL

    new_command: str = ""
    new_type: str = "network"
    new_description: str = ""
    form_message: str = ""

    chat_input: str = ""
    chat_messages: list[ChatMessage] = []
    chat_loading: bool = False
    chat_initialized: bool = False

    ai_insight: str = ""
    ai_insight_loading: bool = False
    suggested_prompts: list[str] = []
    description_loading: bool = False
    tips_loading: bool = False

    search_query: str = ""
    selected_command_id: str = ""
    show_add_form: bool = False

    # Bulk import state
    show_import_form: bool = False
    import_results: list[BulkImportItem] = []
    import_loading: bool = False
    skip_duplicates: bool = True
    import_message: str = ""

    # Dynamic command types extracted from database
    available_types: list[str] = []

    @rx.var
    def display_commands(self) -> list[CommandItem]:
        q = self.search_query.lower().strip()
        if not q:
            return self.commands
        return [
            c
            for c in self.commands
            if q in c.command.lower()
            or q in c.description.lower()
            or q in c.type.lower()
        ]

    @rx.var
    def command_count(self) -> int:
        return len(self.commands)

    @rx.event
    def set_search_query(self, value: str):
        self.search_query = value

    @rx.event
    def select_command(self, command_id: str):
        self.selected_command_id = command_id

    @rx.event
    def clear_selection(self):
        self.selected_command_id = ""

    @rx.event
    def toggle_add_form(self):
        self.show_add_form = not self.show_add_form

    @rx.event
    def toggle_import_form(self):
        self.show_import_form = not self.show_import_form
        if self.show_import_form:
            self.import_results = []
            self.import_message = ""

    @rx.event
    def set_skip_duplicates(self, value: bool):
        self.skip_duplicates = value

    @rx.event
    def set_new_command(self, value: str):
        self.new_command = value

    @rx.event
    def set_new_type(self, value: str):
        self.new_type = value

    @rx.event
    def set_new_description(self, value: str):
        self.new_description = value

    @rx.event
    def set_filter_type(self, value: str):
        self.filter_type = value

    @rx.event
    def set_chat_input(self, value: str):
        self.chat_input = value

    async def on_load(self):
        if not await is_authenticated(self):
            return
        self.db_connected = ping_mongodb()
        self.ollama_model = GROQ_MODEL if AI_PROVIDER == "groq" else OLLAMA_MODEL
        ollama_status = await get_ollama_status()
        self.ollama_connected = ollama_status["connected"] and ollama_status["model_ready"]
        if self.db_connected:
            try:
                ensure_indexes()
                seed_default_commands()
            except Exception:
                pass
            await self.load_commands()
        self._update_ai_insights()
        if not self.chat_initialized:
            self.chat_initialized = True
            welcome = await generate_welcome_message(
                self._commands_data(), self.ollama_connected
            )
            self.chat_messages = [ChatMessage(role="assistant", content=welcome)]

    def _commands_data(self) -> list[dict[str, str]]:
        return [
            {"command": c.command, "type": c.type, "description": c.description}
            for c in self.commands
        ]

    def _update_ai_insights(self):
        data = self._commands_data()
        self.ai_insight = build_page_insight(
            data, self.ollama_connected, self.filter_type
        )
        self.suggested_prompts = get_suggested_prompts(data)

    @rx.event
    async def refresh_ai_insights(self):
        if not await is_authenticated(self):
            return
        self.ai_insight_loading = True
        yield
        try:
            self._update_ai_insights()
        finally:
            self.ai_insight_loading = False

    @rx.event
    async def load_command_tips(self):
        if not await is_authenticated(self):
            return
        if not self.commands or self.tips_loading:
            return
        self.tips_loading = True
        yield
        try:
            updated: list[CommandItem] = []
            for cmd in self.commands:
                tip = ""
                if len(updated) < 8:
                    tip = await generate_command_tip(
                        {
                            "command": cmd.command,
                            "type": cmd.type,
                            "description": cmd.description,
                        }
                    )
                updated.append(
                    CommandItem(
                        id=cmd.id,
                        command=cmd.command,
                        type=cmd.type,
                        description=cmd.description,
                        ai_tip=tip,
                    )
                )
            self.commands = updated
        finally:
            self.tips_loading = False

    async def load_commands(self):
        if not await is_authenticated(self):
            return
        try:
            coll = commands_collection()
            query = {}
            if self.filter_type != "all":
                query["type"] = self.filter_type
            docs = list(coll.find(query).sort("created_at", -1))
            self.commands = []
            types_set = set()
            for doc in docs:
                data = serialize_doc(doc)
                cmd_type = data.get("type", "")
                if cmd_type:
                    types_set.add(cmd_type)
                self.commands.append(
                    CommandItem(
                        id=data.get("id", ""),
                        command=data.get("command", ""),
                        type=data.get("type", ""),
                        description=data.get("description", ""),
                    )
                )
            # Update available types dynamically
            self.available_types = sorted(list(types_set))
            # If no types exist, use defaults
            if not self.available_types:
                self.available_types = COMMAND_TYPES.copy()
            self._update_ai_insights()
        except Exception as exc:
            self.form_message = f"Failed to load commands: {exc}"

    @rx.event
    async def set_filter(self, value: str):
        if not await is_authenticated(self):
            return
        self.filter_type = value
        await self.load_commands()

    @rx.event
    async def add_command(self):
        if not await is_authenticated(self):
            return
        if not self.db_connected:
            self.form_message = "MongoDB is offline. Start MongoDB and refresh the page."
            return
        if not self.new_command.strip():
            self.form_message = "Command is required."
            return
        if not self.new_type.strip():
            self.form_message = "Type is required."
            return
        try:
            doc = {
                "command": self.new_command.strip(),
                "type": self.new_type.strip().lower(),
                "description": self.new_description.strip(),
                "created_at": utc_now(),
            }
            commands_collection().insert_one(doc)
            self.new_command = ""
            self.new_description = ""
            self.form_message = "Command saved to vault."
            await self.load_commands()
        except Exception as exc:
            self.form_message = f"Save failed: {exc}"

    @rx.event
    async def delete_command(self, command_id: str):
        if not await is_authenticated(self):
            return
        if not self.db_connected:
            self.form_message = "MongoDB is offline. Cannot delete commands."
            return
        try:
            from bson import ObjectId

            commands_collection().delete_one({"_id": ObjectId(command_id)})
            if self.selected_command_id == command_id:
                self.selected_command_id = ""
            await self.load_commands()
        except Exception as exc:
            self.form_message = f"Delete failed: {exc}"

    @rx.event
    async def send_chat(self):
        if not await is_authenticated(self):
            return
        if not self.chat_input.strip() or self.chat_loading:
            return
        user_msg = self.chat_input.strip()
        self.chat_messages.append(ChatMessage(role="user", content=user_msg))
        self.chat_input = ""
        self.chat_loading = True
        yield

        try:
            commands_data = [
                {"command": c.command, "type": c.type, "description": c.description}
                for c in self.commands
            ]
            commands_data = select_relevant_commands(user_msg, commands_data, limit=20)
            history = [{"role": m.role, "content": m.content} for m in self.chat_messages[:-1]]
            reply = await chat_with_agent(user_msg, commands_data, history)
            self.chat_messages.append(ChatMessage(role="assistant", content=reply))
            self.ollama_connected = await check_ollama_available()
        except Exception as exc:
            self.chat_messages.append(
                ChatMessage(role="assistant", content=f"Something went wrong: {exc}")
            )
        finally:
            self.chat_loading = False

    @rx.event
    async def suggest_description(self):
        if not await is_authenticated(self):
            return
        if not self.new_command.strip() or self.description_loading:
            return
        self.description_loading = True
        yield
        try:
            desc = await generate_command_description(
                self.new_command.strip(), self.new_type
            )
            if desc:
                self.new_description = desc
                self.form_message = "AI suggested a description — edit if needed."
        except Exception as exc:
            self.form_message = f"Could not suggest description: {exc}"
        finally:
            self.description_loading = False

    @rx.event
    async def handle_chat_key(self, key: str):
        if key == "Enter" and self.chat_input.strip() and not self.chat_loading:
            async for _ in self.send_chat():
                yield

    @rx.event
    async def ask_quick_prompt(self, prompt: str):
        if self.chat_loading or not prompt.strip():
            return
        self.chat_input = prompt.strip()
        async for _ in self.send_chat():
            yield

    @rx.event
    async def refresh_insight(self):
        if not await is_authenticated(self):
            return
        self.ollama_connected = await check_ollama_available()
        async for _ in self.refresh_ai_insights():
            yield

    @rx.event
    async def copy_command(self, command: str):
        if not await is_authenticated(self):
            return
        self.form_message = f"Copied: {command}"
        return rx.set_clipboard(command)

    @rx.event
    async def handle_import_upload(self, files: list[rx.UploadFile]):
        if not await is_authenticated(self):
            return
        if not files or self.import_loading:
            return
        self.import_loading = True
        self.import_results = []
        self.import_message = ""
        yield

        try:
            file = files[0]
            if not file.filename:
                self.import_message = "No file selected."
                self.import_loading = False
                return

            data = await file.read()
            if len(data) > 2 * 1024 * 1024:
                self.import_message = "Import failed: file exceeds 2 MB limit."
                self.import_loading = False
                return
            existing_commands = self._commands_data()
            results = parse_import_file(data, file.filename, existing_commands)

            self.import_results = [
                BulkImportItem(
                    command=r.command,
                    type=r.type,
                    description=r.description,
                    is_duplicate=r.is_duplicate,
                    error=r.error,
                )
                for r in results
            ]

            valid_count = sum(1 for r in results if not r.error and not (r.is_duplicate and self.skip_duplicates))
            duplicate_count = sum(1 for r in results if r.is_duplicate)
            error_count = sum(1 for r in results if r.error)

            self.import_message = (
                f"Parsed {len(results)} row(s): {valid_count} to import, "
                f"{duplicate_count} duplicate(s), {error_count} error(s)."
            )
        except Exception as exc:
            self.import_message = f"Import failed: {exc}"
            self.import_results = []
        finally:
            self.import_loading = False

    @rx.event
    async def confirm_bulk_import(self):
        if not await is_authenticated(self):
            return
        if not self.import_results or not self.db_connected:
            self.import_message = "MongoDB is offline or no results to import."
            return

        valid_commands, errors = filter_import_results(
            [
                ImportResult(
                    command=r.command,
                    type=r.type,
                    description=r.description,
                    is_duplicate=r.is_duplicate,
                    error=r.error,
                )
                for r in self.import_results
            ],
            skip_duplicates=self.skip_duplicates,
        )

        if errors:
            self.import_message = f"Cannot import with errors: {', '.join(errors)}"
            return

        if not valid_commands:
            self.import_message = "No valid commands to import."
            return

        try:
            inserted = 0
            for cmd in valid_commands:
                doc = {
                    "command": cmd["command"],
                    "type": cmd["type"],
                    "description": cmd["description"],
                    "created_at": utc_now(),
                }
                commands_collection().insert_one(doc)
                inserted += 1

            self.import_message = f"Successfully imported {inserted} command(s)."
            self.import_results = []
            self.show_import_form = False
            await self.load_commands()
        except Exception as exc:
            self.import_message = f"Import failed: {exc}"
