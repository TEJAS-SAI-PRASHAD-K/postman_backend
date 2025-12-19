"""
SQLAlchemy model for Postman (delivery personnel).
"""
from sqlalchemy import Column, String, Boolean, DateTime, Integer
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base


class Postman(Base):
    __tablename__ = "postmen"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Authentication
    employee_id = Column(String(20), unique=True, nullable=False, index=True)  # India Post employee ID
    password_hash = Column(String(255), nullable=False)
    
    # Personal info
    name = Column(String(100), nullable=False)
    phone = Column(String(15), nullable=False)
    
    # Assignment
    post_office_code = Column(String(10), nullable=False, index=True)  # PIN code of assigned post office
    beat_area = Column(String(100))  # Delivery beat/route area
    
    # Status
    is_active = Column(Boolean, default=True)
    is_on_duty = Column(Boolean, default=False)  # Currently on delivery duty
    
    # Tracking
    last_known_lat = Column(String(20))
    last_known_lng = Column(String(20))
    last_location_update = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    parcels = relationship("Parcel", back_populates="postman")
    location_updates = relationship("LocationUpdate", back_populates="postman")
    
    def __repr__(self):
        return f"<Postman {self.employee_id}: {self.name}>"
