"""Documents (RAG), Memory, and Generated Reports routes."""

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.database.session import get_db
from app.memory.manager import create_memory, delete_memory, list_memories, update_memory
from app.models.knowledge import Document, GeneratedReport
from app.models.user import User
from app.rag.pipeline import delete_user_document, process_uploaded_document, query_user_documents
from app.schemas.knowledge import (
    DocumentQueryRequest,
    DocumentResponse,
    MemoryCreateRequest,
    MemoryResponse,
    MemoryUpdateRequest,
    ReportResponse,
)

router = APIRouter(prefix="/api", tags=["Knowledge & Reports"])


# --- Documents (RAG) ---
@router.post("/documents/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        doc = await process_uploaded_document(db, current_user.id, file)
        return DocumentResponse.model_validate(doc)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/documents", response_model=list[DocumentResponse])
async def list_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Document).where(Document.user_id == current_user.id).order_by(Document.created_at.desc())
    )
    return [DocumentResponse.model_validate(d) for d in res.scalars().all()]


@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Document).where(Document.id == document_id, Document.user_id == current_user.id)
    )
    doc = res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return DocumentResponse.model_validate(doc)


@router.post("/documents/query")
async def query_documents(
    payload: DocumentQueryRequest,
    current_user: User = Depends(get_current_user),
):
    results = query_user_documents(
        user_id=current_user.id,
        query=payload.query,
        top_k=payload.top_k,
        document_id=payload.document_id,
    )
    return {"query": payload.query, "results": results}


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    deleted = await delete_user_document(db, current_user.id, document_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return {"message": "Document deleted"}


# --- Memory ---
@router.get("/memory", response_model=list[MemoryResponse])
async def get_memories(
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items = await list_memories(db, current_user.id, search=search)
    return [MemoryResponse.model_validate(m) for m in items]


@router.post("/memory", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
async def add_memory(
    payload: MemoryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    mem = await create_memory(
        db=db,
        user_id=current_user.id,
        content=payload.content,
        category=payload.category,
        source="user",
        importance=payload.importance,
    )
    return MemoryResponse.model_validate(mem)


@router.patch("/memory/{memory_id}", response_model=MemoryResponse)
async def patch_memory(
    memory_id: str,
    payload: MemoryUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    mem = await update_memory(
        db=db,
        user_id=current_user.id,
        memory_id=memory_id,
        content=payload.content,
        category=payload.category,
        importance=payload.importance,
    )
    if not mem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    return MemoryResponse.model_validate(mem)


@router.delete("/memory/{memory_id}")
async def remove_memory(
    memory_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    deleted = await delete_memory(db, current_user.id, memory_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    return {"message": "Memory deleted"}


# --- Reports ---
@router.get("/reports", response_model=list[ReportResponse])
async def list_reports(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(GeneratedReport)
        .where(GeneratedReport.user_id == current_user.id)
        .order_by(GeneratedReport.created_at.desc())
    )
    return [ReportResponse.model_validate(r) for r in res.scalars().all()]


@router.get("/reports/{report_id}", response_model=ReportResponse)
async def get_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(GeneratedReport).where(
            GeneratedReport.id == report_id, GeneratedReport.user_id == current_user.id
        )
    )
    rep = res.scalar_one_or_none()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    return ReportResponse.model_validate(rep)


@router.get("/reports/{report_id}/download")
async def download_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(GeneratedReport).where(
            GeneratedReport.id == report_id, GeneratedReport.user_id == current_user.id
        )
    )
    rep = res.scalar_one_or_none()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    pdf_path = Path(rep.pdf_path)
    if not pdf_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF file not found on disk")
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"{rep.title[:40].replace(' ', '_')}.pdf",
    )
