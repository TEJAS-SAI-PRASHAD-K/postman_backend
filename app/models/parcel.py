"""
SQLAlchemy model for Parcel with delivery tracking.
"""
from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey, Enum, Text, Integer
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class DeliveryStatus(str, enum.Enum):
    """Possible delivery statuses."""
    PENDING = "PENDING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    RESCHEDULED = "RESCHEDULED"


# Valid status transitions to prevent invalid updates
VALID_STATUS_TRANSITIONS = {
    DeliveryStatus.PENDING: [DeliveryStatus.OUT_FOR_DELIVERY],
    DeliveryStatus.OUT_FOR_DELIVERY: [
        DeliveryStatus.DELIVERED,
        DeliveryStatus.FAILED,
        DeliveryStatus.RESCHEDULED
    ],
    DeliveryStatus.FAILED: [DeliveryStatus.OUT_FOR_DELIVERY, DeliveryStatus.RESCHEDULED],
    DeliveryStatus.RESCHEDULED: [DeliveryStatus.OUT_FOR_DELIVERY],
    DeliveryStatus.DELIVERED: [],  # Terminal state
}


class Parcel(Base):
    __tablename__ = "parcels"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Parcel identification
    tracking_number = Column(String(20), unique=True, nullable=False, index=True)
    barcode = Column(String(50), index=True)
    
    # Assignment
    postman_id = Column(String(36), ForeignKey("postmen.id"), index=True)
    assigned_date = Column(DateTime, index=True)  # Date assigned for delivery
    delivery_sequence = Column(Integer)  # Order in route
    
    # Recipient info
    recipient_name = Column(String(100), nullable=False)
    recipient_phone = Column(String(15))
    recipient_address = Column(Text, nullable=False)
    recipient_pincode = Column(String(6), nullable=False, index=True)
    
    # Location (geocoded address)
    address_lat = Column(Float)
    address_lng = Column(Float)
    
    # Customer-provided location pin (preferred for navigation)
    customer_pin_lat = Column(Float)
    customer_pin_lng = Column(Float)
    customer_pin_accuracy = Column(Float)  # Accuracy in meters
    has_customer_pin = Column(Boolean, default=False)
    
    # Delivery status
    status = Column(
        Enum(DeliveryStatus),
        default=DeliveryStatus.PENDING,
        nullable=False,
        index=True
    )
    
    # Parcel details
    weight_grams = Column(Integer)
    parcel_type = Column(String(50))  # Speed Post, Registered, etc.
    cod_amount = Column(Float, default=0)  # Cash on delivery amount
    is_cod = Column(Boolean, default=False)
    
    # Delivery tracking
    out_for_delivery_at = Column(DateTime)
    delivered_at = Column(DateTime)
    failed_at = Column(DateTime)
    failure_reason = Column(String(255))
    
    # Offline sync support
    last_sync_timestamp = Column(DateTime)  # For conflict resolution
    client_update_id = Column(String(36))  # Idempotency key
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    postman = relationship("Postman", back_populates="parcels")
    status_history = relationship("DeliveryStatusHistory", back_populates="parcel")
    proof_of_delivery = relationship("ProofOfDelivery", back_populates="parcel", uselist=False)
    
    def __repr__(self):
        return f"<Parcel {self.tracking_number}: {self.status.value}>"
    
    def get_delivery_location(self) -> tuple:
        """Get best available delivery location (customer pin preferred)."""
        if self.has_customer_pin and self.customer_pin_lat and self.customer_pin_lng:
            return (self.customer_pin_lat, self.customer_pin_lng)
        return (self.address_lat, self.address_lng)
