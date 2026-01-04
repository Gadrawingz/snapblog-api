"""
User Model - Database table for users

THEORY:
- This defines the structure of the 'users' table
- SQLAlchemy converts this class to SQL automatically
- Relationships define connections to other tables
"""

from sqlalchemy import Column, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class User(Base):
    """
    User table - stores all registered users

    Fields:
    - id: Unique identifier (auto-generated)
    - email: User's email (unique, for login)
    - username: Display name
    - hashed_password: Encrypted password (never store plain password!)
    - avatar_url: Path to profile picture
    - bio: User's bio/description
    - is_active: Can user login? (for banning users)
    - created_at: When user registered
    - updated_at: Last profile update

    Relationships:
    - posts: All posts created by this user
    - comments: All comments by this user
    - likes: All likes by this user
    """

    __tablename__ = "users"

    # Primary key (unique ID for each user)
    id = Column(String, primary_key=True, index=True)

    # Authentication fields
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)

    # Profile fields
    avatar_url = Column(String(500), nullable=True)
    bio = Column(Text, nullable=True)

    # Status
    is_active = Column(Boolean, default=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow,
                        onupdate=datetime.utcnow)

    # Relationships (connections to other tables)
    posts = relationship("Post", back_populates="author",
                         cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="author")
    likes = relationship("Like", back_populates="user")

    def __repr__(self):
        """String representation (for debugging)"""
        return f"<User {self.username} ({self.email})>"
