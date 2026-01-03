"""
Comment Schemas - Comment data structures
"""

from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


class CommentCreate(BaseModel):
    """
    Schema for creating comment

    Request:
    {
        "content": "Great post!",
        "parent_id": null  // or comment_id if replying
    }
    """
    content: str = Field(..., min_length=1, max_length=2000)
    parent_id: Optional[str] = Field(
        None, description="Parent comment ID for replies")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "content": "Great post! Very helpful.",
                "parent_id": None
            }
        }
    )


class CommentUpdate(BaseModel):
    """
    Schema for updating comment
    """
    content: str = Field(..., min_length=1, max_length=2000)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "content": "Updated comment text"
            }
        }
    )


class CommentAuthor(BaseModel):
    """
    Minimal author info for comments
    """
    id: str
    username: str
    avatar_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CommentRead(BaseModel):
    """
    Schema for returning comment

    THEORY:
    - Includes author info
    - Shows created/updated timestamps
    - Can include replies (nested)

    Response:
    {
        "id": "xyz",
        "content": "Great post!",
        "author": {
            "username": "johndoe",
            "avatar_url": "..."
        },
        "created_at": "2024-01-15T10:30:00",
        "updated_at": "2024-01-15T10:30:00",
        "replies": []  // Nested replies
    }
    """
    id: str
    content: str
    post_id: str
    parent_id: Optional[str] = None
    author: CommentAuthor
    created_at: datetime
    updated_at: datetime
    replies: List['CommentRead'] = []  # Nested comments

    model_config = ConfigDict(from_attributes=True)


# Allow nested replies (self-referential)
CommentRead.model_rebuild()
