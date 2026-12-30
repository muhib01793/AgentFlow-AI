"""Task, Agent, and Workflow schemas."""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field


class TaskCreateRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    goal: str = Field(..., min_length=3, max_length=5000)
    requires_approval: bool = False
    model_name: Optional[str] = None


class TaskApprovalRequest(BaseModel):
    approved: bool
    comment: Optional[str] = None


class TaskResponse(BaseModel):
    id: str
    title: str
    goal: str
    status: str
    execution_plan: Optional[list[dict[str, Any]]] = None
    final_output: Optional[str] = None
    sources: Optional[list[dict[str, Any]]] = None
    error_message: Optional[str] = None
    requires_approval: bool
    approval_status: Optional[str] = None
    thread_id: str
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AgentResponse(BaseModel):
    id: str
    name: str
    role: str
    description: str
    allowed_tools: list[str]
    is_active: bool
    config: dict[str, Any]

    model_config = {"from_attributes": True}


class WorkflowCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: str = ""
    graph_definition: dict[str, Any] = Field(default_factory=dict)


class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: str
    graph_definition: dict[str, Any]
    is_template: bool
    created_at: datetime

    model_config = {"from_attributes": True}
