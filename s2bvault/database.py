"""MongoDB connection and helpers."""

import os
from datetime import datetime, timezone
from typing import Any

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

load_dotenv()

_client: MongoClient | None = None
ENVIRONMENT = os.getenv("ENVIRONMENT", os.getenv("REFLEX_ENV", "development")).strip().lower()
IS_PRODUCTION = ENVIRONMENT in {"production", "prod"}


def get_client() -> MongoClient:
    global _client
    if _client is None:
        uri = os.getenv("MONGODB_URI")
        if IS_PRODUCTION and (not uri or not uri.strip()):
            raise RuntimeError("MONGODB_URI is required in production.")
        if not uri:
            uri = "mongodb://localhost:27017"
        _client = MongoClient(uri, serverSelectionTimeoutMS=3000)
    return _client


def get_db() -> Database:
    name = os.getenv("MONGODB_DB", "s2bvault")
    return get_client()[name]


def commands_collection() -> Collection:
    return get_db()["commands"]


def aptitude_questions_collection() -> Collection:
    return get_db()["aptitude_questions"]


def aptitude_attempts_collection() -> Collection:
    return get_db()["aptitude_attempts"]


def math_sessions_collection() -> Collection:
    return get_db()["math_sessions"]


def ensure_aptitude_indexes() -> None:
    aptitude_questions_collection().create_index(
        [("topic_key", 1), ("question_key", 1)], unique=True
    )
    aptitude_questions_collection().create_index([("topic", 1), ("question", 1)])
    aptitude_attempts_collection().create_index([("attempted_at", -1)])
    aptitude_attempts_collection().create_index([("question_id", 1), ("attempted_at", -1)])
    math_sessions_collection().create_index([("completed_at", -1)])
    math_sessions_collection().create_index([("score", -1), ("completed_at", -1)])


DEFAULT_COMMANDS = [
    {
        "command": "ipconfig /all",
        "type": "network",
        "description": "Show full network adapter configuration including IP, DNS, and MAC.",
    },
    {
        "command": "ping google.com -n 4",
        "type": "network",
        "description": "Test connectivity to a host with four ICMP echo requests.",
    },
    {
        "command": "git status",
        "type": "git",
        "description": "Show modified, staged, and untracked files in the current repo.",
    },
    {
        "command": "git log --oneline -10",
        "type": "git",
        "description": "View the ten most recent commits in compact form.",
    },
    {
        "command": "tasklist",
        "type": "window",
        "description": "List all running processes on the system.",
    },
    {
        "command": "systeminfo",
        "type": "window",
        "description": "Display detailed Windows system configuration and patch level.",
    },
]


def ensure_indexes() -> None:
    coll = commands_collection()
    coll.create_index([("type", 1), ("created_at", -1)])
    coll.create_index([("created_at", -1)])


def seed_default_commands() -> int:
    """Insert starter commands when the vault is empty. Returns count inserted."""
    coll = commands_collection()
    if coll.count_documents({}) > 0:
        return 0
    now = utc_now()
    docs = [{**cmd, "created_at": now} for cmd in DEFAULT_COMMANDS]
    result = coll.insert_many(docs)
    return len(result.inserted_ids)


def ping_mongodb() -> bool:
    try:
        get_client().admin.command("ping")
        return True
    except Exception:
        return False


def serialize_doc(doc: dict[str, Any]) -> dict[str, Any]:
    if not doc:
        return doc
    result = dict(doc)
    if "_id" in result:
        result["id"] = str(result.pop("_id"))
    return result


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
