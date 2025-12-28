from datetime import datetime, timedelta
from typing import Optional
from passlib.context import CryptContext
from jose import JWTError, jwt

from app.config import settings


# Password hashing context
# bcrypt = industry-standard hashing algorithm
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Hash a plain password

    THEORY:
    - Takes plain password: "password123"
    - Returns hash: "$2b$12$xyz..."
    - Same password = different hash each time (salt)
    - Can't reverse engineer original password
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Check if password matches hash

    THEORY:
    - User enters: "password123"
    - We compare with stored hash
    - Returns True if match, False if not

    Example:
        # During login
        user_input = "password123"
        stored_hash = "$2b$12$xyz..."

        if verify_password(user_input, stored_hash):
            print("Correct password!")
        else:
            print("Wrong password!")
    """
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create JWT access token

    THEORY:
    - JWT = JSON Web Token (encoded user info)
    - Like a temporary ID card
    - Contains user_id, email, expiration time
    - Can be decoded to get user info
    - Used to stay logged in

    Token structure (3 parts separated by dots):
    header.payload.signature
    eyJhbGc...  .  eyJzdWI...  .  SflKxwRJ...
    """
    to_encode = data.copy()

    # Set expiration time (default 60 minutes from settings)
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    # Add expiration to token data
    to_encode.update({"exp": expire})

    # Encode token with secret key
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )

    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """
    Decode JWT token and extract data

    THEORY:
    - Takes encoded token
    - Verifies signature (checks if valid)
    - Returns user data if valid
    - Returns None if invalid/expired

    Example:
        token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
        data = decode_access_token(token)
        # data = {"user_id": "abc123", "email": "john@example.com"}

        # If token expired or invalid:
        # data = None
    """
    try:
        # Decode and verify
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        # Token invalid or expired
        return None
