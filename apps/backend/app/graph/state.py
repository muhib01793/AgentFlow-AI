"""LangGraph shared workflow state definition."""

from typing import Any, Optional, TypedDict


class PlanStep(TypedDict, total=False):
    step_index: int
    title: str
    agent: str
    status: str  # pending, running, completed, failed, skipped
    depends_on: list[int]
    output_summary: str


class AgentFlowState(TypedDict, total=False):
    task_id: str
    user_id: str
    goal: str
    model_name: str
    requires_approval: bool
    approved: Optional[bool]
    plan: list[PlanStep]
    current_step_index: int
    step_count: int
    max_steps: int
    next_agent: str
    active_agent: str
    research_findings: list[dict[str, Any]]
    sources: list[dict[str, Any]]
    document_context: list[dict[str, Any]]
    analysis_insights: str
    report_data: Optional[dict[str, Any]]
    report_pdf_path: Optional[str]
    final_output: str
    error: Optional[str]
    status: str
    tool_calls: list[dict[str, Any]]
