"""
SQLAlchemy model for Proof of Delivery.
Supports OTP, photo, and signature verification.
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base


class ProofOfDelivery(Base):
    __tablename__ = "proof_of_delivery"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    parcel_id = Column(String(36), ForeignKey("parcels.id"), nullable=False, unique=True, index=True)
    
    # OTP Verification
    otp_verified = Column(Boolean, default=False)
    otp_code = Column(String(6))  # Generated OTP
    otp_verified_at = Column(DateTime)
    
    # Photo proof
    has_photo = Column(Boolean, default=False)
    photo_path = Column(String(255))  # File path or cloud storage key
    photo_captured_at = Column(DateTime)
    
    # Signature (optional)
    has_signature = Column(Boolean, default=False)
    signature_path = Column(String(255))
    
    # Receiver info
    received_by_name = Column(String(100))
    received_by_relation = Column(String(50))  # Self, Family, Neighbor, etc.
    
    # Additional notes
    delivery_notes = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    parcel = relationship("Parcel", back_populates="proof_of_delivery")
    
    def __repr__(self):
        return f"<ProofOfDelivery {self.parcel_id}: OTP={self.otp_verified}, Photo={self.has_photo}>"
