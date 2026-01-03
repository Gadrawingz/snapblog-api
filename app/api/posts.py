"""
Post Endpoints - CRUD operations for blog posts

THEORY:
- Create post (with optional cover image)
- Read posts (list and detail)
- Update post
- Delete post
- Filter posts (published, by author, search)
"""

from sqlalchemy.orm import selectinload
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Form,
    Query
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from typing import Optional, List
import uuid
from datetime import datetime

from app.database import get_db
from app.models.user import User
from app.models.post import Post
from app.schemas.post import PostCreate, PostUpdate, PostRead, PostPreview
from app.core.dependencies import get_current_user
from app.core.storage import storage
from app.utils.slug import generate_slug, ensure_unique_slug, generate_excerpt


router = APIRouter(prefix="/posts", tags=["Posts"])


@router.post("", response_model=PostRead, status_code=status.HTTP_201_CREATED)
async def create_post(
    title: str = Form(..., description="Post title"),
    content: str = Form(..., description="Post content (markdown)"),
    excerpt: Optional[str] = Form(None, description="Short preview"),
    is_published: bool = Form(False, description="Publish immediately"),
    cover_image: Optional[UploadFile] = File(None, description="Cover image"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create new blog post

    THEORY - Why Form() instead of Body()?
    - Need to accept file (cover_image)
    - File upload requires multipart/form-data
    - Can't mix JSON with multipart
    - Solution: Use Form() for all fields

    Request:
    POST /api/posts
    Headers:
        Authorization: Bearer <token>
        Content-Type: multipart/form-data
    Body:
        title: "My First Post"
        content: "# Hello World..."
        excerpt: "Short preview"  (optional)
        is_published: false
        cover_image: <file>  (optional)

    Process:
    1. Validate data
    2. Generate slug from title
    3. Ensure slug is unique
    4. Upload cover image if provided
    5. Generate excerpt if not provided
    6. Create post in database
    7. Set published_at if publishing
    8. Return created post
    """

    # Generate slug from title
    base_slug = generate_slug(title)

    # Check if slug exists, make unique if needed
    result = await db.execute(
        select(Post.slug).where(Post.slug.like(f"{base_slug}%"))
    )
    existing_slugs = [row[0] for row in result.fetchall()]
    unique_slug = ensure_unique_slug(base_slug, existing_slugs)

    # Upload cover image if provided
    cover_url = None
    if cover_image:
        cover_url = await storage.save_cover(cover_image)

    # Generate excerpt if not provided
    if not excerpt:
        excerpt = generate_excerpt(content)

    # Create post
    new_post = Post(
        id=str(uuid.uuid4()),
        title=title,
        slug=unique_slug,
        content=content,
        excerpt=excerpt,
        cover_image=cover_url,
        is_published=is_published,
        published_at=datetime.utcnow() if is_published else None,
        author_id=current_user.id
    )

    db.add(new_post)
    await db.commit()
    await db.refresh(new_post, ["author"])

    return new_post


@router.get("", response_model=List[PostPreview])
async def list_posts(
    skip: int = Query(0, ge=0, description="Number of posts to skip"),
    limit: int = Query(
        20, ge=1, le=100, description="Number of posts to return"),
    published_only: bool = Query(
        True, description="Show only published posts"),
    author: Optional[str] = Query(
        None, description="Filter by author username"),
    search: Optional[str] = Query(
        None, description="Search in title and content"),
    db: AsyncSession = Depends(get_db)
):
    """
    List blog posts with filtering

    THEORY - Query Parameters:
    - skip: Pagination offset (page 1 = skip 0, page 2 = skip 20)
    - limit: Number of results per page
    - published_only: Hide drafts (unless viewing own posts)
    - author: Filter by username
    - search: Search in title/content

    Examples:
    GET /api/posts                          # First 20 published posts
    GET /api/posts?skip=20&limit=10         # Next 10 posts (page 2)
    GET /api/posts?author=johndoe           # Posts by johndoe
    GET /api/posts?search=fastapi           # Posts containing "fastapi"
    GET /api/posts?published_only=false     # Include drafts (own posts only)

    Response:
    [
        {
            "id": "xyz",
            "title": "Post 1",
            "slug": "post-1",
            "excerpt": "Preview...",
            "author": {"username": "johndoe", ...},
            ...
        },
        ...
    ]
    """

    # Build query
    query = select(Post)

    # Filter published
    if published_only:
        query = query.where(Post.is_published == True)

    # Filter by author
    if author:
        result = await db.execute(
            select(User).where(User.username == author)
        )
        user = result.scalar_one_or_none()
        if user:
            query = query.where(Post.author_id == user.id)
        else:
            return []

    # Search
    if search:
        search_pattern = f"%{search}%"
        query = query.where(
            or_(
                Post.title.ilike(search_pattern),
                Post.content.ilike(search_pattern)
            )
        )

    # Order by published date
    query = query.order_by(Post.published_at.desc().nullsfirst())

    # Pagination
    query = query.offset(skip).limit(limit)

    # CRITICAL: Load author relationship eagerly
    query = query.options(selectinload(Post.author))

    # Execute
    result = await db.execute(query)
    posts = result.scalars().all()

    return posts


@router.get("/{slug}", response_model=PostRead)
async def get_post(
    slug: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get post by slug (URL-friendly ID)

    Request:
    GET /api/posts/my-first-post

    Response:
    {
        "id": "xyz",
        "title": "My First Post",
        "slug": "my-first-post",
        "content": "# Full markdown content...",
        "cover_image": "/uploads/covers/abc.jpg",
        "author": {...},
        ...
    }

    Errors:
    - 404: Post not found
    - 403: Draft post (not your own)
    """

    result = await db.execute(
        select(Post).where(Post.slug == slug).options(
            selectinload(Post.author))
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # If post is draft, only author can view
    # TODO: I gotta check if current_user is author

    return post


@router.put("/{slug}", response_model=PostRead)
async def update_post(
    slug: str,
    title: Optional[str] = Form(None),
    content: Optional[str] = Form(None),
    excerpt: Optional[str] = Form(None),
    is_published: Optional[bool] = Form(None),
    cover_image: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update existing post

    THEORY:
    - Only author can update their post
    - Can change title (slug auto-updates)
    - Can upload new cover (old one deleted)
    - Can publish draft

    Request:
    PUT /api/posts/my-first-post
    Headers:
        Authorization: Bearer <token>
        Content-Type: multipart/form-data
    Body:
        title: "Updated Title"  (optional)
        content: "New content"  (optional)
        is_published: true      (optional)
        cover_image: <file>     (optional)
    """

    # Find post
    result = await db.execute(
        select(Post).where(Post.slug == slug)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Check ownership
    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own posts"
        )

    # Update title and regenerate slug
    if title:
        base_slug = generate_slug(title)

        # Get existing slugs (exclude current post)
        result = await db.execute(
            select(Post.slug).where(
                Post.slug.like(f"{base_slug}%"),
                Post.id != post.id
            )
        )
        existing_slugs = [row[0] for row in result.fetchall()]
        unique_slug = ensure_unique_slug(base_slug, existing_slugs)

        post.title = title
        post.slug = unique_slug

    # Update content
    if content:
        post.content = content

        # Regenerate excerpt if not provided
        if not excerpt:
            post.excerpt = generate_excerpt(content)

    # Update excerpt
    if excerpt:
        post.excerpt = excerpt

    # Update cover image
    if cover_image:
        # Delete old cover
        if post.cover_image:
            storage.delete_file(post.cover_image)

        # Upload new cover
        post.cover_image = await storage.save_cover(cover_image)

    # Update published status
    if is_published is not None:
        post.is_published = is_published

        # Set published_at when publishing for first time
        if is_published and not post.published_at:
            post.published_at = datetime.utcnow()

    # Save changes
    await db.commit()
    await db.refresh(post)

    return post


@router.delete("/{slug}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete post

    THEORY:
    - Only author can delete their post
    - Deletes cover image from disk
    - Returns 204 No Content (no response body)

    Request:
    DELETE /api/posts/my-first-post
    Headers:
        Authorization: Bearer <token>

    Response:
    (empty - status 204)
    """

    # Find post
    result = await db.execute(
        select(Post).where(Post.slug == slug)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    # Check ownership
    if post.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own posts"
        )

    # Delete cover image
    if post.cover_image:
        storage.delete_file(post.cover_image)

    # Delete post
    await db.delete(post)
    await db.commit()

    return None
