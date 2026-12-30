"""WebSocket connection manager for real-time agent & workflow execution updates."""

from collections import defaultdict
from typing import Any
from fastapi import WebSocket

from app.core.logging import get_logger

logger = get_logger("agentflow.ws")


class WebSocketManager:
    def __init__(self) -> None:
        self._connections: dict[str, list[WebSocket]] = defaultdict(list)

    async def connect(self, user_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[user_id].append(websocket)
        logger.info("WebSocket connected for user %s", user_id)

    def disconnect(self, user_id: str, websocket: WebSocket) -> None:
        conns = self._connections.get(user_id, [])
        if websocket in conns:
            conns.remove(websocket)
        if not conns and user_id in self._connections:
            del self._connections[user_id]

    async def broadcast_to_user(self, user_id: str, payload: dict[str, Any]) -> None:
        conns = list(self._connections.get(user_id, []))
        for ws in conns:
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(user_id, ws)


ws_manager = WebSocketManager()
