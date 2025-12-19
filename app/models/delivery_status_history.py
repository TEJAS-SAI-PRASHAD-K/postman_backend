"""
SQLAlchemy model for Delivery Status History.
Tracks all status changes for audit trail.
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Float, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base
from app.models.parcel import DeliveryStatus


class DeliveryStatusHistory(Base):
    __tablename__ = "delivery_status_history"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    parcel_id = Column(String(36), ForeignKey("parcels.id"), nullable=False, index=True)
    
    # Status change
    previous_status = Column(Enum(DeliveryStatus))
    new_status = Column(Enum(DeliveryStatus), nullable=False)
    
    # Who made the change
    changed_by_postman_id = Column(String(36), ForeignKey("postmen.id"))
    
    # Location at time of status change
    lat = Column(Float)
    lng = Column(Float)
    
    # Additional info
    notes = Column(Text)
    failure_reason = Column(String(255))
    
    # Offline sync support
    client_timestamp = Column(DateTime)  # When app recorded the change
    server_timestamp = Column(DateTime, default=datetime.utcnow)  # When server received it
    client_update_id = Column(String(36), unique=True, index=True)  # Idempotency key
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    parcel = relationship("Parcel", back_populates="status_history")
    
    def __repr__(self):
        return f"<StatusHistory {self.parcel_id}: {self.previous_status} -> {self.new_status}>"
