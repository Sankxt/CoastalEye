from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.websocket.connection_manager import ws_manager
from app.core.database import async_session_maker
from app.core.security import decode_token
from app.repositories.user_repository import UserRepository
router = APIRouter(tags=["WebSockets"])

@router.websocket("/ws/hazards")
async def hazard_live_stream(websocket: WebSocket):
    """Authenticated connection for private hazard alert updates and heartbeats."""
    token = websocket.query_params.get("token")
    payload = decode_token(token) if token else None
    if not payload or payload.get("type") != "access":
        await websocket.close(code=1008)
        return

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject.isdigit():
        await websocket.close(code=1008)
        return

    async with async_session_maker() as session:
        user = await UserRepository(session).get_by_id(int(subject))

    if user is None or not user.is_active or user.id is None:
        await websocket.close(code=1008)
        return

    await ws_manager.connect(websocket, user.id)
    try:
        while True:
            # Keep connection alive and listen for client heartbeats/subscriptions
            data = await websocket.receive_text()
            await websocket.send_json({"event": "PONG", "received": data})
    except WebSocketDisconnect:
        pass
    finally:
        ws_manager.disconnect(websocket)
