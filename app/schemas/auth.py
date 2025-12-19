"""
Pydantic schemas for authentication.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class LoginRequest(BaseModel):
    """Login credentials."""
    employee_id: str = Field(..., min_length=1, max_length=20, description="India Post employee ID")
    password: str = Field(..., min_length=6, description="Password")


class TokenResponse(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # Seconds until expiration


class PostmanProfile(BaseModel):
    """Current user profile."""
    id: str
    employee_id: str
    name: str
    phone: str
    post_office_code: str
    beat_area: Optional[str]
    is_on_duty: bool
    
    class Config:
        from_attributes = True
