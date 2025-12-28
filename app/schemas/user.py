"""
User Schemas - Define what data looks like for API

THEORY:
- Pydantic validates incoming data automatically
- Prevents bad data from reaching database
- Auto-generates API documentation

Types of Schemas:
- Create: Data needed to create user (email, password)
- Read: Data returned to client (no password!)
- Update: Data that can be changed
"""

from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    """
    Schema for user registration

    This is what client sends when creating account:
    {
        "email": "john@example.com",
        "username": "johndoe",
        "password": "SecurePass123!"
    }

    THEORY:
    - EmailStr validates email format automatically
    - Field() adds validation rules
    - Pydantic checks this before reaching database
    """
    email: EmailStr = Field(..., description="User's email address")
    username: str = Field(..., min_length=3, max_length=50,
                          description="Unique username")
    password: str = Field(..., min_length=8, max_length=100,
                          description="Password (min 8 characters)")

    # Example for documentation
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "john@legend.com",
                "username": "johnlegend",
                "password": "SecurePass123!"
            }
        }
    )


class UserLogin(BaseModel):
    """
    Schema for user login

    Client sends:
    {
        "email": "john@example.com",
        "password": "SecurePass123!"
    }
    """
    email: EmailStr = Field(..., description="User's email")
    password: str = Field(..., description="User's password")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "john@example.com",
                "password": "SecurePass123!"
            }
        }
    )


class UserUpdate(BaseModel):
    """
    Schema for updating user profile

    All fields optional (user can update any combination)
    """

    username: Optional[str] = Field(None, min_length=3, max_length=50)
    bio: Optional[str] = Field(None, max_length=500)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "john_updated",
                "bio": "Software developer and blogger"
            }
        }
    )


class UserRead(BaseModel):
    """
    Schema for returning user data

    This is what API returns to client

    IMPORTANT: Never return password (even hashed)!

    Response:
    {
        "id": "abc123",
        "email": "john@example.com",
        "username": "johndoe",
        "avatar_url": "/uploads/avatars/abc123.jpg",
        "bio": "Software developer",
        "is_active": true,
        "created_at": "2024-01-15T10:30:00"
    }
    """
    id: str
    email: EmailStr
    username: str
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    """
    Schema for JWT token response

    After successful login:
    {
        "access_token": "eyJ...",
        "token_type": "bearer"
    }
    """
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """
    Schema for data stored inside JWT token

    When we decode token, we get:
    {
        "user_id": "abc123",
        "email": "john@example.com"
    }
    """
    user_id: Optional[str] = None
    email: Optional[str] = None
