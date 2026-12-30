"""Authorized, user-scoped read-only database query helpers."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import Task
from app.models.knowledge import Document, Memory


async def query_user_resources(
    db: AsyncSession,
    user_id: str,
    resource_type: str,
    limit: int = 10,
) -> list[dict]:
    """Safely query only authorized resources belonging to user_id."""
    safe_limit = max(1, min(limit, 50))
    if resource_type == "tasks":
        res = await db.execute(
            select(Task).where(Task.user_id == user_id).order_by(Task.created_at.desc()).limit(safe_limit)
        )
        return [{"id": t.id, "title": t.title, "status": t.status} for t in res.scalars().all()]
    if resource_type == "documents":
        res = await db.execute(
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
            .limit(safe_limit)
        )
        return [
            {"id": d.id, "filename": d.original_filename, "status": d.status, "chunks": d.chunk_count}
            for d in res.scalars().all()
        ]
    if resource_type == "memories":
        res = await db.execute(
            select(Memory).where(Memory.user_id == user_id).order_by(Memory.updated_at.desc()).limit(safe_limit)
        )
        return [{"id": m.id, "category": m.category, "content": m.content} for m in res.scalars().all()]
    raise ValueError(f"Unsupported resource_type '{resource_type}'. Must be tasks, documents, or memories.")
