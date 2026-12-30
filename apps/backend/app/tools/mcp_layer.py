"""MCP-compatible tool integration architecture with allowlisting and validation."""

from typing import Any, Callable, Dict, Optional
from pydantic import BaseModel, Field


class MCPToolDefinition(BaseModel):
    server_name: str = Field(..., min_length=2, max_length=64)
    tool_name: str = Field(..., min_length=2, max_length=64)
    description: str
    input_schema: dict[str, Any] = Field(default_factory=dict)
    requires_approval: bool = False
    allowed_roles: list[str] = Field(default_factory=lambda: ["user", "admin"])


class MCPServerRegistry:
    """Registry for approved MCP servers and validated tool adapters."""

    def __init__(self) -> None:
        self._approved_servers: set[str] = {"agentflow-builtin"}
        self._tools: Dict[str, tuple[MCPToolDefinition, Callable[..., Any]]] = {}

    def approve_server(self, server_name: str) -> None:
        self._approved_servers.add(server_name)

    def register_tool(self, definition: MCPToolDefinition, handler: Callable[..., Any]) -> None:
        if definition.server_name not in self._approved_servers:
            raise PermissionError(f"MCP server '{definition.server_name}' is not in the approved allowlist.")
        key = f"{definition.server_name}:{definition.tool_name}"
        self._tools[key] = (definition, handler)

    def list_tools(self, user_role: str = "user") -> list[MCPToolDefinition]:
        return [
            defn
            for defn, _ in self._tools.values()
            if user_role in defn.allowed_roles or user_role == "admin"
        ]

    async def invoke(
        self,
        server_name: str,
        tool_name: str,
        arguments: dict[str, Any],
        user_role: str = "user",
        approved: bool = False,
    ) -> Any:
        if server_name not in self._approved_servers:
            raise PermissionError(f"MCP server '{server_name}' is not approved.")
        key = f"{server_name}:{tool_name}"
        entry = self._tools.get(key)
        if not entry:
            raise KeyError(f"MCP tool '{key}' not found.")
        defn, handler = entry
        if user_role not in defn.allowed_roles and user_role != "admin":
            raise PermissionError(f"Role '{user_role}' is not permitted to run '{key}'.")
        if defn.requires_approval and not approved:
            raise PermissionError(f"MCP tool '{key}' requires explicit human approval.")
        return handler(**arguments)


mcp_registry = MCPServerRegistry()
