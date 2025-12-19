"""
SQLAlchemy model for Location Updates.
Stores GPS trail of postman during delivery.
"""
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Integer, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base


class LocationUpdate(Base):
    __tablename__ = "location_updates"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    postman_id = Column(String(36), ForeignKey("postmen.id"), nullable=False, index=True)
    
    # GPS coordinates
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    accuracy = Column(Float)  # Accuracy in meters
    altitude = Column(Float)
    speed = Column(Float)  # Speed in m/s
    heading = Column(Float)  # Direction in degrees
    
    # Battery info (for optimizing tracking frequency)
    battery_level = Column(Integer)  # 0-100
    is_charging = Column(Boolean)
    
    # Timestamps
    client_timestamp = Column(DateTime, nullable=False)  # When GPS was captured
    server_timestamp = Column(DateTime, default=datetime.utcnow)  # When received
    
    # Delivery context
    active_parcel_id = Column(String(36))  # Currently navigating to
    
    # Relationships
    postman = relationship("Postman", back_populates="location_updates")
    
    def __repr__(self):
        return f"<LocationUpdate {self.postman_id}: ({self.lat}, {self.lng})>"


# Index for efficient queries
from sqlalchemy import Index
Index('idx_location_postman_time', LocationUpdate.postman_id, LocationUpdate.server_timestamp)
