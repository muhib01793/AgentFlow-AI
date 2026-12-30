"""Analytics and real-time WebSocket execution monitoring routes."""

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token, get_current_user
from app.database.session import get_db
from app.models.agent import AgentExecution, Task, ToolExecution
from app.models.chat import Conversation
from app.models.knowledge import Document, GeneratedReport, Memory
from app.models.user import User
from app.services.ws_manager import ws_manager

router = APIRouter(tags=["Analytics & Monitoring"])


@router.get("/api/analytics/overview")
async def analytics_overview(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    uid = current_user.id
    tasks_total = (await db.execute(select(func.count(Task.id)).where(Task.user_id == uid))).scalar() or 0
    tasks_completed = (
        await db.execute(select(func.count(Task.id)).where(Task.user_id == uid, Task.status == "completed"))
    ).scalar() or 0
    tasks_failed = (
        await db.execute(select(func.count(Task.id)).where(Task.user_id == uid, Task.status == "failed"))
    ).scalar() or 0
    conv_count = (
        await db.execute(select(func.count(Conversation.id)).where(Conversation.user_id == uid))
    ).scalar() or 0
    doc_count = (
        await db.execute(select(func.count(Document.id)).where(Document.user_id == uid))
    ).scalar() or 0
    mem_count = (
        await db.execute(select(func.count(Memory.id)).where(Memory.user_id == uid))
    ).scalar() or 0
    report_count = (
        await db.execute(select(func.count(GeneratedReport.id)).where(GeneratedReport.user_id == uid))
    ).scalar() or 0

    return {
        "tasks_total": tasks_total,
        "tasks_completed": tasks_completed,
        "tasks_failed": tasks_failed,
        "conversations": conv_count,
        "documents": doc_count,
        "memories": mem_count,
        "reports": report_count,
    }


@router.get("/api/analytics/agents")
async def analytics_agents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AgentExecution.agent_name, func.count(AgentExecution.id))
        .where(AgentExecution.user_id == current_user.id)
        .group_by(AgentExecution.agent_name)
    )
    tool_res = await db.execute(
        select(ToolExecution.tool_name, func.count(ToolExecution.id))
        .where(ToolExecution.user_id == current_user.id)
        .group_by(ToolExecution.tool_name)
    )
    return {
        "agent_usage": [{"name": name, "count": count} for name, count in res.all()],
        "tool_usage": [{"name": name, "count": count} for name, count in tool_res.all()],
    }


@router.get("/api/analytics/tasks")
async def analytics_tasks(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Task.status, func.count(Task.id))
        .where(Task.user_id == current_user.id)
        .group_by(Task.status)
    )
    return {"by_status": [{"status": st, "count": cnt} for st, cnt in res.all()]}


@router.websocket("/ws/executions")
async def websocket_executions(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = decode_access_token(token)
        user_id = payload["sub"]
    except Exception:
        await websocket.close(code=4001)
        return

    await ws_manager.connect(user_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(user_id, websocket)
