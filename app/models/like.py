"""
Like Model - User likes on posts

THEORY:
- Many-to-many relationship between User and Post
- One user can like many postss
- One post can be liked by many users
- Constraint: User can like same post only once
"""

from sqlalchemy import Column, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class Like(Base):
    """
    Like table - stores post likes
    
    Fields:
    - id: Unique identifier
    - user_id: Who liked the post
    - post_id: Which post was liked
    - created_at: When the like happened
    
    Relationships:
    - user: The user who liked
    - post: The post that was liked
    
    Constraints:
    - Unique (user_id, post_id): User can like post only once
    
    THEORY - Like System:
    User clicks "like" → Create Like record
    User clicks "unlike" → Delete Like record
    
    Count likes: SELECT COUNT(*) FROM likes WHERE post_id = 'xyz'
    Check if user liked: SELECT * FROM likes WHERE user_id='abc' AND post_id='xyz'
    """
    
    __tablename__ = "likes"
    
    # Primary key
    id = Column(String, primary_key=True, index=True)
    
    # Foreign keys
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    post_id = Column(String, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="likes")
    post = relationship("Post", back_populates="likes")
    
    # Constraint: User can like post only once
    __table_args__ = (
        UniqueConstraint('user_id', 'post_id', name='unique_user_post_like'),
    )
    
    def __repr__(self):
        return f"<Like by {self.user_id} on {self.post_id}>"