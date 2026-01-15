"""
Dataset Router - Bulk Data Import Endpoint
Handles POST /dataset/import for importing zip files and file pairs.
"""

import io
import logging
import re
import zipfile
from pathlib import Path
from typing import Annotated, List

import aiofiles
from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from ..core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dataset", tags=["Dataset"])


class ImportResult(BaseModel):
    """Response model for dataset import."""
    imported: int
    errors: int
    error_details: List[str] = []


def validate_yolo_format(content: str) -> bool:
    """
    Validate that content follows YOLO format.
    Expected: class_id x_center y_center width height
    All values should be numbers, coordinates between 0 and 1.
    """
    lines = content.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        parts = line.split()
        if len(parts) != 5:
            return False
        
        try:
            class_id = int(parts[0])
            x_center = float(parts[1])
            y_center = float(parts[2])
            width = float(parts[3])
            height = float(parts[4])
            
            # Validate ranges
            if class_id < 0:
                return False
            if not (0 <= x_center <= 1 and 0 <= y_center <= 1):
                return False
            if not (0 <= width <= 1 and 0 <= height <= 1):
                return False
                
        except (ValueError, IndexError):
            return False
    
    return True


async def save_file_pair(
    image_name: str,
    image_data: bytes,
    label_content: str,
    raw_images_path: Path,
    yolo_labels_path: Path
) -> bool:
    """
    Save an image/label pair to the data lake.
    Returns True if successful.
    """
    try:
        # Determine paths
        stem = Path(image_name).stem
        ext = Path(image_name).suffix.lower() or ".jpg"
        
        image_path = raw_images_path / f"{stem}{ext}"
        label_path = yolo_labels_path / f"{stem}.txt"
        
        # Save image
        async with aiofiles.open(image_path, "wb") as f:
            await f.write(image_data)
        
        # Save label
        async with aiofiles.open(label_path, "w", encoding="utf-8") as f:
            await f.write(label_content)
        
        return True
    except Exception as e:
        logger.error(f"Failed to save pair {image_name}: {e}")
        return False


async def process_zip_file(
    zip_data: bytes,
    raw_images_path: Path,
    yolo_labels_path: Path
) -> ImportResult:
    """
    Process a zip file containing image/label pairs.
    """
    imported = 0
    errors = 0
    error_details: List[str] = []
    
    try:
        with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
            # Get all files
            all_files = zf.namelist()
            
            # Find image files
            image_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
            images = {}
            labels = {}
            
            for filename in all_files:
                path = Path(filename)
                # Skip directories and hidden files
                if filename.endswith('/') or path.name.startswith('.'):
                    continue
                
                stem = path.stem
                ext = path.suffix.lower()
                
                if ext in image_extensions:
                    images[stem] = filename
                elif ext == '.txt':
                    labels[stem] = filename
            
            # Match pairs
            for stem, image_file in images.items():
                if stem not in labels:
                    error_details.append(f"No label for: {image_file}")
                    errors += 1
                    continue
                
                label_file = labels[stem]
                
                try:
                    # Read files
                    image_data = zf.read(image_file)
                    label_content = zf.read(label_file).decode('utf-8')
                    
                    # Validate YOLO format
                    if not validate_yolo_format(label_content):
                        error_details.append(f"Invalid YOLO format: {label_file}")
                        errors += 1
                        continue
                    
                    # Save pair
                    success = await save_file_pair(
                        Path(image_file).name,
                        image_data,
                        label_content,
                        raw_images_path,
                        yolo_labels_path
                    )
                    
                    if success:
                        imported += 1
                    else:
                        errors += 1
                        error_details.append(f"Failed to save: {image_file}")
                        
                except Exception as e:
                    errors += 1
                    error_details.append(f"Error processing {stem}: {str(e)}")
            
            # Report orphan labels
            for stem in labels:
                if stem not in images:
                    error_details.append(f"No image for label: {labels[stem]}")
    
    except zipfile.BadZipFile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted ZIP file."
        )
    
    return ImportResult(imported=imported, errors=errors, error_details=error_details[:20])


@router.post(
    "/import",
    response_model=ImportResult,
    summary="Import dataset from files",
    description="""
    Import a dataset of image/label pairs.
    
    Accepts:
    - A single .zip file containing image files and their corresponding .txt label files
    - Multiple individual .jpg/.png and .txt files
    
    Label files must follow YOLO format:
    `class_id x_center y_center width height`
    
    Files are matched by name (e.g., image1.jpg + image1.txt).
    """
)
async def import_dataset(
    files: Annotated[List[UploadFile], File(description="Files to import")]
) -> ImportResult:
    """
    Import dataset files into the data lake.
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files provided."
        )
    
    raw_images_path = settings.raw_images_full_path
    yolo_labels_path = settings.yolo_labels_full_path
    
    # Ensure directories exist
    raw_images_path.mkdir(parents=True, exist_ok=True)
    yolo_labels_path.mkdir(parents=True, exist_ok=True)
    
    imported = 0
    errors = 0
    error_details: List[str] = []
    
    # Check if we have a zip file
    zip_files = [f for f in files if f.filename and f.filename.lower().endswith('.zip')]
    
    if zip_files:
        # Process zip file(s)
        for zip_file in zip_files:
            try:
                zip_data = await zip_file.read()
                result = await process_zip_file(zip_data, raw_images_path, yolo_labels_path)
                imported += result.imported
                errors += result.errors
                error_details.extend(result.error_details)
            except HTTPException:
                raise
            except Exception as e:
                errors += 1
                error_details.append(f"ZIP error: {str(e)}")
    else:
        # Process individual files
        image_files = {}
        label_files = {}
        
        for file in files:
            if not file.filename:
                continue
            
            path = Path(file.filename)
            stem = path.stem
            ext = path.suffix.lower()
            
            if ext in {'.jpg', '.jpeg', '.png', '.webp'}:
                data = await file.read()
                image_files[stem] = (file.filename, data)
            elif ext == '.txt':
                content = (await file.read()).decode('utf-8')
                label_files[stem] = content
        
        # Match and save pairs
        for stem, (filename, image_data) in image_files.items():
            if stem not in label_files:
                errors += 1
                error_details.append(f"No label for: {filename}")
                continue
            
            label_content = label_files[stem]
            
            if not validate_yolo_format(label_content):
                errors += 1
                error_details.append(f"Invalid YOLO format for: {stem}.txt")
                continue
            
            success = await save_file_pair(
                filename,
                image_data,
                label_content,
                raw_images_path,
                yolo_labels_path
            )
            
            if success:
                imported += 1
            else:
                errors += 1
                error_details.append(f"Failed to save: {filename}")
    
    logger.info(f"Import complete: {imported} imported, {errors} errors")
    
    return ImportResult(
        imported=imported,
        errors=errors,
        error_details=error_details[:20]
    )
