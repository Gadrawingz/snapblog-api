"""
Comment Model - Comments on blog posts

THEORY:
- Each comment belongs to one post
- Each comment has one author (User)
- Comments can be nested (optional: parent_id)
"""

from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class Comment(Base):
    """
    Comment table - stores comments on posts

    Fields:
    - id: Unique identifier
    - content: Comment text
    - post_id: Which post this comment is on
    - author_id: Who wrote this comment
    - parent_id: Reply to another comment (optional)
    - created_at: When comment was posted
    - updated_at: Last edit timestamp

    Relationships:
    - post: The post this comment belongs to
    - author: The user who wrote this comment
    - parent: Parent comment (if this is a reply)
    - replies: Child comments (replies to this comment)

    THEORY - Nested Comments:
    Comment 1 (parent_id = None)
      ├─ Reply 1 (parent_id = Comment 1)
      └─ Reply 2 (parent_id = Comment 1)
           └─ Reply 3 (parent_id = Reply 2)
    """

    __tablename__ = "comments"

    # Primary key
    id = Column(String, primary_key=True, index=True)

    # Comment content
    content = Column(Text, nullable=False)

    # Foreign keys
    post_id = Column(String, ForeignKey(
        "posts.id", ondelete="CASCADE"), nullable=False)
    author_id = Column(String, ForeignKey(
        "users.id", ondelete="CASCADE"), nullable=False)
    parent_id = Column(String, ForeignKey(
        "comments.id", ondelete="CASCADE"), nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow)

    # Relationships
    post = relationship("Post", back_populates="comments")
    author = relationship("User", back_populates="comments")

    # Self-referential relationship for nested comments
    parent = relationship("Comment", remote_side=[
                          id], back_populates="replies")
    replies = relationship(
        "Comment", back_populates="parent", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Comment by {self.author_id} on post {self.post_id}>"
