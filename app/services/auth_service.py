"""
Authentication service.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.postman import Postman
from app.core.security import verify_password, create_access_token, get_password_hash
from app.schemas.auth import TokenResponse
from app.core.config import get_settings

settings = get_settings()


class AuthService:
    """Handle authentication operations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def authenticate(self, employee_id: str, password: str) -> TokenResponse:
        """Authenticate postman and return JWT token."""
        postman = self.db.query(Postman).filter(
            Postman.employee_id == employee_id
        ).first()
        
        if not postman:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not verify_password(password, postman.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        if not postman.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated",
            )
        
        # Create JWT token
        token_data = {
            "sub": postman.id,
            "employee_id": postman.employee_id,
            "post_office_code": postman.post_office_code,
        }
        access_token = create_access_token(token_data)
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    
    def get_postman_by_id(self, postman_id: str) -> Postman:
        """Get postman by ID."""
        postman = self.db.query(Postman).filter(Postman.id == postman_id).first()
        if not postman:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Postman not found"
            )
        return postman
    
    def create_postman(
        self,
        employee_id: str,
        password: str,
        name: str,
        phone: str,
        post_office_code: str,
        beat_area: str = None
    ) -> Postman:
        """Create a new postman (for seeding/admin)."""
        existing = self.db.query(Postman).filter(
            Postman.employee_id == employee_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Employee ID already exists"
            )
        
        postman = Postman(
            employee_id=employee_id,
            password_hash=get_password_hash(password),
            name=name,
            phone=phone,
            post_office_code=post_office_code,
            beat_area=beat_area
        )
        self.db.add(postman)
        self.db.commit()
        self.db.refresh(postman)
        return postman
