"""
Authentication Endpoints - Register and Login

THEORY:
- These are the actual API routes
- Client calls these to register/login
- Returns JWT token on success
"""

from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, UserRead, Token
from app.core.security import hash_password, verify_password, create_access_token
from app.core.dependencies import get_current_user


# Create router (collection of related endpoints)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate = Body(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Register new user

    THEORY - Request Flow:
    1. Client sends POST /api/auth/register with:
       {
           "email": "john@example.com",
           "username": "johndoe",
           "password": "SecurePass123!"
       }

    2. FastAPI validates data with UserCreate schema
    3. Check if email already exists
    4. Check if username already exists
    5. Hash the password
    6. Create user in database
    7. Return user data (without password)

    Response (201 Created):
    {
        "id": "abc123",
        "email": "john@example.com",
        "username": "johndoe",
        "avatar_url": null,
        "bio": null,
        "is_active": true,
        "created_at": "2024-01-15T10:30:00"
    }

    Errors:
    - 400: Email or username already exists
    """

    # Check if email already registered
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Check if username already taken
    result = await db.execute(
        select(User).where(User.username == user_data.username)
    )
    existing_user = result.scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )

    # Create new user
    new_user = User(
        id=str(uuid.uuid4()),  # Generate unique ID
        email=user_data.email,
        username=user_data.username,
        hashed_password=hash_password(user_data.password)
    )

    # Save to database
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)  # Get updated data (timestamps)

    return new_user


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin = Body(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Login user and return JWT token

    THEORY - Request Flow:
    1. Client sends POST /api/auth/login with:
       {
           "email": "john@example.com",
           "password": "SecurePass123!"
       }

    2. Find user by email
    3. Verify password
    4. Generate JWT token
    5. Return token

    Response (200 OK):
    {
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "token_type": "bearer"
    }

    Client then includes token in all requests:
    Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

    Errors:
    - 401: Invalid email or password
    - 403: User account deactivated
    """

    # Find user by email
    result = await db.execute(
        select(User).where(User.email == credentials.email)
    )
    user = result.scalar_one_or_none()

    # Check if user exists and password correct
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )

    # Create JWT token
    access_token = create_access_token(
        data={"user_id": user.id, "email": user.email}
    )

    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserRead)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get currently logged-in user's profile

    THEORY:
    - Requires authentication (JWT token in header)
    - Returns current user's data

    Request:
    GET /api/auth/me
    Headers:
        Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

    Response (200 OK):
    {
        "id": "abc123",
        "email": "john@example.com",
        "username": "johndoe",
        ...
    }

    Errors:
    - 401: Token missing, invalid, or expired
    """
    return current_user
