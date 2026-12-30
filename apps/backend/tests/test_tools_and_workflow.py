"""Tools, MCP layer, PDF generation, and LangGraph workflow tests."""

import os
import pytest
from app.graph.workflow import build_agent_workflow
from app.tools.calculator import safe_calculate
from app.tools.mcp_layer import MCPServerRegistry, MCPToolDefinition
from app.tools.pdf_generator import generate_pdf_report
from tests.conftest import MockLLMProvider


def test_calculator_safe_and_blocks_unsafe():
    assert safe_calculate("15 * 4 + 10")["result"] == 70
    with pytest.raises(ValueError):
        safe_calculate("__import__('os').system('echo hacked')")


def test_mcp_registry_permissions():
    reg = MCPServerRegistry()
    with pytest.raises(PermissionError):
        reg.register_tool(
            MCPToolDefinition(server_name="untrusted-server", tool_name="t1", description="bad"),
            lambda: "nope",
        )
    reg.register_tool(
        MCPToolDefinition(
            server_name="agentflow-builtin",
            tool_name="echo",
            description="echo tool",
            requires_approval=True,
        ),
        lambda text: {"echo": text},
    )
    assert len(reg.list_tools()) == 1


def test_pdf_generator_creates_file():
    path = generate_pdf_report(
        {
            "title": "Unit Test Report",
            "executive_summary": "Summary content",
            "sources": [{"title": "Example", "url": "https://example.com"}],
        },
        user_id="test-user",
    )
    assert os.path.exists(path)
    assert path.endswith(".pdf")


@pytest.mark.asyncio
async def test_langgraph_workflow_and_human_approval():
    graph = build_agent_workflow(llm_provider=MockLLMProvider())
    initial_state = {
        "task_id": "t-1",
        "user_id": "u-1",
        "goal": "Analyze AI growth and generate a PDF report",
        "requires_approval": True,
        "approved": None,
        "step_count": 0,
        "max_steps": 15,
    }
    res = await graph.ainvoke(initial_state, config={"configurable": {"thread_id": "thread-test-1"}})
    assert res["status"] in ("awaiting_approval", "completed")
