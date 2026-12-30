"""Tool registry, timeout enforcement, and execution logging."""

import asyncio
import time
from typing import Any, Callable, Dict, Optional
from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("agentflow.tools")


class ToolResult(BaseModel):
    tool_name: str
    success: bool
    output: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    sources: list[dict] = []


async def execute_with_timeout(
    tool_name: str,
    fn: Callable[..., Any],
    *args: Any,
    timeout_seconds: Optional[int] = None,
    **kwargs: Any,
) -> ToolResult:
    """Execute a sync or async tool function with timeout and structured error capture."""
    timeout = timeout_seconds or settings.TOOL_EXECUTION_TIMEOUT_SECONDS
    start = time.perf_counter()
    try:
        if asyncio.iscoroutinefunction(fn):
            result = await asyncio.wait_for(fn(*args, **kwargs), timeout=timeout)
        else:
            result = await asyncio.wait_for(asyncio.to_thread(fn, *args, **kwargs), timeout=timeout)
        elapsed = (time.perf_counter() - start) * 1000
        sources = result.get("sources", []) if isinstance(result, dict) else []
        return ToolResult(
            tool_name=tool_name,
            success=True,
            output=result,
            duration_ms=round(elapsed, 2),
            sources=sources,
        )
    except asyncio.TimeoutError:
        elapsed = (time.perf_counter() - start) * 1000
        logger.warning("Tool '%s' timed out after %ss", tool_name, timeout)
        return ToolResult(
            tool_name=tool_name,
            success=False,
            error=f"Tool '{tool_name}' timed out after {timeout}s",
            duration_ms=round(elapsed, 2),
        )
    except Exception as exc:
        elapsed = (time.perf_counter() - start) * 1000
        logger.exception("Tool '%s' failed: %s", tool_name, exc)
        return ToolResult(
            tool_name=tool_name,
            success=False,
            error=str(exc),
            duration_ms=round(elapsed, 2),
        )
