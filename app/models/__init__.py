"""
Models package - Import all models for Alembic
"""

from app.models.user import User
from app.models.post import Post

__all__ = ["User", "Post"]
