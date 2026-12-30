"""Document, Memory, and Report schemas."""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_type: str
    file_size_bytes: int
    status: str
    chunk_count: int
    extracted_preview: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentQueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=2000)
    document_id: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=15)


class MemoryCreateRequest(BaseModel):
    content: str = Field(..., min_length=2, max_length=2000)
    category: str = Field(default="fact", pattern="^(preference|fact|interaction)$")
    importance: int = Field(default=5, ge=1, le=10)


class MemoryUpdateRequest(BaseModel):
    content: Optional[str] = Field(None, min_length=2, max_length=2000)
    category: Optional[str] = Field(None, pattern="^(preference|fact|interaction)$")
    importance: Optional[int] = Field(None, ge=1, le=10)


class MemoryResponse(BaseModel):
    id: str
    category: str
    content: str
    source: str
    importance: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ReportResponse(BaseModel):
    id: str
    task_id: Optional[str] = None
    title: str
    executive_summary: str
    content_json: dict[str, Any]
    sources: Optional[list[dict[str, Any]]] = None
    created_at: datetime

    model_config = {"from_attributes": True}
