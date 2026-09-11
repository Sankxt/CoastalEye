from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.websocket.connection_manager import ws_manager
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["WebSockets"])

@router.websocket("/ws/hazards")
async def hazard_live_stream(websocket: WebSocket):
    """Real-time live WebSocket feed for new hazard reports and alerts."""
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and listen for client heartbeats/subscriptions
            data = await websocket.receive_text()
            await websocket.send_json({"event": "PONG", "received": data})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        ws_manager.disconnect(websocket)
