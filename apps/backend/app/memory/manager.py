"""User-isolated long-term and semantic memory manager."""

from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.memory.vector_store import vector_store
from app.models.knowledge import Memory

MEMORY_COLLECTION = "user_memories"


async def create_memory(
    db: AsyncSession,
    user_id: str,
    content: str,
    category: str = "fact",
    source: str = "user",
    importance: int = 5,
) -> Memory:
    mem = Memory(
        user_id=user_id,
        category=category,
        content=content.strip(),
        source=source,
        importance=importance,
    )
    db.add(mem)
    await db.commit()
    await db.refresh(mem)

    try:
        vector_store.upsert_texts(
            collection_name=MEMORY_COLLECTION,
            ids=[mem.id],
            texts=[mem.content],
            metadatas=[{"user_id": user_id, "category": category, "memory_id": mem.id}],
        )
    except Exception:
        # Vector indexing is best-effort; SQL record remains authoritative
        pass

    return mem


async def list_memories(db: AsyncSession, user_id: str, search: Optional[str] = None) -> list[Memory]:
    stmt = select(Memory).where(Memory.user_id == user_id).order_by(Memory.updated_at.desc())
    if search:
        stmt = stmt.where(Memory.content.ilike(f"%{search}%"))
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def update_memory(
    db: AsyncSession,
    user_id: str,
    memory_id: str,
    content: Optional[str] = None,
    category: Optional[str] = None,
    importance: Optional[int] = None,
) -> Optional[Memory]:
    res = await db.execute(select(Memory).where(Memory.id == memory_id, Memory.user_id == user_id))
    mem = res.scalar_one_or_none()
    if not mem:
        return None
    if content is not None:
        mem.content = content.strip()
    if category is not None:
        mem.category = category
    if importance is not None:
        mem.importance = importance
    await db.commit()
    await db.refresh(mem)

    try:
        vector_store.upsert_texts(
            collection_name=MEMORY_COLLECTION,
            ids=[mem.id],
            texts=[mem.content],
            metadatas=[{"user_id": user_id, "category": mem.category, "memory_id": mem.id}],
        )
    except Exception:
        pass
    return mem


async def delete_memory(db: AsyncSession, user_id: str, memory_id: str) -> bool:
    res = await db.execute(select(Memory).where(Memory.id == memory_id, Memory.user_id == user_id))
    mem = res.scalar_one_or_none()
    if not mem:
        return False
    await db.delete(mem)
    await db.commit()
    try:
        vector_store.delete_by_metadata(MEMORY_COLLECTION, {"memory_id": memory_id})
    except Exception:
        pass
    return True


async def retrieve_relevant_memories(db: AsyncSession, user_id: str, query: str, top_k: int = 5) -> list[dict]:
    try:
        results = vector_store.query_user_texts(
            collection_name=MEMORY_COLLECTION,
            user_id=user_id,
            query=query,
            top_k=top_k,
        )
        if results:
            return results
    except Exception:
        pass

    # Fallback to recent SQL memories for this user only
    memories = await list_memories(db, user_id)
    return [
        {"id": m.id, "content": m.content, "metadata": {"category": m.category, "user_id": user_id}}
        for m in memories[:top_k]
    ]
