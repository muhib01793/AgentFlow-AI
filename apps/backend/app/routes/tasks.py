"""Task Planning & Multi-Agent LangGraph Execution routes with Human-in-the-Loop approval."""

import time
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import normalize_gemini_model, settings
from app.core.security import get_current_user, rate_limit
from app.database.session import AsyncSessionLocal, get_db
from app.graph.workflow import build_agent_workflow
from app.models.agent import AgentExecution, Task, TaskExecution, ToolExecution, WorkflowRun
from app.models.knowledge import GeneratedReport
from app.models.user import User
from app.schemas.task import TaskApprovalRequest, TaskCreateRequest, TaskResponse

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


async def _persist_workflow_result(db: AsyncSession, task: Task, final_state: dict, elapsed_ms: float) -> None:
    task.execution_plan = final_state.get("plan")
    task.final_output = final_state.get("final_output")
    task.sources = final_state.get("sources")
    task.error_message = final_state.get("error")
    task.status = final_state.get("status", "completed")
    if task.status == "awaiting_approval":
        task.approval_status = "pending"
    elif task.status == "completed":
        task.completed_at = datetime.now(timezone.utc)

    # Record TaskExecution steps
    for step in final_state.get("plan") or []:
        db.add(
            TaskExecution(
                task_id=task.id,
                step_index=step.get("step_index", 0),
                step_title=step.get("title", "Step"),
                assigned_agent=step.get("agent", "supervisor"),
                status=step.get("status", "completed"),
                output_data={"summary": step.get("output_summary", "")},
            )
        )
        db.add(
            AgentExecution(
                user_id=task.user_id,
                task_id=task.id,
                agent_name=step.get("agent", "supervisor"),
                status=step.get("status", "completed"),
                input_summary=task.goal[:200],
                output_summary=step.get("output_summary", "")[:500],
            )
        )

    for tc in final_state.get("tool_calls") or []:
        db.add(
            ToolExecution(
                user_id=task.user_id,
                task_id=task.id,
                tool_name=tc.get("tool", "unknown"),
                status="success" if tc.get("success", True) else "failed",
                duration_ms=tc.get("duration_ms"),
                error_message=tc.get("error"),
            )
        )

    db.add(
        WorkflowRun(
            task_id=task.id,
            user_id=task.user_id,
            status=task.status,
            current_node=final_state.get("active_agent"),
            step_count=final_state.get("step_count", 0),
            duration_ms=round(elapsed_ms, 2),
            error_message=task.error_message,
            completed_at=task.completed_at,
        )
    )

    if final_state.get("report_pdf_path") and final_state.get("report_data"):
        rdata = final_state["report_data"]
        db.add(
            GeneratedReport(
                user_id=task.user_id,
                task_id=task.id,
                title=rdata.get("title", task.title),
                executive_summary=rdata.get("executive_summary", ""),
                content_json=rdata,
                sources=final_state.get("sources"),
                pdf_path=final_state["report_pdf_path"],
            )
        )

    await db.commit()


async def _run_task_background(task_id: str, initial_state: dict) -> None:
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(Task).where(Task.id == task_id))
        task = res.scalar_one_or_none()
        if not task or task.status == "cancelled":
            return

        task.status = "running"
        await db.commit()

        graph = build_agent_workflow()
        start = time.perf_counter()
        try:
            config = {"configurable": {"thread_id": task.thread_id}}
            final_state = await graph.ainvoke(initial_state, config=config)
            elapsed = (time.perf_counter() - start) * 1000
            await _persist_workflow_result(db, task, final_state, elapsed)
        except Exception as exc:
            task.status = "failed"
            task.error_message = str(exc)
            await db.commit()


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit(max_requests=20, window_seconds=60))],
)
async def create_task(
    payload: TaskCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    title = (payload.title or payload.goal[:80]).strip()
    task = Task(
        user_id=current_user.id,
        title=title,
        goal=payload.goal.strip(),
        status="pending",
        requires_approval=payload.requires_approval,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    initial_state = {
        "task_id": task.id,
        "user_id": current_user.id,
        "goal": task.goal,
        "model_name": normalize_gemini_model(payload.model_name, settings.GEMINI_MODEL),
        "requires_approval": payload.requires_approval,
        "approved": None,
        "step_count": 0,
        "max_steps": settings.MAX_WORKFLOW_STEPS,
    }
    background_tasks.add_task(_run_task_background, task.id, initial_state)
    return TaskResponse.model_validate(task)


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Task).where(Task.user_id == current_user.id).order_by(Task.created_at.desc())
    )
    return [TaskResponse.model_validate(t) for t in res.scalars().all()]


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Task).where(Task.id == task_id, Task.user_id == current_user.id))
    task = res.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return TaskResponse.model_validate(task)


@router.post("/{task_id}/approve", response_model=TaskResponse)
async def approve_task(
    task_id: str,
    payload: TaskApprovalRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Task).where(Task.id == task_id, Task.user_id == current_user.id))
    task = res.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.status != "awaiting_approval":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task is not awaiting approval")

    task.approval_status = "approved" if payload.approved else "rejected"
    task.status = "running"
    await db.commit()
    await db.refresh(task)

    resume_state = {
        "task_id": task.id,
        "user_id": current_user.id,
        "goal": task.goal,
        "requires_approval": True,
        "approved": payload.approved,
        "plan": task.execution_plan or [],
        "sources": task.sources or [],
        "step_count": 1,
        "max_steps": settings.MAX_WORKFLOW_STEPS,
    }
    background_tasks.add_task(_run_task_background, task.id, resume_state)
    return TaskResponse.model_validate(task)


@router.post("/{task_id}/cancel", response_model=TaskResponse)
async def cancel_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Task).where(Task.id == task_id, Task.user_id == current_user.id))
    task = res.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.status in ("completed", "cancelled"):
        return TaskResponse.model_validate(task)
    task.status = "cancelled"
    await db.commit()
    await db.refresh(task)
    return TaskResponse.model_validate(task)
