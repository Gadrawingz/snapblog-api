"""
Dependencies - Reusable functions for endpoints

THEORY:
- Dependencies inject data into endpoints
- Like helpers that run before endpoint
- FastAPI calls them automatically
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.user import User
from app.core.security import decode_access_token


# Security scheme for Swagger UI (shows lock icon)
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get currently logged-in user from JWT token

    THEORY:
    - Extracts token from Authorization header
    - Decodes token to get user_id
    - Fetches user from database
    - Returns user object

    Flow:
    1. Client sends: Authorization: Bearer eyJhbGc...
    2. Extract token: eyJhbGc...
    3. Decode token: {"user_id": "abc123"}
    4. Query database: SELECT * FROM users WHERE id='abc123'
    5. Return user object

    Usage in endpoint:
        @app.get("/profile")
        async def get_profile(user: User = Depends(get_current_user)):
            # user is now the logged-in user
            return {"username": user.username}
    """

    # Get token from Authorization header
    token = credentials.credentials

    # Decode token
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user_id from token
    user_id: str = payload.get("user_id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch user from database
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get current user and ensure they're active

    This is a shortcut that combines get_current_user + active check

    Usage:
        @app.delete("/account")
        async def delete_account(user: User = Depends(get_current_active_user)):
            # user is definitely active
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    return current_user
