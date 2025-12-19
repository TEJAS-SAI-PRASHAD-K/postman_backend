"""
Dependencies for FastAPI dependency injection.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.postman import Postman

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_postman(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> Postman:
    """Get current authenticated postman from JWT token."""
    payload = decode_token(token)
    
    postman_id = payload.get("sub")
    if not postman_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    postman = db.query(Postman).filter(Postman.id == postman_id).first()
    if not postman:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not postman.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )
    
    return postman


def verify_postman_owns_resource(postman_id: str, current_postman: Postman):
    """Verify current user is accessing their own resources."""
    if current_postman.id != postman_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this resource"
        )
