"""Tool exports for AgentFlow AI agents."""

from app.tools.calculator import calculator_tool, safe_calculate
from app.tools.datetime_tool import datetime_tool
from app.tools.web_search import web_search_tool, run_tavily_search
from app.tools.file_reader import extract_text_from_file
from app.tools.pdf_generator import generate_pdf_report
from app.tools.mcp_layer import mcp_registry


def get_standard_tools():
    return [calculator_tool, datetime_tool, web_search_tool]


__all__ = [
    "calculator_tool",
    "safe_calculate",
    "datetime_tool",
    "web_search_tool",
    "run_tavily_search",
    "extract_text_from_file",
    "generate_pdf_report",
    "mcp_registry",
    "get_standard_tools",
]
