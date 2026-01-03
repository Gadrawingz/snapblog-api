"""
Main Application - FastAPI entry point

THEORY:
- This file starts the FastAPI application
- Registers all routes
- Configures startup/shutdown events
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.database import init_db, close_db
from app.api import auth, users, posts, comments, likes


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan events - runs on startup and shutdown

    THEORY:
    - startup: Runs once when server starts
    - shutdown: Runs once when server stops

    Example:
    - startup: Initialize database, create tables
    - shutdown: Close database connections
    """
    # Startup: Initialize database
    await init_db()
    print("✅ Database initialized")

    yield  # Application runs here

    # Shutdown: Close connections
    await close_db()
    print("❌ Database connections closed")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="A blog API built with FastAPI for learning",
    version="1.0.0",
    lifespan=lifespan
)


# CORS Configuration
# THEORY: Allows frontend (React, etc.) to call this API
# Without CORS, browsers block cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000",
                   "http://localhost:5173"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods (GET, POST, PUT, DELETE)
    allow_headers=["*"],  # Allow all headers
)


# Mount uploads directory for serving files
# This makes /uploads/avatars/abc.jpg accessible
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


# Register routers (API endpoints)
# Route for authentication operations
app.include_router(auth.router, prefix="/api")
# Route for user-related operations
app.include_router(users.router, prefix="/api")
app.include_router(posts.router, prefix="/api")
app.include_router(comments.router, prefix="/api")
app.include_router(likes.router, prefix="/api")


# Root endpoint (health check)
@app.get("/")
async def root():
    """
    Root endpoint - Check if API is running

    Visit: http://localhost:8000/

    Response:
    {
        "message": "SnapBlog API is running!",
        "docs": "http://localhost:8000/docs"
    }
    """
    return {
        "message": f"{settings.APP_NAME} is running!",
        "docs": "http://localhost:8000/docs",
        "version": "1.0.0"
    }


# Health check endpoint
@app.get("/health")
async def health():
    """
    Health check - for monitoring

    Returns:
    {
        "status": "healthy"
    }
    """
    return {"status": "healthy"}
