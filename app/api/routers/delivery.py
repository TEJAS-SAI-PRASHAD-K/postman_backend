"""
Delivery management endpoints.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import date
from typing import Optional

from app.core.database import get_db
from app.services.delivery_service import DeliveryService
from app.schemas.parcel import (
    DeliveryListResponse, StatusUpdateRequest, StatusUpdateResponse,
    LocationPinResponse, ParcelDetail
)
from app.api.deps import get_current_postman, verify_postman_owns_resource
from app.models.postman import Postman

router = APIRouter(tags=["Deliveries"])


@router.get("/postman/{postman_id}/deliveries", response_model=DeliveryListResponse)
async def get_deliveries(
    postman_id: str,
    delivery_date: Optional[date] = Query(None, description="Date for deliveries (default: today)"),
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """
    Get daily delivery list for a postman.
    
    Returns parcels sorted by optimized delivery sequence.
    Only accessible by the postman themselves.
    """
    verify_postman_owns_resource(postman_id, current_postman)
    
    delivery_service = DeliveryService(db)
    return delivery_service.get_deliveries_for_postman(postman_id, delivery_date)


@router.post("/parcel/{parcel_id}/status", response_model=StatusUpdateResponse)
async def update_parcel_status(
    parcel_id: str,
    update: StatusUpdateRequest,
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """
    Update delivery status for a parcel.
    
    - Validates status transitions
    - Prevents duplicate updates (idempotent with client_update_id)
    - Records location and timestamp
    """
    delivery_service = DeliveryService(db)
    return delivery_service.update_parcel_status(
        parcel_id, current_postman.id, update
    )


@router.get("/parcel/{parcel_id}/location-pin", response_model=LocationPinResponse)
async def get_location_pin(
    parcel_id: str,
    db: Session = Depends(get_db),
    current_postman: Postman = Depends(get_current_postman)
):
    """
    Get location pin for navigation.
    
    Returns customer-provided pin if available, otherwise geocoded address.
    Preferred location is the best available option.
    """
    delivery_service = DeliveryService(db)
    return delivery_service.get_location_pin(parcel_id, current_postman.id)
