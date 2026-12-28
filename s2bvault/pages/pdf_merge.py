"""PDF merge page — Teambase-style layout."""

import reflex as rx

from s2bvault.components.layout import (
    ACCENT,
    ACCENT_BG,
    ACCENT_TEXT,
    BORDER,
    BORDER_STRONG,
    CARD_BG,
    MUTED,
    TEXT,
    action_button,
    app_shell,
    detail_panel,
    empty_panel,
    info_row,
    section_title,
    ui_card,
)
from s2bvault.state.pdf import PdfState
from s2bvault.state.theme import ThemeState


def uploaded_file_row(file: rx.Var) -> rx.Component:
    return rx.hstack(
        rx.center(
            rx.icon("file-text", size=16, color="#993C1D"),
            width="36px",
            height="36px",
            background="#FAECE7",
            border_radius="8px",
        ),
        rx.vstack(
            rx.text(file.name, font_size="13px", font_weight="500", color=TEXT),
            rx.text(f"{file.size_kb} KB", font_size="11px", color=MUTED),
            spacing="0",
            align="start",
        ),
        rx.spacer(),
        rx.icon_button(
            rx.icon("x", size=14),
            on_click=lambda: PdfState.remove_file(file.name),
            size="1",
            variant="ghost",
            color_scheme="red",
        ),
        width="100%",
        padding="10px 12px",
        border=BORDER,
        border_radius="8px",
        background=CARD_BG,
        margin_bottom="6px",
    )


def pdf_main() -> rx.Component:
    return rx.vstack(
        ui_card(
            rx.text("1. Import PDFs", font_size="14px", font_weight="500", color=TEXT, margin_bottom="12px"),
            rx.upload(
                rx.vstack(
                    rx.center(
                        rx.icon("upload", size=24, color=ACCENT),
                        width="50px",
                        height="50px",
                        background=ACCENT_BG,
                        border_radius="50%",
                        margin_bottom="8px",
                    ),
                    rx.text("Select PDF files", font_size="13px", font_weight="500", color=TEXT),
                    rx.text("Drag and drop or click to browse", font_size="11px", color=MUTED),
                    spacing="1",
                    align="center",
                ),
                id="pdf_upload",
                multiple=True,
                accept={"application/pdf": [".pdf"]},
                border=f"2px dashed {MUTED}",
                padding="2rem",
                border_radius="12px",
                width="100%",
                background=BG if False else CARD_BG,
            ),
            rx.hstack(
                action_button("Import Selected", "folder-open", primary=True, on_click=PdfState.handle_upload(rx.upload_files(upload_id="pdf_upload"))),
                spacing="2",
                margin_top="12px",
            ),
            padding="16px",
            margin_bottom="16px",
        ),
        ui_card(
            rx.text("2. Name & Download", font_size="14px", font_weight="500", color=TEXT, margin_bottom="12px"),
            rx.hstack(
                rx.text("Output filename", font_size="13px", color=MUTED, min_width="100px"),
                rx.input(
                    placeholder="merged_document",
                    value=PdfState.output_name,
                    on_change=PdfState.set_output_name,
                    flex="1",
                    size="2",
                    border=BORDER_STRONG,
                    border_radius="8px",
                ),
                rx.text(".pdf", font_size="13px", color=MUTED),
                spacing="2",
                align="center",
                width="100%",
                margin_bottom="12px",
            ),
            rx.hstack(
                action_button("Merge PDFs", "combine", primary=True, on_click=PdfState.merge_and_prepare_download, loading=PdfState.is_merging),
                rx.cond(
                    PdfState.download_url != "",
                    rx.link(
                        action_button("Download", "download", on_click=None),
                        download=PdfState.output_name + ".pdf",
                        href=PdfState.download_url,
                    ),
                ),
                action_button("Clear All", "trash-2", on_click=PdfState.clear_all),
                spacing="2",
                wrap="wrap",
            ),
            rx.cond(
                PdfState.merge_message != "",
                rx.text(PdfState.merge_message, font_size="12px", color=ACCENT_TEXT, margin_top="10px"),
            ),
            padding="16px",
        ),
        spacing="0",
        width="100%",
    )


def pdf_side_panel() -> rx.Component:
    return detail_panel(
        rx.box(
            rx.text("Imported files", font_size="16px", font_weight="500", color=TEXT, margin_bottom="4px"),
            rx.text(
                rx.cond(
                    PdfState.uploaded_files.length() > 0,
                    f"{PdfState.uploaded_files.length()} file(s) ready to merge",
                    "No files imported yet",
                ),
                font_size="13px",
                color=MUTED,
                margin_bottom="16px",
            ),
            padding="24px 20px 0",
            width="100%",
        ),
        rx.box(
            rx.cond(
                PdfState.uploaded_files.length() == 0,
                empty_panel("file-stack", "Import PDF files to see them listed here"),
                rx.box(
                    rx.foreach(PdfState.uploaded_files, uploaded_file_row),
                    padding="0 20px",
                    width="100%",
                ),
            ),
            flex="1",
            width="100%",
        ),
        rx.box(
            section_title("Tips"),
            info_row("info-circle", "Minimum", rx.text("Import at least one PDF")),
            info_row("list-ordered", "Order", rx.text("Files merge in list order")),
            info_row("download", "Output", rx.text("Set a custom filename before merging")),
            padding="16px 20px",
            width="100%",
            border_top=BORDER,
        ),
    )


def pdf_merge_page() -> rx.Component:
    return app_shell(
        active_path="/pdf-merge",
        title="PDF Merge",
        subtitle="Import PDF files, set an output name, merge them, and download",
        main_content=pdf_main(),
        right_panel=pdf_side_panel(),
        on_mount=ThemeState.load_theme_from_storage,
    )
