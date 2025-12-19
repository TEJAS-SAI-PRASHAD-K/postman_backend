"""
Authentication endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.auth_service import AuthService
from app.schemas.auth import LoginRequest, TokenResponse, PostmanProfile
from app.api.deps import get_current_postman
from app.models.postman import Postman

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Authenticate postman and return JWT token.
    
    Uses OAuth2 password flow for compatibility with standard clients.
    - username: Employee ID
    - password: Password
    """
    auth_service = AuthService(db)
    return auth_service.authenticate(form_data.username, form_data.password)


@router.post("/login/json", response_model=TokenResponse)
async def login_json(
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate postman using JSON body.
    Alternative to OAuth2 form-based login.
    """
    auth_service = AuthService(db)
    return auth_service.authenticate(credentials.employee_id, credentials.password)


@router.get("/me", response_model=PostmanProfile)
async def get_current_user(
    current_postman: Postman = Depends(get_current_postman)
):
    """Get current authenticated postman's profile."""
    return PostmanProfile(
        id=current_postman.id,
        employee_id=current_postman.employee_id,
        name=current_postman.name,
        phone=current_postman.phone,
        post_office_code=current_postman.post_office_code,
        beat_area=current_postman.beat_area,
        is_on_duty=current_postman.is_on_duty
    )
