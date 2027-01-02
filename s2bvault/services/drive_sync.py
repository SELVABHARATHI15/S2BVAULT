"""Read-only Google Drive spreadsheet sync for aptitude questions."""

from dataclasses import dataclass, field
from io import BytesIO
import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google.auth.exceptions import GoogleAuthError
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload
from pymongo.errors import DuplicateKeyError

from s2bvault.database import aptitude_questions_collection, utc_now
from s2bvault.services.aptitude_import import (
    MAX_IMPORT_BYTES,
    AptitudeImportResult,
    OPTION_KEYS,
    parse_aptitude_file,
    question_key,
)

load_dotenv()

READ_ONLY_SCOPE = "https://www.googleapis.com/auth/drive.readonly"
SHEET_MIME_TYPE = "application/vnd.google-apps.spreadsheet"
XLSX_MIME_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
DOWNLOAD_CHUNK_SIZE = 256 * 1024


@dataclass
class DriveSyncReport:
    added: int = 0
    updated: int = 0
    skipped: int = 0
    reasons: list[str] = field(default_factory=list)


def _get_drive_service():
    credentials_value = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    if not credentials_value:
        raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON is not configured.")
    try:
        if credentials_value.startswith("{"):
            credentials = Credentials.from_service_account_info(
                json.loads(credentials_value), scopes=[READ_ONLY_SCOPE]
            )
        else:
            credential_path = Path(credentials_value).expanduser()
            credentials = Credentials.from_service_account_file(
                str(credential_path), scopes=[READ_ONLY_SCOPE]
            )
    except (json.JSONDecodeError, OSError, ValueError, GoogleAuthError) as exc:
        raise RuntimeError(
            "Could not load GOOGLE_SERVICE_ACCOUNT_JSON; provide service account JSON or a readable JSON file path."
        ) from exc
    return build("drive", "v3", credentials=credentials, cache_discovery=False)


def _download_request(request) -> bytes:
    output = BytesIO()
    downloader = MediaIoBaseDownload(
        output, request, chunksize=DOWNLOAD_CHUNK_SIZE
    )
    done = False
    while not done:
        _, done = downloader.next_chunk()
        if output.tell() > MAX_IMPORT_BYTES:
            raise ValueError("Drive spreadsheet exceeds the 2 MB limit.")
    return output.getvalue()


def _download_spreadsheet(drive, file_id: str) -> bytes:
    try:
        metadata = (
            drive.files()
            .get(fileId=file_id, fields="name,mimeType,size", supportsAllDrives=True)
            .execute()
        )
        name = metadata.get("name", "")
        mime_type = metadata.get("mimeType", "")
        if mime_type == SHEET_MIME_TYPE:
            request = drive.files().export(fileId=file_id, mimeType=XLSX_MIME_TYPE)
        elif mime_type == XLSX_MIME_TYPE or name.casefold().endswith(".xlsx"):
            declared_size = int(metadata.get("size", 0))
            if declared_size > MAX_IMPORT_BYTES:
                raise ValueError("Drive spreadsheet exceeds the 2 MB limit.")
            request = drive.files().get_media(
                fileId=file_id, supportsAllDrives=True
            )
        else:
            raise ValueError(
                "APTITUDE_FILE_ID must refer to a Google Sheet or an uploaded .xlsx file."
            )
        return _download_request(request)
    except HttpError as exc:
        status = getattr(getattr(exc, "resp", None), "status", "unknown")
        if status == 403:
            reason = "access denied; share the spreadsheet with the service account as a viewer"
        elif status == 404:
            reason = "file not found; check APTITUDE_FILE_ID and Drive permissions"
        else:
            reason = f"Drive API request failed (HTTP {status})"
        raise RuntimeError(reason) from exc


def _question_document(item: AptitudeImportResult, now) -> dict[str, Any]:
    topic = item.topic.strip()
    question = item.question.strip()
    options = item.options or {}
    return {
        "topic": topic,
        "topic_key": topic.casefold(),
        "question": question,
        "question_key": question.casefold(),
        "options": {letter: options.get(letter, "") for letter in OPTION_KEYS},
        "answer": item.answer,
        "explanation": item.explanation,
        "updated_at": now,
    }


def sync_aptitude_questions() -> DriveSyncReport:
    """Synchronize one configured Drive spreadsheet without deleting app data."""
    file_id = os.getenv("APTITUDE_FILE_ID", "").strip()
    if not file_id:
        raise RuntimeError("APTITUDE_FILE_ID is not configured.")
    data = _download_spreadsheet(_get_drive_service(), file_id)
    parsed = parse_aptitude_file(data, "drive_sync.xlsx", [])
    report = DriveSyncReport()
    collection = aptitude_questions_collection()
    now = utc_now()

    for row_number, item in enumerate(parsed, start=2):
        if item.error:
            report.skipped += 1
            report.reasons.append(item.error)
            continue
        if item.is_duplicate:
            report.skipped += 1
            report.reasons.append(
                f"Row {row_number}: duplicate topic/question in the spreadsheet."
            )
            continue

        document = _question_document(item, now)
        topic_key, question_key_value = question_key(
            document["topic"], document["question"]
        )
        query = {"topic_key": topic_key, "question_key": question_key_value}
        existing = collection.find_one(query)
        if existing:
            fields = {
                key: document[key]
                for key in ("topic", "question", "options", "answer", "explanation")
            }
            if all(
                existing.get(key, {} if key == "options" else "") == value
                for key, value in fields.items()
            ):
                report.skipped += 1
                report.reasons.append(f"Row {row_number}: unchanged.")
                continue
            collection.update_one(query, {"$set": document})
            report.updated += 1
            continue

        document["created_at"] = now
        try:
            collection.insert_one(document)
            report.added += 1
        except DuplicateKeyError:
            document.pop("created_at", None)
            collection.update_one(query, {"$set": document})
            report.updated += 1
            report.reasons.append(
                f"Row {row_number}: matching question appeared during sync and was updated."
            )
    return report
