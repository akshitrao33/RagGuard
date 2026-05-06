from __future__ import annotations

"""WebSocket broadcast system for real-time scan progress updates.

Clients connect to /ws/scan/{scan_id} and receive JSON messages:
  {"event": "progress", "message": "...", "scan_id": "..."}
  {"event": "finding",  "severity": "critical", "title": "...", "scan_id": "..."}
  {"event": "complete", "summary": {...}, "scan_id": "..."}
  {"event": "error",    "message": "...", "scan_id": "..."}
"""

import asyncio
import json
from collections import defaultdict
from typing import Any, Dict, List, Set

from fastapi import WebSocket

# scan_id → set of connected WebSocket clients
_connections: Dict[str, Set[WebSocket]] = defaultdict(set)


async def connect(scan_id: str, ws: WebSocket) -> None:
    await ws.accept()
    _connections[scan_id].add(ws)


def disconnect(scan_id: str, ws: WebSocket) -> None:
    _connections[scan_id].discard(ws)
    if not _connections[scan_id]:
        del _connections[scan_id]


async def broadcast(scan_id: str, payload: Dict[str, Any]) -> None:
    """Send a JSON payload to all connected clients for a scan."""
    dead: List[WebSocket] = []
    for ws in list(_connections.get(scan_id, [])):
        try:
            await ws.send_text(json.dumps(payload))
        except Exception:
            dead.append(ws)
    for ws in dead:
        _connections[scan_id].discard(ws)


def broadcast_sync(scan_id: str, payload: Dict[str, Any]) -> None:
    """Thread-safe broadcast from a synchronous context (background thread)."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.run_coroutine_threadsafe(broadcast(scan_id, payload), loop)
    except Exception:
        pass  # No event loop — silently skip (CLI/test context)
