"""Tavily web search tool with source preservation and credential checks."""

from langchain_core.tools import tool
from pydantic import BaseModel, Field
from tavily import TavilyClient

from app.core.config import settings


class WebSearchInput(BaseModel):
    query: str = Field(..., min_length=2, max_length=400, description="Search query for Tavily web search.")
    max_results: int = Field(default=5, ge=1, le=10, description="Maximum number of search results to return.")


def run_tavily_search(query: str, max_results: int = 5) -> dict:
    api_key = (settings.TAVILY_API_KEY or "").strip()
    if not api_key or api_key.startswith("your-"):
        raise RuntimeError(
            "TAVILY_API_KEY is not configured. Set a valid Tavily API key in .env to enable web search."
        )

    client = TavilyClient(api_key=api_key)
    response = client.search(query=query, max_results=max_results, search_depth="advanced")
    raw_results = response.get("results", [])

    sources = []
    findings = []
    for item in raw_results:
        title = item.get("title", "Untitled")
        url = item.get("url", "")
        content = item.get("content", "")
        score = item.get("score")
        sources.append({"title": title, "url": url, "score": score})
        findings.append({"title": title, "url": url, "snippet": content})

    return {
        "query": query,
        "result_count": len(findings),
        "results": findings,
        "sources": sources,
    }


@tool("web_search", args_schema=WebSearchInput)
def web_search_tool(query: str, max_results: int = 5) -> dict:
    """Search the web using Tavily API and return structured results with source titles and URLs."""
    return run_tavily_search(query=query, max_results=max_results)
