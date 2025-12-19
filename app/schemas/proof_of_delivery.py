"""
Pydantic schemas for Proof of Delivery.
"""
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from enum import Enum


class ReceiverRelation(str, Enum):
    """Relation of receiver to addressee."""
    SELF = "SELF"
    FAMILY = "FAMILY"
    NEIGHBOR = "NEIGHBOR"
    SECURITY = "SECURITY"
    OFFICE_STAFF = "OFFICE_STAFF"
    OTHER = "OTHER"


class OTPVerifyRequest(BaseModel):
    """OTP verification request."""
    otp_code: str = Field(..., min_length=6, max_length=6)


class PhotoUploadRequest(BaseModel):
    """Photo proof metadata."""
    photo_path: str  # Path after upload
    captured_at: datetime


class ProofOfDeliveryRequest(BaseModel):
    """Complete proof of delivery submission."""
    # OTP verification (optional if already verified)
    otp_code: Optional[str] = Field(None, min_length=6, max_length=6)
    
    # Photo proof
    has_photo: bool = False
    photo_path: Optional[str] = None
    photo_captured_at: Optional[datetime] = None
    
    # Signature (optional)
    has_signature: bool = False
    signature_path: Optional[str] = None
    
    # Receiver info
    received_by_name: str = Field(..., min_length=1, max_length=100)
    received_by_relation: ReceiverRelation
    
    # Notes
    delivery_notes: Optional[str] = Field(None, max_length=500)
    
    @validator('photo_path')
    def validate_photo(cls, v, values):
        if values.get('has_photo') and not v:
            raise ValueError('photo_path is required when has_photo is True')
        return v


class ProofOfDeliveryResponse(BaseModel):
    """Response after PoD submission."""
    parcel_id: str
    tracking_number: str
    otp_verified: bool
    has_photo: bool
    has_signature: bool
    received_by_name: str
    received_by_relation: str
    submitted_at: datetime
    
    class Config:
        from_attributes = True


class GenerateOTPResponse(BaseModel):
    """Response when OTP is generated (for testing/admin)."""
    parcel_id: str
    otp_sent: bool
    message: str
