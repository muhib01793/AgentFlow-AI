"""RAG Document Intelligence pipeline: upload, extract, chunk, embed, and user-isolated retrieval."""

import os
import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.memory.vector_store import vector_store
from app.models.knowledge import Document
from app.tools.file_reader import ALLOWED_EXTENSIONS, extract_text_from_file

DOC_COLLECTION = "user_documents"


def sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "document.txt")
    return re.sub(r"[^a-zA-Z0-9._-]", "_", base)[:150]


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    if not text.strip():
        return []
    chunks: list[str] = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + chunk_size, length)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(end - overlap, start + 1)
    return chunks


async def process_uploaded_document(
    db: AsyncSession,
    user_id: str,
    upload_file: UploadFile,
) -> Document:
    original_name = sanitize_filename(upload_file.filename or "upload.txt")
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: PDF, TXT, DOCX.")

    content_bytes = await upload_file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content_bytes) > max_bytes:
        raise ValueError(f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.")
    if len(content_bytes) == 0:
        raise ValueError("Uploaded file is empty.")

    user_dir = Path(settings.UPLOAD_DIR) / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex[:12]}_{original_name}"
    storage_path = user_dir / stored_name
    storage_path.write_bytes(content_bytes)

    doc = Document(
        user_id=user_id,
        filename=stored_name,
        original_filename=original_name,
        file_type=ext.lstrip("."),
        file_size_bytes=len(content_bytes),
        storage_path=str(storage_path),
        status="processing",
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    try:
        extracted = extract_text_from_file(str(storage_path))
        chunks = chunk_text(extracted)
        if chunks:
            ids = [f"{doc.id}_chunk_{i}" for i in range(len(chunks))]
            metadatas = [
                {
                    "user_id": user_id,
                    "document_id": doc.id,
                    "filename": original_name,
                    "chunk_index": i,
                }
                for i in range(len(chunks))
            ]
            vector_store.upsert_texts(DOC_COLLECTION, ids=ids, texts=chunks, metadatas=metadatas)

        doc.chunk_count = len(chunks)
        doc.extracted_preview = extracted[:1000]
        doc.status = "ready"
    except Exception as exc:
        doc.status = "failed"
        doc.error_message = str(exc)

    await db.commit()
    await db.refresh(doc)
    return doc


def query_user_documents(
    user_id: str,
    query: str,
    top_k: int = 5,
    document_id: Optional[str] = None,
) -> list[dict]:
    extra = {"document_id": document_id} if document_id else None
    return vector_store.query_user_texts(
        collection_name=DOC_COLLECTION,
        user_id=user_id,
        query=query,
        top_k=top_k,
        extra_where=extra,
    )


async def delete_user_document(db: AsyncSession, user_id: str, document_id: str) -> bool:
    res = await db.execute(select(Document).where(Document.id == document_id, Document.user_id == user_id))
    doc = res.scalar_one_or_none()
    if not doc:
        return False

    try:
        vector_store.delete_by_metadata(DOC_COLLECTION, {"document_id": document_id})
    except Exception:
        pass

    try:
        path = Path(doc.storage_path)
        if path.exists():
            path.unlink()
    except Exception:
        pass

    await db.delete(doc)
    await db.commit()
    return True
