"""
Post Schemas - Define post data structures

THEORY:
- PostCreate: Data needed to create post
- PostUpdate: Data that can be changed
- PostRead: Data returned to client (includes author info)
"""

from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional


class PostCreate(BaseModel):
    """
    Schema for creating a post

    Request:
    {
        "title": "My First Post",
        "content": "# Hello World\\n\\nThis is **markdown**",
        "excerpt": "A short preview",
        "is_published": false
    }

    THEORY:
    - Title required (will generate slug automatically)
    - Content required (markdown supported)
    - Excerpt optional (auto-generated from content if missing)
    - is_published default false (start as draft)
    """
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=10)
    excerpt: Optional[str] = Field(None, max_length=500)
    is_published: bool = Field(default=False)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Getting Started with FastAPI",
                "content": "# Introduction\\n\\nFastAPI is amazing!\\n\\n## Features\\n- Fast\\n- Easy\\n- Well documented",
                "excerpt": "Learn the basics of FastAPI",
                "is_published": False
            }
        }
    )


class PostUpdate(BaseModel):
    """
    Schema for updating a post

    All fields optional (update any combination)
    """
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    content: Optional[str] = Field(None, min_length=10)
    excerpt: Optional[str] = Field(None, max_length=500)
    is_published: Optional[bool] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Updated Title",
                "content": "Updated content with **markdown**",
                "is_published": True
            }
        }
    )


class AuthorPreview(BaseModel):
    """
    Minimal author info (for post list)

    THEORY:
    - Don't return full user object (too much data)
    - Just show what's needed (username, avatar)
    """
    id: str
    username: str
    avatar_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class PostRead(BaseModel):
    """
    Schema for returning post data

    Response:
    {
        "id": "xyz789",
        "title": "My First Post",
        "slug": "my-first-post",
        "content": "Full markdown content...",
        "excerpt": "Short preview",
        "cover_image": "/uploads/covers/abc.jpg",
        "is_published": true,
        "published_at": "2024-01-15T10:30:00",
        "author": {
            "id": "abc123",
            "username": "johndoe",
            "avatar_url": "/uploads/avatars/xyz.jpg"
        },
        "created_at": "2024-01-15T10:00:00",
        "updated_at": "2024-01-15T10:30:00"
    }
    """
    id: str
    title: str
    slug: str
    content: str
    excerpt: Optional[str] = None
    cover_image: Optional[str] = None
    is_published: bool
    published_at: Optional[datetime] = None
    author: AuthorPreview
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PostPreview(BaseModel):
    """
    Minimal post info (for list views)

    THEORY:
    - List view doesn't need full content
    - Just show preview (title, excerpt, author)
    - Faster API response (less data)

    Used in:
    - GET /api/posts (list all posts)
    - User profile (show user's posts)
    """
    id: str
    title: str
    slug: str
    excerpt: Optional[str] = None
    cover_image: Optional[str] = None
    is_published: bool
    published_at: Optional[datetime] = None
    author: AuthorPreview
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Added this to the very end of app/schemas/post.py
PostRead.model_rebuild()
PostPreview.model_rebuild()
