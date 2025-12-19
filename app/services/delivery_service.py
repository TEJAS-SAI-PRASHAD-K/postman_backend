"""
Delivery service for parcel management.
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from fastapi import HTTPException, status
from datetime import datetime, date
from typing import List, Optional

from app.models.parcel import Parcel, DeliveryStatus, VALID_STATUS_TRANSITIONS
from app.models.delivery_status_history import DeliveryStatusHistory
from app.schemas.parcel import (
    StatusUpdateRequest, StatusUpdateResponse,
    DeliveryListResponse, ParcelListItem, LocationPinResponse, LocationPin
)


class DeliveryService:
    """Handle delivery operations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_deliveries_for_postman(
        self,
        postman_id: str,
        delivery_date: date = None
    ) -> DeliveryListResponse:
        """Get daily delivery list for a postman."""
        if delivery_date is None:
            delivery_date = date.today()
        
        # Query parcels assigned to postman for the date
        parcels = self.db.query(Parcel).filter(
            and_(
                Parcel.postman_id == postman_id,
                func.date(Parcel.assigned_date) == delivery_date
            )
        ).order_by(Parcel.delivery_sequence.asc().nullsfirst()).all()
        
        # Transform to response format
        parcel_items = []
        for p in parcels:
            loc = p.get_delivery_location()
            parcel_items.append(ParcelListItem(
                id=p.id,
                tracking_number=p.tracking_number,
                recipient_name=p.recipient_name,
                recipient_phone=p.recipient_phone,
                recipient_address=p.recipient_address,
                recipient_pincode=p.recipient_pincode,
                status=p.status,
                delivery_sequence=p.delivery_sequence,
                parcel_type=p.parcel_type,
                is_cod=p.is_cod,
                cod_amount=p.cod_amount or 0,
                has_customer_pin=p.has_customer_pin,
                delivery_lat=loc[0] if loc else None,
                delivery_lng=loc[1] if loc else None,
            ))
        
        # Count by status
        pending = sum(1 for p in parcels if p.status == DeliveryStatus.PENDING)
        delivered = sum(1 for p in parcels if p.status == DeliveryStatus.DELIVERED)
        failed = sum(1 for p in parcels if p.status == DeliveryStatus.FAILED)
        
        return DeliveryListResponse(
            date=datetime.combine(delivery_date, datetime.min.time()),
            postman_id=postman_id,
            total_parcels=len(parcels),
            pending_count=pending,
            delivered_count=delivered,
            failed_count=failed,
            parcels=parcel_items
        )
    
    def update_parcel_status(
        self,
        parcel_id: str,
        postman_id: str,
        update: StatusUpdateRequest
    ) -> StatusUpdateResponse:
        """Update parcel delivery status with validation."""
        # Get parcel
        parcel = self.db.query(Parcel).filter(Parcel.id == parcel_id).first()
        if not parcel:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parcel not found"
            )
        
        # Verify postman owns this parcel
        if parcel.postman_id != postman_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to update this parcel"
            )
        
        # Check for idempotent replay (offline sync support)
        if update.client_update_id:
            existing = self.db.query(DeliveryStatusHistory).filter(
                DeliveryStatusHistory.client_update_id == update.client_update_id
            ).first()
            if existing:
                # Return success for duplicate request
                return StatusUpdateResponse(
                    parcel_id=parcel.id,
                    tracking_number=parcel.tracking_number,
                    previous_status=existing.previous_status,
                    new_status=existing.new_status,
                    updated_at=existing.server_timestamp,
                    is_duplicate=True
                )
        
        # Validate status transition
        current_status = parcel.status
        new_status = DeliveryStatus(update.new_status.value)
        
        valid_transitions = VALID_STATUS_TRANSITIONS.get(current_status, [])
        if new_status not in valid_transitions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status transition from {current_status.value} to {new_status.value}"
            )
        
        # Create status history record
        history = DeliveryStatusHistory(
            parcel_id=parcel.id,
            previous_status=current_status,
            new_status=new_status,
            changed_by_postman_id=postman_id,
            lat=update.lat,
            lng=update.lng,
            failure_reason=update.failure_reason.value if update.failure_reason else None,
            notes=update.failure_notes,
            client_timestamp=update.client_timestamp,
            client_update_id=update.client_update_id
        )
        self.db.add(history)
        
        # Update parcel status
        parcel.status = new_status
        parcel.updated_at = datetime.utcnow()
        
        # Set relevant timestamps
        if new_status == DeliveryStatus.OUT_FOR_DELIVERY:
            parcel.out_for_delivery_at = datetime.utcnow()
        elif new_status == DeliveryStatus.DELIVERED:
            parcel.delivered_at = datetime.utcnow()
        elif new_status == DeliveryStatus.FAILED:
            parcel.failed_at = datetime.utcnow()
            parcel.failure_reason = update.failure_reason.value if update.failure_reason else None
        
        # Update sync timestamp
        parcel.last_sync_timestamp = datetime.utcnow()
        if update.client_update_id:
            parcel.client_update_id = update.client_update_id
        
        self.db.commit()
        
        return StatusUpdateResponse(
            parcel_id=parcel.id,
            tracking_number=parcel.tracking_number,
            previous_status=current_status,
            new_status=new_status,
            updated_at=datetime.utcnow(),
            is_duplicate=False
        )
    
    def get_location_pin(self, parcel_id: str, postman_id: str) -> LocationPinResponse:
        """Get location pin for a parcel."""
        parcel = self.db.query(Parcel).filter(Parcel.id == parcel_id).first()
        if not parcel:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parcel not found"
            )
        
        # Verify postman owns this parcel
        if parcel.postman_id != postman_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this parcel"
            )
        
        customer_pin = None
        if parcel.has_customer_pin and parcel.customer_pin_lat and parcel.customer_pin_lng:
            customer_pin = LocationPin(
                lat=parcel.customer_pin_lat,
                lng=parcel.customer_pin_lng,
                accuracy=parcel.customer_pin_accuracy
            )
        
        address_location = None
        if parcel.address_lat and parcel.address_lng:
            address_location = LocationPin(
                lat=parcel.address_lat,
                lng=parcel.address_lng
            )
        
        # Prefer customer pin over geocoded address
        preferred = customer_pin if customer_pin else address_location
        
        return LocationPinResponse(
            parcel_id=parcel.id,
            has_customer_pin=parcel.has_customer_pin,
            customer_pin=customer_pin,
            address_location=address_location,
            preferred_location=preferred
        )
    
    def get_parcel(self, parcel_id: str, postman_id: str) -> Parcel:
        """Get a parcel with ownership verification."""
        parcel = self.db.query(Parcel).filter(Parcel.id == parcel_id).first()
        if not parcel:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parcel not found"
            )
        
        if parcel.postman_id != postman_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this parcel"
            )
        
        return parcel
    
    def get_active_parcels(self, postman_id: str) -> List[Parcel]:
        """Get parcels that are out for delivery (for location tracking context)."""
        return self.db.query(Parcel).filter(
            and_(
                Parcel.postman_id == postman_id,
                Parcel.status == DeliveryStatus.OUT_FOR_DELIVERY
            )
        ).all()
