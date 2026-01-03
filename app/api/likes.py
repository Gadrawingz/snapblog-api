"""
Like Endpoints - Like/unlike posts
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
import uuid

from app.database import get_db
from app.models.user import User
from app.models.post import Post
from app.models.like import Like
from app.core.dependencies import get_current_user


router = APIRouter(prefix="/posts/{post_slug}/likes", tags=["Likes"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def like_post(
    post_slug: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Like a post

    THEORY - Toggle Behavior:
    - If not liked → Create like
    - If already liked → Return 200 (idempotent)

    Request:
    POST /api/posts/my-first-post/likes
    Headers:
        Authorization: Bearer <token>

    Response:
    {
        "message": "Post liked successfully",
        "likes_count": 5
    }
    """

    # Find post
    result = await db.execute(
        select(Post).where(Post.slug == post_slug)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Check if already liked
    result = await db.execute(
        select(Like).where(
            Like.user_id == current_user.id,
            Like.post_id == post.id
        )
    )
    existing_like = result.scalar_one_or_none()

    if existing_like:
        # Already liked (idempotent - return success)
        likes_count = await db.scalar(
            select(func.count(Like.id)).where(Like.post_id == post.id)
        )
        return {
            "message": "Post already liked",
            "likes_count": likes_count
        }

    # Create like
    new_like = Like(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        post_id=post.id
    )

    try:
        db.add(new_like)
        await db.commit()
    except IntegrityError:
        # Race condition: Another request created like simultaneously
        await db.rollback()
        pass

    # Get total likes count
    likes_count = await db.scalar(
        select(func.count(Like.id)).where(Like.post_id == post.id)
    )

    return {
        "message": "Post liked successfully",
        "likes_count": likes_count
    }


@router.delete("", status_code=status.HTTP_200_OK)
async def unlike_post(
    post_slug: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Unlike a post

    Request:
    DELETE /api/posts/my-first-post/likes
    Headers:
        Authorization: Bearer <token>

    Response:
    {
        "message": "Post unliked successfully",
        "likes_count": 4
    }
    """

    # Find post
    result = await db.execute(
        select(Post).where(Post.slug == post_slug)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Find like
    result = await db.execute(
        select(Like).where(
            Like.user_id == current_user.id,
            Like.post_id == post.id
        )
    )
    like = result.scalar_one_or_none()

    if not like:
        # Not liked (idempotent - return success)
        likes_count = await db.scalar(
            select(func.count(Like.id)).where(Like.post_id == post.id)
        )
        return {
            "message": "Post not liked",
            "likes_count": likes_count
        }

    # Delete like
    await db.delete(like)
    await db.commit()

    # Get updated likes count
    likes_count = await db.scalar(
        select(func.count(Like.id)).where(Like.post_id == post.id)
    )

    return {
        "message": "Post unliked successfully",
        "likes_count": likes_count
    }


@router.get("", status_code=status.HTTP_200_OK)
async def get_likes_info(
    post_slug: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user) if False else None
):
    """
    Get likes info for post

    Request:
    GET /api/posts/my-first-post/likes

    Response:
    {
        "likes_count": 5,
        "liked_by_current_user": true
    }
    """

    # Find post
    result = await db.execute(
        select(Post).where(Post.slug == post_slug)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Get total likes count
    likes_count = await db.scalar(
        select(func.count(Like.id)).where(Like.post_id == post.id)
    )

    # Check if current user liked (if authenticated)
    liked_by_current_user = False
    if current_user:
        result = await db.execute(
            select(Like).where(
                Like.user_id == current_user.id,
                Like.post_id == post.id
            )
        )
        liked_by_current_user = result.scalar_one_or_none() is not None

    return {
        "likes_count": likes_count,
        "liked_by_current_user": liked_by_current_user
    }
