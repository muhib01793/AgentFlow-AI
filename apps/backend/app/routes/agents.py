"""Agent and Workflow management routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.agent import Agent, AgentExecution, Workflow, WorkflowRun
from app.models.user import User
from app.schemas.task import AgentResponse, WorkflowCreateRequest, WorkflowResponse

router = APIRouter(prefix="/api", tags=["Agents & Workflows"])


@router.get("/agents", response_model=list[AgentResponse])
async def list_agents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Agent).order_by(Agent.name.asc()))
    return [AgentResponse.model_validate(a) for a in res.scalars().all()]


@router.get("/agents/executions")
async def list_agent_executions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AgentExecution)
        .where(AgentExecution.user_id == current_user.id)
        .order_by(AgentExecution.created_at.desc())
        .limit(50)
    )
    rows = res.scalars().all()
    return [
        {
            "id": r.id,
            "task_id": r.task_id,
            "agent_name": r.agent_name,
            "status": r.status,
            "input_summary": r.input_summary,
            "output_summary": r.output_summary,
            "duration_ms": r.duration_ms,
            "error_message": r.error_message,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = res.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    return AgentResponse.model_validate(agent)


@router.post("/workflows", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    payload: WorkflowCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    wf = Workflow(
        user_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        graph_definition=payload.graph_definition,
    )
    db.add(wf)
    await db.commit()
    await db.refresh(wf)
    return WorkflowResponse.model_validate(wf)


@router.get("/workflows", response_model=list[WorkflowResponse])
async def list_workflows(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Workflow)
        .where((Workflow.user_id == current_user.id) | (Workflow.is_template == True))  # noqa: E712
        .order_by(Workflow.created_at.desc())
    )
    return [WorkflowResponse.model_validate(w) for w in res.scalars().all()]


@router.get("/workflows/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Workflow).where(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
    )
    wf = res.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow not found")
    return WorkflowResponse.model_validate(wf)


@router.get("/workflows/{workflow_id}/runs")
async def list_workflow_runs(
    workflow_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(WorkflowRun)
        .where(WorkflowRun.user_id == current_user.id)
        .order_by(WorkflowRun.started_at.desc())
        .limit(30)
    )
    runs = res.scalars().all()
    return [
        {
            "id": r.id,
            "workflow_id": r.workflow_id,
            "task_id": r.task_id,
            "status": r.status,
            "current_node": r.current_node,
            "step_count": r.step_count,
            "duration_ms": r.duration_ms,
            "error_message": r.error_message,
            "started_at": r.started_at,
            "completed_at": r.completed_at,
        }
        for r in runs
    ]
