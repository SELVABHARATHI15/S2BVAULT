"""PDF merge utilities."""

import base64
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def merge_pdfs(pdf_bytes_list: list[bytes]) -> bytes:
    writer = PdfWriter()
    for pdf_bytes in pdf_bytes_list:
        reader = PdfReader(BytesIO(pdf_bytes))
        for page in reader.pages:
            writer.add_page(page)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def merge_pdfs_from_paths(paths: list[Path]) -> bytes:
    return merge_pdfs([path.read_bytes() for path in paths])


def to_download_data_uri(pdf_bytes: bytes) -> str:
    encoded = base64.b64encode(pdf_bytes).decode("utf-8")
    return f"data:application/pdf;base64,{encoded}"
