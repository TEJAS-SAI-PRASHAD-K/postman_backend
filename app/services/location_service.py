"""
Location tracking service.
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_
from fastapi import HTTPException, status
from datetime import datetime, timedelta
from typing import List, Optional

from app.models.location_update import LocationUpdate
from app.models.postman import Postman
from app.models.parcel import Parcel, DeliveryStatus
from app.schemas.location import (
    LocationUpdateRequest, LocationUpdateResponse,
    PostmanLocationResponse, LocationPoint, LocationHistoryResponse
)
from app.core.config import get_settings

settings = get_settings()


class LocationService:
    """Handle location tracking operations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def record_location(
        self,
        postman_id: str,
        update: LocationUpdateRequest
    ) -> LocationUpdateResponse:
        """Record GPS location update from postman."""
        # Verify postman exists and is on duty
        postman = self.db.query(Postman).filter(Postman.id == postman_id).first()
        if not postman:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Postman not found"
            )
        
        # Check if postman has any active deliveries
        active_deliveries = self.db.query(Parcel).filter(
            and_(
                Parcel.postman_id == postman_id,
                Parcel.status == DeliveryStatus.OUT_FOR_DELIVERY
            )
        ).count()
        
        if active_deliveries == 0:
            # Don't track if no active deliveries (privacy protection)
            return LocationUpdateResponse(
                received=False,
                server_timestamp=datetime.utcnow(),
                next_update_interval=300  # Check back in 5 minutes
            )
        
        # Create location record
        location = LocationUpdate(
            postman_id=postman_id,
            lat=update.lat,
            lng=update.lng,
            accuracy=update.accuracy,
            altitude=update.altitude,
            speed=update.speed,
            heading=update.heading,
            battery_level=update.battery_level,
            is_charging=update.is_charging,
            client_timestamp=update.client_timestamp,
            active_parcel_id=update.active_parcel_id
        )
        self.db.add(location)
        
        # Update postman's last known location
        postman.last_known_lat = str(update.lat)
        postman.last_known_lng = str(update.lng)
        postman.last_location_update = datetime.utcnow()
        postman.is_on_duty = True
        
        self.db.commit()
        
        # Adaptive tracking interval based on battery
        next_interval = settings.LOCATION_UPDATE_INTERVAL_SECONDS
        if update.battery_level is not None and update.battery_level < 20:
            next_interval = 60  # Slow down updates if battery is low
        
        return LocationUpdateResponse(
            received=True,
            server_timestamp=datetime.utcnow(),
            next_update_interval=next_interval
        )
    
    def get_current_location(self, postman_id: str) -> Optional[PostmanLocationResponse]:
        """Get current location of a postman."""
        location = self.db.query(LocationUpdate).filter(
            LocationUpdate.postman_id == postman_id
        ).order_by(LocationUpdate.server_timestamp.desc()).first()
        
        if not location:
            return None
        
        return PostmanLocationResponse(
            postman_id=postman_id,
            lat=location.lat,
            lng=location.lng,
            accuracy=location.accuracy,
            speed=location.speed,
            heading=location.heading,
            timestamp=location.server_timestamp,
            active_parcel_id=location.active_parcel_id
        )
    
    def get_location_history(
        self,
        postman_id: str,
        from_time: datetime = None,
        to_time: datetime = None,
        limit: int = 1000
    ) -> LocationHistoryResponse:
        """Get location history for a postman."""
        if from_time is None:
            from_time = datetime.utcnow() - timedelta(hours=settings.MAX_LOCATION_HISTORY_HOURS)
        if to_time is None:
            to_time = datetime.utcnow()
        
        locations = self.db.query(LocationUpdate).filter(
            and_(
                LocationUpdate.postman_id == postman_id,
                LocationUpdate.server_timestamp >= from_time,
                LocationUpdate.server_timestamp <= to_time
            )
        ).order_by(LocationUpdate.server_timestamp.asc()).limit(limit).all()
        
        points = [
            LocationPoint(
                lat=loc.lat,
                lng=loc.lng,
                accuracy=loc.accuracy,
                timestamp=loc.server_timestamp
            )
            for loc in locations
        ]
        
        return LocationHistoryResponse(
            postman_id=postman_id,
            from_time=from_time,
            to_time=to_time,
            points=points,
            total_points=len(points)
        )
    
    def end_tracking_session(self, postman_id: str):
        """End tracking session when all deliveries complete."""
        postman = self.db.query(Postman).filter(Postman.id == postman_id).first()
        if postman:
            postman.is_on_duty = False
            self.db.commit()
