"""PDF merge page state."""

from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import tempfile

import reflex as rx

from s2bvault.services.pdf_merger import merge_pdfs
from s2bvault.state.auth import is_authenticated


@dataclass
class PdfFile:
    name: str = ""
    size_kb: float = 0.0


class PdfState(rx.State):
    uploaded_files: list[PdfFile] = []
    temp_dir: str = ""
    output_name: str = "merged"
    merge_message: str = ""
    download_url: str = ""
    is_merging: bool = False

    @rx.event
    def set_output_name(self, value: str):
        self.output_name = value

    def _ensure_temp_dir(self) -> Path:
        if not self.temp_dir:
            self.temp_dir = tempfile.mkdtemp(prefix="s2bvault-pdf-")
        temp_dir = Path(self.temp_dir)
        temp_dir.mkdir(parents=True, exist_ok=True)
        return temp_dir

    def _cleanup_temp_dir(self) -> None:
        if self.temp_dir:
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        self.temp_dir = ""

    def _safe_output_name(self) -> str:
        name = re.sub(r"\.pdf$", "", self.output_name.strip(), flags=re.I)
        name = re.sub(r"[^A-Za-z0-9_-]", "_", name)
        name = name.strip("._-")[:80]
        return name or "merged"

    @rx.event
    async def handle_upload(self, files: list[rx.UploadFile]):
        if not await is_authenticated(self):
            return
        upload_dir = self._ensure_temp_dir()
        existing_names = {f.name for f in self.uploaded_files}
        current_total = sum(int(f.size_kb * 1024) for f in self.uploaded_files)
        added = 0
        for file in files:
            if not file.filename or not file.filename.lower().endswith(".pdf"):
                continue
            declared_size = getattr(file, "size", None)
            if declared_size is not None and declared_size > 5 * 1024 * 1024:
                self.merge_message = "Rejected: each PDF must be 5 MB or smaller."
                continue
            data = await file.read()
            if len(data) > 5 * 1024 * 1024:
                self.merge_message = "Rejected: each PDF must be 5 MB or smaller."
                continue
            if not data.startswith(b"%PDF-"):
                self.merge_message = "Rejected: invalid PDF file signature."
                continue
            if current_total + len(data) > 20 * 1024 * 1024:
                self.merge_message = "Rejected: total PDF size cannot exceed 20 MB."
                continue
            safe_filename = re.sub(r"[^A-Za-z0-9_.-]", "_", Path(file.filename).name)
            if not safe_filename.lower().endswith(".pdf"):
                continue
            name = safe_filename
            if name in existing_names:
                stem, ext = name.rsplit(".", 1)
                counter = 2
                while f"{stem}_{counter}.{ext}" in existing_names:
                    counter += 1
                name = f"{stem}_{counter}.{ext}"
            path = upload_dir / name
            path.write_bytes(data)
            self.uploaded_files.append(
                PdfFile(name=name, size_kb=round(len(data) / 1024, 1))
            )
            existing_names.add(name)
            current_total += len(data)
            added += 1
        if self.uploaded_files and self.output_name == "merged":
            base = self.uploaded_files[0].name.rsplit(".", 1)[0]
            self.output_name = f"{self._safe_output_name()}_{base}"
        if added:
            self.merge_message = f"Imported {added} PDF file(s). {len(self.uploaded_files)} total."
        elif self.merge_message == "":
            self.merge_message = "No valid PDF files were selected."
        self.download_url = ""

    @rx.event
    async def remove_file(self, name: str):
        if not await is_authenticated(self):
            return
        upload_dir = Path(self.temp_dir) if self.temp_dir else None
        if upload_dir is not None:
            path = upload_dir / name
            if path.exists():
                path.unlink()
        self.uploaded_files = [f for f in self.uploaded_files if f.name != name]
        self.download_url = ""
        self.merge_message = f"{len(self.uploaded_files)} file(s) ready."

    @rx.event
    async def merge_and_prepare_download(self):
        if not await is_authenticated(self):
            return
        if len(self.uploaded_files) < 1:
            self.merge_message = "Import at least one PDF to merge."
            return
        self.is_merging = True
        self.merge_message = "Merging PDFs..."
        yield

        try:
            upload_dir = Path(self.temp_dir)
            pdf_bytes_list = [
                (upload_dir / f.name).read_bytes() for f in self.uploaded_files
            ]
            merged = merge_pdfs(pdf_bytes_list)
            filename = f"{self._safe_output_name()}.pdf"
            self.merge_message = f"Ready to download: {filename}"
            self.uploaded_files = []
            self.download_url = ""
            self.output_name = "merged"
            self._cleanup_temp_dir()
            yield rx.download(data=merged, filename=filename, mime_type="application/pdf")
        except Exception as exc:
            self.merge_message = f"Merge failed: {exc}"
            self.download_url = ""
        finally:
            self.is_merging = False

    @rx.event
    async def clear_all(self):
        if not await is_authenticated(self):
            return
        self._cleanup_temp_dir()
        self.uploaded_files = []
        self.download_url = ""
        self.output_name = "merged"
        self.merge_message = "Cleared all files."
