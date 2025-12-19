"""
Pydantic schemas for Location tracking.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class LocationUpdateRequest(BaseModel):
    """GPS location update from postman app."""
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    accuracy: Optional[float] = Field(None, ge=0, description="Accuracy in meters")
    altitude: Optional[float] = None
    speed: Optional[float] = Field(None, ge=0, description="Speed in m/s")
    heading: Optional[float] = Field(None, ge=0, le=360, description="Direction in degrees")
    
    # Battery info for adaptive tracking
    battery_level: Optional[int] = Field(None, ge=0, le=100)
    is_charging: Optional[bool] = None
    
    # Context
    client_timestamp: datetime
    active_parcel_id: Optional[str] = None  # Currently navigating to


class LocationUpdateResponse(BaseModel):
    """Response after location update."""
    received: bool = True
    server_timestamp: datetime
    next_update_interval: int = 30  # Seconds until next update (can be adaptive)


class LocationPoint(BaseModel):
    """Single location point."""
    lat: float
    lng: float
    accuracy: Optional[float]
    timestamp: datetime


class PostmanLocationResponse(BaseModel):
    """Current location of postman (for WebSocket broadcast)."""
    postman_id: str
    lat: float
    lng: float
    accuracy: Optional[float]
    speed: Optional[float]
    heading: Optional[float]
    timestamp: datetime
    active_parcel_id: Optional[str]


class LocationHistoryResponse(BaseModel):
    """Location history for a postman."""
    postman_id: str
    from_time: datetime
    to_time: datetime
    points: List[LocationPoint]
    total_points: int
