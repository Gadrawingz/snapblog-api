"""
Database Configuration

This file sets up the connection to PostgreSQL database.

THEORY:
- SQLAlchemy = Python library to talk to databases
- Async = Can handle multiple database operations simultaneously
- Session = Temporary connection to database (like opening a file)
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

from app.config import settings


# Create database engine (the connection)
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # Show SQL queries when DEBUG=True
    future=True
)


# Session factory (creates database sessions)
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


# Base class for all database models
# All tables will inherit from this
Base = declarative_base()


async def get_db() -> AsyncSession:
    """
    Dependency that provides database session

    THEORY:
    - FastAPI will call this function for each request
    - Creates a session (connection)
    - Yields it (gives it to endpoint)
    - Closes it automatically (even if error occurs)

    Usage in endpoint:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            # db is now a database connection
            result = await db.execute(select(User))
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """
    Initialize database - create all tables

    This runs once when application starts
    """
    async with engine.begin() as conn:
        # Create all tables defined in models
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """
    Close database connections

    This runs when application shuts down
    """
    await engine.dispose()
