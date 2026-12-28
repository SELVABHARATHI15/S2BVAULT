"""PDF merge page state."""

from dataclasses import dataclass

import reflex as rx

from s2bvault.services.pdf_merger import merge_pdfs, to_download_data_uri


@dataclass
class PdfFile:
    name: str = ""
    size_kb: float = 0.0


class PdfState(rx.State):
    uploaded_files: list[PdfFile] = []
    output_name: str = "merged"
    merge_message: str = ""
    download_url: str = ""
    is_merging: bool = False

    @rx.event
    def set_output_name(self, value: str):
        self.output_name = value

    @rx.event
    async def handle_upload(self, files: list[rx.UploadFile]):
        upload_dir = rx.get_upload_dir()
        existing_names = {f.name for f in self.uploaded_files}
        added = 0
        for file in files:
            if not file.filename or not file.filename.lower().endswith(".pdf"):
                continue
            data = await file.read()
            name = file.filename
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
            added += 1
        if self.uploaded_files and self.output_name == "merged":
            base = self.uploaded_files[0].name.rsplit(".", 1)[0]
            self.output_name = f"{base}_merged"
        if added:
            self.merge_message = f"Imported {added} PDF file(s). {len(self.uploaded_files)} total."
        else:
            self.merge_message = "No valid PDF files were selected."
        self.download_url = ""

    @rx.event
    def remove_file(self, name: str):
        upload_dir = rx.get_upload_dir()
        path = upload_dir / name
        if path.exists():
            path.unlink()
        self.uploaded_files = [f for f in self.uploaded_files if f.name != name]
        self.download_url = ""
        self.merge_message = f"{len(self.uploaded_files)} file(s) ready."

    @rx.event
    async def merge_and_prepare_download(self):
        if len(self.uploaded_files) < 1:
            self.merge_message = "Import at least one PDF to merge."
            return
        self.is_merging = True
        self.merge_message = "Merging PDFs..."
        yield

        try:
            upload_dir = rx.get_upload_dir()
            pdf_bytes_list = [
                (upload_dir / f.name).read_bytes() for f in self.uploaded_files
            ]
            merged = merge_pdfs(pdf_bytes_list)
            filename = self.output_name.strip() or "merged"
            if not filename.lower().endswith(".pdf"):
                filename += ".pdf"
            self.download_url = to_download_data_uri(merged)
            self.merge_message = f"Ready to download: {filename}"
        except Exception as exc:
            self.merge_message = f"Merge failed: {exc}"
            self.download_url = ""
        finally:
            self.is_merging = False

    @rx.event
    def clear_all(self):
        upload_dir = rx.get_upload_dir()
        for f in self.uploaded_files:
            path = upload_dir / f.name
            if path.exists():
                path.unlink()
        self.uploaded_files = []
        self.download_url = ""
        self.output_name = "merged"
        self.merge_message = "Cleared all files."
