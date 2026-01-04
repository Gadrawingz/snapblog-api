"""
User Endpoints - Profile management and avatar upload

THEORY:
- Update profile info
- Upload/change avatar
- View user profiles
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.database import get_db
from app.models.user import User
from app.schemas.user import UserRead, UserUpdate
from app.core.dependencies import get_current_user
from app.core.storage import storage


router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
async def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's profile

    Request:
    GET /api/users/me
    Headers:
        Authorization: Bearer <token>

    Response:
    {
        "id": "abc123",
        "email": "john@example.com",
        "username": "johndoe",
        "avatar_url": "/uploads/avatars/xyz.jpg",
        "bio": "Software developer",
        ...
    }
    """
    return current_user


@router.put("/me", response_model=UserRead)
async def update_my_profile(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user's profile

    THEORY:
    - User can update username and bio
    - Email cannot be changed (requires verification)
    - Username must be unique

    Request:
    PUT /api/users/me
    Headers:
        Authorization: Bearer <token>
    Body:
    {
        "username": "new_username",
        "bio": "New bio text"
    }
    """

    # Check if username is being changed and if it's already taken
    if user_data.username and user_data.username != current_user.username:
        result = await db.execute(
            select(User).where(User.username == user_data.username)
        )
        existing_user = result.scalar_one_or_none()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken"
            )
        current_user.username = user_data.username

    # Update bio
    if user_data.bio is not None:
        current_user.bio = user_data.bio

    # Save changes
    await db.commit()
    await db.refresh(current_user)

    return current_user


@router.post("/me/avatar", response_model=UserRead)
async def upload_avatar(
    file: UploadFile = File(...,
                            description="Profile picture (JPG, PNG, WebP, max 5MB)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload or change profile picture

    THEORY - Multipart Form Data:
    - Content-Type: multipart/form-data
    - Contains file + metadata
    - FastAPI automatically handles file parsing

    Request:
    POST /api/users/me/avatar
    Headers:
        Authorization: Bearer <token>
        Content-Type: multipart/form-data
    Body:
        file: <image file>

    Response:
    {
        "id": "abc123",
        "avatar_url": "/uploads/avatars/new-avatar.jpg",
        ...
    }

    Process:
    1. Receive file
    2. Validate (type, size)
    3. Delete old avatar if exists
    4. Save new avatar
    5. Update user record
    6. Return updated user
    """

    # Delete old avatar if exists
    if current_user.avatar_url:
        storage.delete_file(current_user.avatar_url)

    # Save new avatar
    avatar_url = await storage.save_avatar(file)

    # Update user record
    current_user.avatar_url = avatar_url
    await db.commit()
    await db.refresh(current_user)

    return current_user


@router.delete("/me/avatar", response_model=UserRead)
async def delete_avatar(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove profile picture

    Request:
    DELETE /api/users/me/avatar
    Headers:
        Authorization: Bearer <token>

    Response:
    {
        "id": "abc123",
        "avatar_url": null,
        ...
    }
    """

    # Delete file from disk
    if current_user.avatar_url:
        storage.delete_file(current_user.avatar_url)
        current_user.avatar_url = None
        await db.commit()
        await db.refresh(current_user)

    return current_user


@router.get("/{username}", response_model=UserRead)
async def get_user_by_username(
    username: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get user profile by username (public)

    THEORY:
    - Anyone can view user profiles
    - No authentication required
    - Used for viewing other users

    Request:
    GET /api/users/johndoe

    Response:
    {
        "id": "abc123",
        "username": "johndoe",
        "avatar_url": "/uploads/avatars/xyz.jpg",
        "bio": "Software developer",
        ...
    }

    Errors:
    - 404: User not found
    """

    result = await db.execute(
        select(User).where(User.username == username)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return user
