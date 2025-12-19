"""
Common response schemas.
"""
from pydantic import BaseModel
from typing import Optional, Any


class APIResponse(BaseModel):
    """Standard API response wrapper."""
    success: bool = True
    message: Optional[str] = None
    data: Optional[Any] = None


class ErrorResponse(BaseModel):
    """Error response."""
    success: bool = False
    error: str
    detail: Optional[str] = None
    error_code: Optional[str] = None
