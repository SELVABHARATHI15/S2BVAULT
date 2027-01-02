from io import BytesIO
import os
import unittest
from unittest.mock import patch

import pandas as pd

from s2bvault.services.drive_sync import (
    READ_ONLY_SCOPE,
    _download_spreadsheet,
    sync_aptitude_questions,
)


HEADERS = [
    "topic",
    "question",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "option_e",
    "answer",
    "explanation",
]


def workbook_bytes(rows: list[list[str]]) -> bytes:
    buffer = BytesIO()
    pd.DataFrame(rows, columns=HEADERS).to_excel(buffer, index=False)
    return buffer.getvalue()


class FakeCollection:
    def __init__(self, documents):
        self.documents = {
            (doc["topic_key"], doc["question_key"]): dict(doc)
            for doc in documents
        }

    def find_one(self, query):
        return self.documents.get((query["topic_key"], query["question_key"]))

    def insert_one(self, document):
        key = (document["topic_key"], document["question_key"])
        if key in self.documents:
            raise AssertionError("The service should update matching rows.")
        self.documents[key] = dict(document)

    def update_one(self, query, update):
        self.documents[(query["topic_key"], query["question_key"])].update(
            update["$set"]
        )


class DriveSyncTests(unittest.TestCase):
    def test_sync_adds_updates_and_skips_duplicates_without_deleting(self):
        existing = {
            "topic": "Arithmetic",
            "topic_key": "arithmetic",
            "question": "Existing question",
            "question_key": "existing question",
            "options": {"A": "old", "B": "new", "C": "", "D": "", "E": ""},
            "answer": "A",
            "explanation": "old explanation",
        }
        collection = FakeCollection([existing])
        rows = [
            [
                "Arithmetic",
                "Existing question",
                "one",
                "two",
                "",
                "",
                "",
                "B",
                "updated explanation",
            ],
            ["Logic", "New question", "one", "two", "", "", "", "A", "new"],
            ["Logic", "New question", "one", "two", "", "", "", "A", "duplicate"],
        ]

        with (
            patch.dict(os.environ, {"APTITUDE_FILE_ID": "file-id"}),
            patch("s2bvault.services.drive_sync._get_drive_service"),
            patch(
                "s2bvault.services.drive_sync._download_spreadsheet",
                return_value=workbook_bytes(rows),
            ),
            patch(
                "s2bvault.services.drive_sync.aptitude_questions_collection",
                return_value=collection,
            ),
        ):
            report = sync_aptitude_questions()

        self.assertEqual((report.added, report.updated, report.skipped), (1, 1, 1))
        self.assertEqual(collection.documents[("arithmetic", "existing question")]["answer"], "B")
        self.assertIn(("logic", "new question"), collection.documents)
        self.assertTrue(any("duplicate" in reason for reason in report.reasons))
        self.assertEqual(READ_ONLY_SCOPE, "https://www.googleapis.com/auth/drive.readonly")

    def test_downloads_google_sheets_as_xlsx_and_uploaded_xlsx_directly(self):
        for metadata, method, expected_kwargs in [
            (
                {"name": "sheet", "mimeType": "application/vnd.google-apps.spreadsheet"},
                "export",
                {"fileId": "id", "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
            ),
            (
                {
                    "name": "questions.xlsx",
                    "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    "size": "200",
                },
                "get_media",
                {"fileId": "id", "supportsAllDrives": True},
            ),
        ]:
            class FakeFiles:
                def get(self, **kwargs):
                    class Request:
                        def execute(self):
                            return metadata

                    return Request()

                def export(self, **kwargs):
                    calls["export"] = kwargs
                    return object()

                def get_media(self, **kwargs):
                    calls["get_media"] = kwargs
                    return object()

            calls = {}
            drive = type("FakeDrive", (), {"files": lambda self: FakeFiles()})()
            with patch(
                "s2bvault.services.drive_sync._download_request",
                return_value=b"xlsx",
            ) as download:
                result = _download_spreadsheet(drive, "id")

            self.assertEqual(result, b"xlsx")
            self.assertEqual(calls[method], expected_kwargs)
            download.assert_called_once()


if __name__ == "__main__":
    unittest.main()
