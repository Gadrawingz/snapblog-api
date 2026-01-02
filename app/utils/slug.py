"""
Slug Generator - Convert titles to URL-friendly slugs

THEORY:
- Slug = URL-safe version of title
- Removes special characters
- Replaces spaces with hyphens
- Converts to lowercase

Examples:
- "Hello World!" → "hello-world"
- "FastAPI is AWESOME!!!" → "fastapi-is-awesome"
- "Getting Started with Python 🐍" → "getting-started-with-python"
"""

import re
from typing import Optional


def generate_slug(title: str, max_length: int = 100) -> str:
    """
    Generate URL-friendly slug from title

    Process:
    1. Convert to lowercase
    2. Remove special characters
    3. Replace spaces with hyphens
    4. Remove multiple consecutive hyphens
    5. Trim to max length

    Examples:
        >>> generate_slug("Hello World!")
        "hello-world"

        >>> generate_slug("Getting Started with FastAPI")
        "getting-started-with-fastapi"

        >>> generate_slug("C++ Programming Tutorial")
        "c-programming-tutorial"
    """
    # Convert to lowercase
    slug = title.lower()

    # Remove HTML tags (if any)
    slug = re.sub(r'<[^>]+>', '', slug)

    # Replace special characters with space
    # Keep: letters, numbers, spaces, hyphens
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)

    # Replace multiple spaces/hyphens with single hyphen
    slug = re.sub(r'[\s-]+', '-', slug)

    # Remove leading/trailing hyphens
    slug = slug.strip('-')

    # Trim to max length
    if len(slug) > max_length:
        slug = slug[:max_length].rsplit('-', 1)[0]  # Cut at last hyphen

    return slug


def ensure_unique_slug(base_slug: str, existing_slugs: list[str]) -> str:
    """
    Make slug unique by adding number suffix

    THEORY:
    - Two posts with same title → same slug → collision!
    - Solution: Add number suffix

    Examples:
        existing = ["my-post"]
        ensure_unique_slug("my-post", existing)
        # Returns: "my-post-2"

        existing = ["my-post", "my-post-2", "my-post-3"]
        ensure_unique_slug("my-post", existing)
        # Returns: "my-post-4"

    Args:
        base_slug: Original slug
        existing_slugs: List of slugs already in database

    Returns:
        Unique slug (original or with number suffix)
    """
    if base_slug not in existing_slugs:
        return base_slug

    # Find highest number suffix
    counter = 2
    while f"{base_slug}-{counter}" in existing_slugs:
        counter += 1

    return f"{base_slug}-{counter}"


def generate_excerpt(content: str, max_length: int = 200) -> str:
    """
    Generate excerpt from content

    THEORY:
    - Excerpt = Short preview of post
    - Strip markdown syntax
    - Take first N characters
    - Add "..." if truncated

    Examples:
        >>> content = "# Hello\\n\\nThis is **bold** text."
        >>> generate_excerpt(content)
        "Hello This is bold text."

        >>> long_content = "Lorem ipsum..." * 100
        >>> generate_excerpt(long_content, max_length=50)
        "Lorem ipsum... (truncated)..."
    """
    # Remove markdown syntax
    # Remove headers (# ## ###)
    text = re.sub(r'#{1,6}\s+', '', content)

    # Remove bold/italic (**text** or *text*)
    text = re.sub(r'\*\*?([^*]+)\*\*?', r'\1', text)

    # Remove links [text](url)
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)

    # Remove code blocks ```code```
    text = re.sub(r'```[^`]+```', '', text)

    # Remove inline code `code`
    text = re.sub(r'`([^`]+)`', r'\1', text)

    # Remove multiple spaces/newlines
    text = re.sub(r'\s+', ' ', text)

    # Trim and add ellipsis
    text = text.strip()
    if len(text) > max_length:
        text = text[:max_length].rsplit(' ', 1)[0] + '...'

    return text
s