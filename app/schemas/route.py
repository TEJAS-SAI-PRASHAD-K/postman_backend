"""
Pydantic schemas for Route Optimization.
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class RoutePoint(BaseModel):
    """Single point in optimized route."""
    sequence: int
    parcel_id: str
    tracking_number: str
    recipient_name: str
    recipient_address: str
    lat: float
    lng: float
    is_customer_pin: bool  # True if using customer-provided pin
    estimated_distance_meters: Optional[int] = None
    estimated_time_seconds: Optional[int] = None


class OptimizedRouteResponse(BaseModel):
    """Optimized delivery route."""
    postman_id: str
    generated_at: datetime
    total_parcels: int
    algorithm_used: str  # e.g., "nearest_neighbor", "google_directions"
    
    # Starting point (post office or current location)
    start_lat: float
    start_lng: float
    
    # Route details
    route: List[RoutePoint]
    
    # Totals
    total_distance_meters: Optional[int] = None
    total_time_seconds: Optional[int] = None


class RouteOptimizationRequest(BaseModel):
    """Request for route optimization."""
    # Optional: Use current location as starting point
    current_lat: Optional[float] = Field(None, ge=-90, le=90)
    current_lng: Optional[float] = Field(None, ge=-180, le=180)
    
    # Optional: Only optimize remaining parcels
    exclude_delivered: bool = True
    exclude_failed: bool = False
