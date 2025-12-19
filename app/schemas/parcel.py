"""
Pydantic schemas for Parcel and Delivery operations.
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class DeliveryStatus(str, Enum):
    """Delivery status enum for schemas."""
    PENDING = "PENDING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    RESCHEDULED = "RESCHEDULED"


class LocationPin(BaseModel):
    """Customer-provided location pin."""
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    accuracy: Optional[float] = Field(None, ge=0, description="Accuracy in meters")


class ParcelBase(BaseModel):
    """Base parcel fields."""
    tracking_number: str
    recipient_name: str
    recipient_phone: Optional[str]
    recipient_address: str
    recipient_pincode: str = Field(..., min_length=6, max_length=6)


class ParcelListItem(ParcelBase):
    """Parcel item for delivery list."""
    id: str
    status: DeliveryStatus
    delivery_sequence: Optional[int]
    parcel_type: Optional[str]
    is_cod: bool
    cod_amount: float
    has_customer_pin: bool
    
    # Best available location for navigation
    delivery_lat: Optional[float]
    delivery_lng: Optional[float]
    
    class Config:
        from_attributes = True


class ParcelDetail(ParcelListItem):
    """Detailed parcel info."""
    barcode: Optional[str]
    weight_grams: Optional[int]
    address_lat: Optional[float]
    address_lng: Optional[float]
    customer_pin_lat: Optional[float]
    customer_pin_lng: Optional[float]
    out_for_delivery_at: Optional[datetime]
    delivered_at: Optional[datetime]
    failed_at: Optional[datetime]
    failure_reason: Optional[str]
    
    class Config:
        from_attributes = True


class DeliveryListResponse(BaseModel):
    """Response for daily delivery list."""
    date: datetime
    postman_id: str
    total_parcels: int
    pending_count: int
    delivered_count: int
    failed_count: int
    parcels: List[ParcelListItem]


# --- Status Update Schemas ---

class FailureReason(str, Enum):
    """Predefined failure reasons."""
    CUSTOMER_NOT_AVAILABLE = "CUSTOMER_NOT_AVAILABLE"
    WRONG_ADDRESS = "WRONG_ADDRESS"
    ADDRESS_NOT_FOUND = "ADDRESS_NOT_FOUND"
    CUSTOMER_REFUSED = "CUSTOMER_REFUSED"
    COD_NOT_READY = "COD_NOT_READY"
    ACCESS_RESTRICTED = "ACCESS_RESTRICTED"
    WEATHER_ISSUE = "WEATHER_ISSUE"
    OTHER = "OTHER"


class StatusUpdateRequest(BaseModel):
    """Request to update delivery status."""
    new_status: DeliveryStatus
    
    # Location at time of update
    lat: Optional[float] = Field(None, ge=-90, le=90)
    lng: Optional[float] = Field(None, ge=-180, le=180)
    
    # Failure details (required if status is FAILED)
    failure_reason: Optional[FailureReason] = None
    failure_notes: Optional[str] = Field(None, max_length=500)
    
    # Offline sync support
    client_timestamp: Optional[datetime] = None  # When app recorded the change
    client_update_id: Optional[str] = Field(None, max_length=36)  # Idempotency key
    
    @validator('failure_reason')
    def validate_failure_reason(cls, v, values):
        if values.get('new_status') == DeliveryStatus.FAILED and not v:
            raise ValueError('failure_reason is required when status is FAILED')
        return v


class StatusUpdateResponse(BaseModel):
    """Response after status update."""
    parcel_id: str
    tracking_number: str
    previous_status: DeliveryStatus
    new_status: DeliveryStatus
    updated_at: datetime
    is_duplicate: bool = False  # True if idempotent replay


class LocationPinResponse(BaseModel):
    """Response for location pin query."""
    parcel_id: str
    has_customer_pin: bool
    customer_pin: Optional[LocationPin] = None
    address_location: Optional[LocationPin] = None
    preferred_location: Optional[LocationPin] = None  # Best available
