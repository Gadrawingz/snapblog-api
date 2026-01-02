"""
Storage Utility - Handle file uploads

THEORY:
- Validates file type and size
- Generates unique filename
- Saves file to disk
- Returns file URL
"""

import os
import uuid
from pathlib import Path
from typing import Optional
from fastapi import UploadFile, HTTPException, status
from PIL import Image
import io

from app.config import settings


class FileStorage:
    """
    Handle file uploads and storage
    
    THEORY:
    - Validates files before saving
    - Generates unique filenames (prevents overwriting)
    - Creates directories if they don't exist
    - Compresses images to save space
    """
    
    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.max_size = settings.MAX_FILE_SIZE
        self.allowed_types = settings.ALLOWED_IMAGE_TYPES.split(",")
    
    def _generate_filename(self, original_filename: str) -> str:
        """
        Generate unique filename
        
        THEORY:
        - Original: "profile.jpg"
        - Generated: "abc123-def456-ghi789.jpg"
        - Prevents: Two users uploading "profile.jpg" overwriting each other
        
        Example:
            filename = _generate_filename("photo.jpg")
            # Result: "3f5b8a9c-1d2e-4f7g-8h9i-0j1k2l3m4n5o.jpg"
        """
        # Get file extension
        ext = Path(original_filename).suffix.lower()
        
        # Generate unique name with UUID
        unique_name = f"{uuid.uuid4()}{ext}"
        
        return unique_name
    
    def _validate_file(self, file: UploadFile) -> None:
        """
        Validate file type and size
        
        THEORY:
        - Check file type (only allow images)
        - Check file size (prevent huge uploads)
        - Raise error if invalid
        
        Raises:
            HTTPException: If file is invalid
        """
        # Check file type
        if file.content_type not in self.allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file type. Allowed: {', '.join(self.allowed_types)}"
            )
        
        # Check file size (read first to get size)
        file.file.seek(0, 2)  # Move to end of file
        file_size = file.file.tell()  # Get position (file size)
        file.file.seek(0)  # Reset to beginning
        
        if file_size > self.max_size:
            max_size_mb = self.max_size / (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File too large. Max size: {max_size_mb}MB"
            )
    
    async def save_avatar(self, file: UploadFile) -> str:
        """
        Save user avatar (profile picture)
        
        THEORY:
        - Validates file
        - Compresses image (save space)
        - Saves to uploads/avatars/
        - Returns file path
        
        Example:
            avatar_url = await save_avatar(file)
            # Returns: "/uploads/avatars/abc123.jpg"
        """
        # Validate file
        self._validate_file(file)
        
        # Create avatars directory if doesn't exist
        avatars_dir = self.upload_dir / "avatars"
        avatars_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate unique filename
        filename = self._generate_filename(file.filename)
        file_path = avatars_dir / filename
        
        # Read file content
        content = await file.read()
        
        # Compress image
        # THEORY: Reduce file size without losing much quality
        try:
            image = Image.open(io.BytesIO(content))
            
            # Convert RGBA to RGB (for JPEG compatibility)
            if image.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[-1] if image.mode == "RGBA" else None)
                image = background
            
            # Resize if too large (max 800x800)
            if image.width > 800 or image.height > 800:
                image.thumbnail((800, 800), Image.Resampling.LANCZOS)
            
            # Save compressed
            image.save(file_path, "JPEG", quality=85, optimize=True)
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid image file: {str(e)}"
            )
        
        # Return URL path (not filesystem path)
        return f"/uploads/avatars/{filename}"
    
    async def save_cover(self, file: UploadFile) -> str:
        """
        Save post cover image
        
        Similar to save_avatar but for post covers
        Different directory and larger size allowed
        """
        self._validate_file(file)
        
        # Create covers directory
        covers_dir = self.upload_dir / "covers"
        covers_dir.mkdir(parents=True, exist_ok=True)
        
        filename = self._generate_filename(file.filename)
        file_path = covers_dir / filename
        
        content = await file.read()
        
        try:
            image = Image.open(io.BytesIO(content))
            
            if image.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[-1] if image.mode == "RGBA" else None)
                image = background
            
            # Cover images can be larger (max 1200 width)
            if image.width > 1200:
                ratio = 1200 / image.width
                new_height = int(image.height * ratio)
                image = image.resize((1200, new_height), Image.Resampling.LANCZOS)
            
            image.save(file_path, "JPEG", quality=85, optimize=True)
            
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid image file: {str(e)}"
            )
        
        return f"/uploads/covers/{filename}"
    
    def delete_file(self, file_url: str) -> bool:
        """
        Delete file from disk
        
        THEORY:
        - When user changes avatar, delete old one
        - Saves disk space
        
        Example:
            delete_file("/uploads/avatars/old.jpg")
        """
        try:
            # Convert URL to filesystem path
            # "/uploads/avatars/abc.jpg" → "uploads/avatars/abc.jpg"
            file_path = Path(file_url.lstrip("/"))
            
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception:
            return False


# Create global instance
storage = FileStorage()