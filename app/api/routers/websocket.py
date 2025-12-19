"""
WebSocket endpoint for real-time location tracking.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
from typing import Dict, Set
import json
import asyncio

from app.core.database import get_db, SessionLocal
from app.core.security import decode_token
from app.services.location_service import LocationService

router = APIRouter()


class ConnectionManager:
    """Manage WebSocket connections for location broadcasting."""
    
    def __init__(self):
        # postman_id -> set of connected websockets
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket, postman_id: str):
        """Accept and register a WebSocket connection."""
        await websocket.accept()
        async with self._lock:
            if postman_id not in self.active_connections:
                self.active_connections[postman_id] = set()
            self.active_connections[postman_id].add(websocket)
    
    async def disconnect(self, websocket: WebSocket, postman_id: str):
        """Remove a WebSocket connection."""
        async with self._lock:
            if postman_id in self.active_connections:
                self.active_connections[postman_id].discard(websocket)
                if not self.active_connections[postman_id]:
                    del self.active_connections[postman_id]
    
    async def broadcast_location(self, postman_id: str, location_data: dict):
        """Broadcast location update to all subscribers."""
        async with self._lock:
            connections = self.active_connections.get(postman_id, set()).copy()
        
        dead_connections = []
        for websocket in connections:
            try:
                await websocket.send_json(location_data)
            except Exception:
                dead_connections.append(websocket)
        
        # Clean up dead connections
        for ws in dead_connections:
            await self.disconnect(ws, postman_id)


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/location/{postman_id}")
async def websocket_location(
    websocket: WebSocket,
    postman_id: str,
    token: str = Query(None)
):
    """
    WebSocket endpoint for real-time location tracking.
    
    Subscribers can connect to receive location updates for a postman.
    Authentication via query parameter token.
    
    Usage:
        ws://host/ws/location/{postman_id}?token={jwt_token}
    """
    # Validate token
    if not token:
        await websocket.close(code=4001, reason="Authentication required")
        return
    
    try:
        payload = decode_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return
    
    # Connect
    await manager.connect(websocket, postman_id)
    
    try:
        # Send initial location if available
        db = SessionLocal()
        try:
            location_service = LocationService(db)
            current_loc = location_service.get_current_location(postman_id)
            if current_loc:
                await websocket.send_json(current_loc.model_dump(mode='json'))
        finally:
            db.close()
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for ping/messages from client
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=60  # 60 second timeout
                )
                
                # Handle ping
                if data == "ping":
                    await websocket.send_text("pong")
                    
            except asyncio.TimeoutError:
                # Send keepalive
                try:
                    await websocket.send_text("ping")
                except Exception:
                    break
                    
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket, postman_id)


async def broadcast_postman_location(postman_id: str, location_data: dict):
    """Helper function to broadcast location from other parts of the app."""
    await manager.broadcast_location(postman_id, location_data)
