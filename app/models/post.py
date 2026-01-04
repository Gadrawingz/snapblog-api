"""
Post Model - Blog posts table

THEORY:
- Each post belongs to one author (User)
- Slug is URL-friendly version of title
- Published posts are visible to everyone
- Draft posts only visible to author
"""

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class Post(Base):
    """
    Post table - stores all blog posts

    Fields:
    - id: Unique identifier
    - title: Post title (max 200 chars)
    - slug: URL-friendly title (unique)
    - content: Post body (markdown supported)
    - excerpt: Short preview (optional)
    - cover_image: Cover photo URL
    - is_published: Published or draft
    - published_at: Publication date
    - author_id: Foreign key to User
    - created_at: Creation timestamp
    - updated_at: Last edit timestamp

    Relationships:
    - author: The user who created this post
    - comments: All comments on this post
    - likes: All likes on this post

    THEORY - Relationships:
    One author → Many posts (one-to-many)
    One post → Many comments (one-to-many)
    One post → Many likes (one-to-many)
    """

    __tablename__ = "posts"

    # Primary key
    id = Column(String, primary_key=True, index=True)

    # Post content
    title = Column(String(200), nullable=False)
    slug = Column(String(250), unique=True, index=True, nullable=False)
    content = Column(Text, nullable=False)
    excerpt = Column(String(500), nullable=True)  # Short preview
    cover_image = Column(String(500), nullable=True)

    # Publishing
    is_published = Column(Boolean, default=False)
    published_at = Column(DateTime, nullable=True)

    # Author relationship
    author_id = Column(String, ForeignKey(
        "users.id", ondelete="CASCADE"), nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow)

    # Relationships
    author = relationship("User", back_populates="posts")
    comments = relationship(
        "Comment", back_populates="post", cascade="all, delete-orphan")
    likes = relationship("Like", back_populates="post",
                         cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Post {self.title} by {self.author_id}>"
