from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.ws_manager import connect, disconnect

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/scan/{scan_id}")
async def scan_progress(websocket: WebSocket, scan_id: str):
    """
    WebSocket endpoint for real-time scan progress.

    Connect from the frontend:
        const ws = new WebSocket(`ws://localhost:8000/ws/scan/${scanId}`)
        ws.onmessage = (e) => { const msg = JSON.parse(e.data); ... }

    Message types:
        {event: "progress", message: "..."}
        {event: "finding",  severity: "critical", title: "..."}
        {event: "complete", summary: {...}}
        {event: "error",    message: "..."}
    """
    await connect(scan_id, websocket)
    try:
        while True:
            # Keep connection alive — client sends pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        disconnect(scan_id, websocket)
    except Exception:
        disconnect(scan_id, websocket)
