"""
Location tracking endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.location_service import LocationService
from app.schemas.location import (
    LocationUpdateRequest, LocationUpdateResponse,
    PostmanLocationResponse, LocationHistoryResponse
)
from app.api.deps import get_current_postman
from app.models.postman import Postman

router = APIRouter(prefix="/location", tags=["Location Tracking"])


@router.post("/update", response_model=LocationUpdateResponse)
async def update_location(
    update: LocationUpdateRequest,
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """
    Submit GPS location update.
    
    - Only recorded when postman has active deliveries (OUT_FOR_DELIVERY)
    - Returns adaptive update interval based on battery level
    - Privacy: Tracking auto-disabled when no active deliveries
    """
    location_service = LocationService(db)
    return location_service.record_location(current_postman.id, update)


@router.get("/current", response_model=PostmanLocationResponse)
async def get_current_location(
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """Get current postman's last known location."""
    location_service = LocationService(db)
    location = location_service.get_current_location(current_postman.id)
    
    if not location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No location data available"
        )
    
    return location
