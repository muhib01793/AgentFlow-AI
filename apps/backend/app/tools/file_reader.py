"""Safe document text extraction for PDF, TXT, and DOCX files."""

import os
from pathlib import Path
from docx import Document as DocxDocument
from pypdf import PdfReader

from app.core.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


def extract_text_from_file(file_path: str, max_chars: int = 100_000) -> str:
    """Safely extract text from a validated PDF, TXT, or DOCX file inside UPLOAD_DIR."""
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    target = Path(file_path).resolve()

    if not str(target).startswith(str(upload_root)):
        raise PermissionError("Access denied: file path is outside the authorized upload directory.")
    if not target.exists() or not target.is_file():
        raise FileNotFoundError(f"File not found: {target.name}")

    ext = target.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}")

    if ext == ".txt":
        text = target.read_text(encoding="utf-8", errors="replace")
    elif ext == ".pdf":
        reader = PdfReader(str(target))
        pages = []
        for idx, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages.append(f"[Page {idx}]\n{page_text}")
        text = "\n\n".join(pages)
    elif ext == ".docx":
        doc = DocxDocument(str(target))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        text = "\n\n".join(paragraphs)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    return text[:max_chars]
