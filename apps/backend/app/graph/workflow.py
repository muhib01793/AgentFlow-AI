"""LangGraph multi-agent stateful workflow engine with checkpointing and human-in-the-loop approval."""

import json
import time
from datetime import datetime, timezone
from typing import Any, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from app.core.config import settings
from app.core.logging import get_logger
from app.graph.state import AgentFlowState, PlanStep
from app.rag.pipeline import query_user_documents
from app.services.llm_provider import BaseLLMProvider, LLMNotConfiguredError, LLMProviderFactory
from app.services.ws_manager import ws_manager
from app.tools.base import execute_with_timeout
from app.tools.calculator import safe_calculate
from app.tools.pdf_generator import generate_pdf_report
from app.tools.web_search import run_tavily_search

logger = get_logger("agentflow.graph")

# Global checkpointer (MemorySaver by default; PostgresSaver can be enabled in prod)
_memory_checkpointer = MemorySaver()


async def _emit(state: AgentFlowState, event_type: str, data: dict[str, Any]) -> None:
    user_id = state.get("user_id")
    if not user_id:
        return
    await ws_manager.broadcast_to_user(
        user_id,
        {
            "type": event_type,
            "task_id": state.get("task_id"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **data,
        },
    )


def _extract_json_array(text: str) -> list[dict[str, Any]]:
    cleaned = text.strip()
    if "```json" in cleaned:
        cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in cleaned:
        cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start != -1 and end != -1 and end > start:
        return json.loads(cleaned[start : end + 1])
    raise ValueError("No JSON array found in planner response")


def _heuristic_plan(goal: str) -> list[PlanStep]:
    """Deterministic fallback plan builder used only when LLM is unavailable or returns unparseable JSON."""
    lower = goal.lower()
    steps: list[PlanStep] = []
    idx = 0

    if any(k in lower for k in ["document", "pdf uploaded", "my file", "uploaded", "rag", "docx"]):
        steps.append(
            {
                "step_index": idx,
                "title": "Retrieve relevant context from uploaded documents",
                "agent": "document",
                "status": "pending",
                "depends_on": [],
            }
        )
        idx += 1

    if any(k in lower for k in ["research", "search", "find", "companies", "latest", "market", "web", "top "]):
        steps.append(
            {
                "step_index": idx,
                "title": "Conduct live web research and collect verified sources",
                "agent": "research",
                "status": "pending",
                "depends_on": [],
            }
        )
        idx += 1

    if not steps or any(k in lower for k in ["analyze", "compare", "skills", "pattern", "insight", "calculate"]):
        deps = [s["step_index"] for s in steps]
        steps.append(
            {
                "step_index": idx,
                "title": "Analyze collected findings and synthesize structured insights",
                "agent": "analysis",
                "status": "pending",
                "depends_on": deps,
            }
        )
        idx += 1

    if any(k in lower for k in ["report", "pdf", "summary", "document output", "export"]):
        deps = [s["step_index"] for s in steps]
        steps.append(
            {
                "step_index": idx,
                "title": "Compile executive report and generate downloadable PDF",
                "agent": "report",
                "status": "pending",
                "depends_on": deps,
            }
        )

    return steps


def build_agent_workflow(llm_provider: Optional[BaseLLMProvider] = None):
    """Compile the LangGraph multi-agent StateGraph."""

    def _get_llm(model_name: Optional[str] = None):
        provider = llm_provider or LLMProviderFactory.get_provider()
        return provider.get_chat_model(model_name=model_name, temperature=0.2)

    async def planner_node(state: AgentFlowState) -> AgentFlowState:
        goal = state["goal"]
        await _emit(state, "agent_started", {"agent": "planner", "message": "Decomposing goal into execution plan"})

        plan: list[PlanStep] = []
        try:
            llm = _get_llm(state.get("model_name"))
            prompt = (
                "Decompose this user goal into 2 to 4 ordered execution steps.\n"
                "Each step must be a JSON object with keys: step_index (int), title (str), "
                "agent (one of: 'research', 'document', 'analysis', 'report'), depends_on (list of int).\n"
                "Only include agents strictly needed for the goal. Return ONLY a JSON array.\n\n"
                f"Goal: {goal}"
            )
            resp = await llm.ainvoke([SystemMessage(content="You are an expert AI Task Planner."), HumanMessage(content=prompt)])
            raw_steps = _extract_json_array(str(resp.content))
            for i, s in enumerate(raw_steps):
                agent_name = str(s.get("agent", "analysis")).lower()
                if agent_name not in {"research", "document", "analysis", "report"}:
                    agent_name = "analysis"
                plan.append(
                    {
                        "step_index": i,
                        "title": str(s.get("title", f"Step {i + 1}")),
                        "agent": agent_name,
                        "status": "pending",
                        "depends_on": [int(d) for d in s.get("depends_on", []) if isinstance(d, int)],
                    }
                )
        except LLMNotConfiguredError as exc:
            logger.warning("Planner falling back to heuristic plan: %s", exc)
            plan = _heuristic_plan(goal)
        except Exception as exc:
            logger.warning("Planner LLM parse failed (%s); using heuristic plan", exc)
            plan = _heuristic_plan(goal)

        await _emit(state, "plan_created", {"agent": "planner", "plan": plan})
        return {
            **state,
            "plan": plan,
            "current_step_index": 0,
            "step_count": state.get("step_count", 0) + 1,
            "active_agent": "supervisor",
            "status": "running",
        }

    async def supervisor_node(state: AgentFlowState) -> AgentFlowState:
        step_count = state.get("step_count", 0)
        max_steps = state.get("max_steps", settings.MAX_WORKFLOW_STEPS)
        if step_count >= max_steps:
            return {
                **state,
                "next_agent": "finalize",
                "error": f"Reached maximum workflow step limit ({max_steps}).",
            }

        plan = list(state.get("plan") or [])
        next_step: Optional[PlanStep] = None
        for step in plan:
            if step.get("status") == "pending":
                next_step = step
                break

        if not next_step:
            return {**state, "next_agent": "finalize", "active_agent": "finalize"}

        target_agent = next_step["agent"]

        # Human-in-the-loop approval gate before report generation or external actions if enabled
        if target_agent == "report" and state.get("requires_approval") and state.get("approved") is None:
            await _emit(
                state,
                "approval_required",
                {
                    "agent": "supervisor",
                    "step": next_step,
                    "message": "Human approval required before generating final report.",
                },
            )
            return {
                **state,
                "next_agent": "human_approval",
                "active_agent": "human_approval",
                "status": "awaiting_approval",
            }

        if state.get("approved") is False and target_agent == "report":
            next_step["status"] = "skipped"
            next_step["output_summary"] = "Skipped by user approval decision."
            return {
                **state,
                "plan": plan,
                "next_agent": "supervisor",
                "step_count": step_count + 1,
            }

        await _emit(
            state,
            "agent_routing",
            {"agent": "supervisor", "next_agent": target_agent, "step": next_step},
        )
        return {
            **state,
            "next_agent": target_agent,
            "active_agent": target_agent,
            "current_step_index": next_step["step_index"],
            "step_count": step_count + 1,
        }

    async def research_node(state: AgentFlowState) -> AgentFlowState:
        plan = list(state.get("plan") or [])
        idx = state.get("current_step_index", 0)
        await _emit(state, "agent_started", {"agent": "research", "message": "Running Tavily web search"})

        tool_res = await execute_with_timeout("web_search", run_tavily_search, state["goal"], max_results=5)
        tool_calls = list(state.get("tool_calls") or [])
        tool_calls.append(
            {
                "tool": "web_search",
                "success": tool_res.success,
                "duration_ms": tool_res.duration_ms,
                "error": tool_res.error,
            }
        )
        await _emit(state, "tool_executed", tool_calls[-1])

        findings = list(state.get("research_findings") or [])
        sources = list(state.get("sources") or [])

        if tool_res.success and isinstance(tool_res.output, dict):
            findings.extend(tool_res.output.get("results", []))
            sources.extend(tool_res.output.get("sources", []))
            summary = f"Collected {len(findings)} web results from Tavily."
            step_status = "completed"
        else:
            summary = f"Web search unavailable: {tool_res.error}"
            step_status = "failed"

        if idx < len(plan):
            plan[idx]["status"] = step_status
            plan[idx]["output_summary"] = summary

        return {
            **state,
            "plan": plan,
            "research_findings": findings,
            "sources": sources,
            "tool_calls": tool_calls,
        }

    async def document_node(state: AgentFlowState) -> AgentFlowState:
        plan = list(state.get("plan") or [])
        idx = state.get("current_step_index", 0)
        await _emit(state, "agent_started", {"agent": "document", "message": "Searching user documents"})

        start = time.perf_counter()
        chunks = query_user_documents(user_id=state["user_id"], query=state["goal"], top_k=5)
        elapsed = round((time.perf_counter() - start) * 1000, 2)

        tool_calls = list(state.get("tool_calls") or [])
        tool_calls.append({"tool": "rag_document_search", "success": True, "duration_ms": elapsed})
        await _emit(state, "tool_executed", tool_calls[-1])

        if idx < len(plan):
            plan[idx]["status"] = "completed"
            plan[idx]["output_summary"] = f"Retrieved {len(chunks)} relevant document chunks."

        return {
            **state,
            "plan": plan,
            "document_context": chunks,
            "tool_calls": tool_calls,
        }

    async def analysis_node(state: AgentFlowState) -> AgentFlowState:
        plan = list(state.get("plan") or [])
        idx = state.get("current_step_index", 0)
        await _emit(state, "agent_started", {"agent": "analysis", "message": "Synthesizing insights"})

        findings = state.get("research_findings") or []
        doc_ctx = state.get("document_context") or []

        context_text = ""
        if findings:
            context_text += "Web Research Findings:\n" + "\n".join(
                f"- {f.get('title')}: {f.get('snippet')} ({f.get('url')})" for f in findings[:8]
            )
        if doc_ctx:
            context_text += "\n\nDocument Context:\n" + "\n".join(
                f"- [{d.get('metadata', {}).get('filename', 'doc')}] {d.get('content')}" for d in doc_ctx[:5]
            )

        insights = ""
        try:
            llm = _get_llm(state.get("model_name"))
            prompt = (
                f"Goal: {state['goal']}\n\n"
                f"Evidence:\n{context_text or 'No external evidence collected; reason carefully from the goal.'}\n\n"
                "Provide a structured analysis with Key Findings, Patterns, and Recommendations. "
                "Do not invent URLs or facts not present in the evidence."
            )
            resp = await llm.ainvoke(
                [SystemMessage(content="You are an expert Analysis Agent."), HumanMessage(content=prompt)]
            )
            insights = str(resp.content)
        except LLMNotConfiguredError as exc:
            insights = (
                f"LLM synthesis requires GEMINI_API_KEY configuration ({exc}).\n\n"
                f"Collected evidence summary:\n{context_text or 'No external evidence collected.'}"
            )
        except Exception as exc:
            insights = f"Analysis encountered an error: {exc}"

        if idx < len(plan):
            plan[idx]["status"] = "completed"
            plan[idx]["output_summary"] = "Generated structured analysis."

        return {**state, "plan": plan, "analysis_insights": insights}

    async def report_node(state: AgentFlowState) -> AgentFlowState:
        plan = list(state.get("plan") or [])
        idx = state.get("current_step_index", 0)
        await _emit(state, "agent_started", {"agent": "report", "message": "Generating structured PDF report"})

        analysis = state.get("analysis_insights") or "No analysis available."
        sources = state.get("sources") or []
        report_data = {
            "title": f"AgentFlow AI Report: {state['goal'][:80]}",
            "executive_summary": analysis[:800],
            "methodology": "Multi-agent LangGraph workflow combining Planner, Research (Tavily), Document RAG, and Analysis agents.",
            "key_findings": analysis,
            "data_analysis": f"Processed {len(state.get('research_findings') or [])} web sources and {len(state.get('document_context') or [])} document chunks.",
            "recommendations": "Review the cited sources and validate key action items before execution.",
            "sources": sources,
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        }

        pdf_path = generate_pdf_report(report_data, user_id=state["user_id"])
        tool_calls = list(state.get("tool_calls") or [])
        tool_calls.append({"tool": "pdf_generator", "success": True, "pdf_path": pdf_path})
        await _emit(state, "tool_executed", tool_calls[-1])

        if idx < len(plan):
            plan[idx]["status"] = "completed"
            plan[idx]["output_summary"] = f"Generated PDF report at {pdf_path}"

        return {
            **state,
            "plan": plan,
            "report_data": report_data,
            "report_pdf_path": pdf_path,
            "tool_calls": tool_calls,
        }

    async def human_approval_node(state: AgentFlowState) -> AgentFlowState:
        # Workflow pauses here until user approves/rejects via API
        return {**state, "status": "awaiting_approval"}

    async def finalize_node(state: AgentFlowState) -> AgentFlowState:
        final_output = state.get("analysis_insights") or ""
        if not final_output and state.get("research_findings"):
            final_output = "\n".join(
                f"- **{f.get('title')}** ({f.get('url')}): {f.get('snippet')}"
                for f in state["research_findings"]
            )
        if not final_output:
            final_output = state.get("error") or "Workflow completed."

        await _emit(state, "workflow_completed", {"status": "completed", "final_output": final_output[:500]})
        return {**state, "final_output": final_output, "status": "completed", "active_agent": "completed"}

    graph = StateGraph(AgentFlowState)
    graph.add_node("planner", planner_node)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("research", research_node)
    graph.add_node("document", document_node)
    graph.add_node("analysis", analysis_node)
    graph.add_node("report", report_node)
    graph.add_node("human_approval", human_approval_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        lambda s: s.get("next_agent", "finalize"),
        {
            "research": "research",
            "document": "document",
            "analysis": "analysis",
            "report": "report",
            "human_approval": "human_approval",
            "supervisor": "supervisor",
            "finalize": "finalize",
        },
    )
    graph.add_edge("research", "supervisor")
    graph.add_edge("document", "supervisor")
    graph.add_edge("analysis", "supervisor")
    graph.add_edge("report", "supervisor")
    graph.add_edge("human_approval", END)
    graph.add_edge("finalize", END)

    return graph.compile(checkpointer=_memory_checkpointer)
