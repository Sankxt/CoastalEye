from typing import Dict, Any
from fastapi import WebSocket, WebSocketDisconnect
import logging

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[WebSocket, int] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        self.active_connections[websocket] = user_id
        logger.info(f"WebSocket client connected. Active: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            del self.active_connections[websocket]
            logger.info(f"WebSocket client disconnected. Active: {len(self.active_connections)}")

    async def send_to_user(self, user_id: int, message: Dict[str, Any]):
        for connection, connected_user_id in list(self.active_connections.items()):
            if connected_user_id != user_id:
                continue
            try:
                await connection.send_json(message)
            except (WebSocketDisconnect, OSError, RuntimeError):
                logger.warning("Unable to deliver WebSocket message to user %s", user_id)
                self.disconnect(connection)

ws_manager = ConnectionManager()
