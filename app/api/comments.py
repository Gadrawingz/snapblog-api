"""
Comment Endpoints - CRUD operations for comments
"""

from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List
import uuid

from app.database import get_db
from app.models.user import User
from app.models.post import Post
from app.models.comment import Comment
from app.schemas.comment import CommentCreate, CommentUpdate, CommentRead
from app.core.dependencies import get_current_user


router = APIRouter(prefix="/posts/{post_slug}/comments", tags=["Comments"])


@router.post("", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
async def create_comment(
    post_slug: str,
    comment_data: CommentCreate = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create comment on post

    THEORY - Flow:
    1. Find post by slug
    2. If parent_id provided, verify parent comment exists
    3. Create comment
    4. Return with author info

    Request:
    POST /api/posts/my-first-post/comments
    Headers:
        Authorization: Bearer <token>
    Body:
    {
        "content": "Great post!",
        "parent_id": null
    }

    Response:
    {
        "id": "xyz",
        "content": "Great post!",
        "author": {...},
        "replies": []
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

    # If replying to comment, verify parent exists
    if comment_data.parent_id:
        result = await db.execute(
            select(Comment).where(
                Comment.id == comment_data.parent_id,
                Comment.post_id == post.id
            )
        )
        parent_comment = result.scalar_one_or_none()

        if not parent_comment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Parent comment not found"
            )

    # Create comment
    new_comment = Comment(
        id=str(uuid.uuid4()),
        content=comment_data.content,
        post_id=post.id,
        author_id=current_user.id,
        parent_id=comment_data.parent_id
    )

    db.add(new_comment)
    await db.commit()
    await db.refresh(new_comment)

    # Load author relationship
    await db.refresh(new_comment, ["author"])

    return new_comment


@router.get("", response_model=List[CommentRead])
async def list_comments(
    post_slug: str,
    db: AsyncSession = Depends(get_db)
):
    """
    List all comments on post

    THEORY - Nested Structure:
    - Returns only top-level comments (parent_id = None)
    - Each comment includes nested replies
    - Creates comment tree structure

    Response:
    [
        {
            "id": "1",
            "content": "Top comment",
            "replies": [
                {
                    "id": "2",
                    "content": "Reply to comment 1",
                    "replies": []
                }
            ]
        },
        {
            "id": "3",
            "content": "Another top comment",
            "replies": []
        }
    ]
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

    # Get top-level comments (parent_id = None)
    result = await db.execute(
        select(Comment)
        .where(Comment.post_id == post.id, Comment.parent_id == None)
        .options(
            selectinload(Comment.author),
            selectinload(Comment.replies).selectinload(Comment.author)
        )
        .order_by(Comment.created_at.asc())
    )
    comments = result.scalars().all()

    return comments


@router.put("/{comment_id}", response_model=CommentRead)
async def update_comment(
    post_slug: str,
    comment_id: str,
    comment_data: CommentUpdate = Body(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update comment

    THEORY:
    - Only author can update their comment
    - Can only update content (not parent_id)

    Request:
    PUT /api/posts/my-first-post/comments/xyz
    Headers:
        Authorization: Bearer <token>
    Body:
    {
        "content": "Updated comment text"
    }
    """

    # Find comment
    result = await db.execute(
        select(Comment)
        .where(Comment.id == comment_id)
        .options(selectinload(Comment.author))
    )
    comment = result.scalar_one_or_none()

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found"
        )

    # Check ownership
    if comment.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own comments"
        )

    # Update content
    comment.content = comment_data.content

    await db.commit()
    await db.refresh(comment)

    return comment


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    post_slug: str,
    comment_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete comment

    THEORY:
    - Only author can delete their comment
    - Cascade deletes all replies (ondelete="CASCADE")

    Request:
    DELETE /api/posts/my-first-post/comments/xyz
    Headers:
        Authorization: Bearer <token>

    Response:
    (empty - 204 No Content)
    """

    # Find comment
    result = await db.execute(
        select(Comment).where(Comment.id == comment_id)
    )
    comment = result.scalar_one_or_none()

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found"
        )

    # Check ownership
    if comment.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own comments"
        )

    # Delete (cascade deletes replies)
    await db.delete(comment)
    await db.commit()

    return None
