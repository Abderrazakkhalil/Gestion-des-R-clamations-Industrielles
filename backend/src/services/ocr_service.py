"""
OCR Service Wrapper
===================

Wrapper service to integrate the OCR module for document text extraction.
Uses EasyOCR for multi-language text extraction (French, Arabic, English).
"""

import logging
import tempfile
import os
from pathlib import Path
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


# Lazy load OCR readers to save memory
_ocr_reader_fr_en = None
_ocr_reader_ar_en = None
_ocr_available = None


def _check_ocr_available() -> bool:
    """Check if EasyOCR is available."""
    global _ocr_available
    if _ocr_available is None:
        try:
            import easyocr
            _ocr_available = True
            logger.info("EasyOCR is available")
        except ImportError:
            _ocr_available = False
            logger.warning("EasyOCR not installed. OCR features will be disabled.")
    return _ocr_available


def _get_reader_fr_en():
    """Lazy initialization of French/English OCR reader."""
    global _ocr_reader_fr_en
    if _ocr_reader_fr_en is None:
        import easyocr
        logger.info("Initializing EasyOCR reader for FR/EN...")
        _ocr_reader_fr_en = easyocr.Reader(['fr', 'en'], gpu=False, verbose=False)
        logger.info("FR/EN OCR reader initialized")
    return _ocr_reader_fr_en


def _get_reader_ar_en():
    """Lazy initialization of Arabic/English OCR reader."""
    global _ocr_reader_ar_en
    if _ocr_reader_ar_en is None:
        import easyocr
        logger.info("Initializing EasyOCR reader for AR/EN...")
        _ocr_reader_ar_en = easyocr.Reader(['ar', 'en'], gpu=False, verbose=False)
        logger.info("AR/EN OCR reader initialized")
    return _ocr_reader_ar_en


def _group_by_lines(results: list, line_threshold: int = 15) -> list:
    """
    Group OCR results by lines based on Y position.
    
    Args:
        results: List of (bbox, text, confidence) tuples
        line_threshold: Pixel tolerance for same-line detection
        
    Returns:
        List of lines, each containing sorted text segments
    """
    if not results:
        return []
    
    # Extract Y coordinates and sort
    results_with_y = []
    for bbox, text, conf in results:
        y_coords = [point[1] for point in bbox]
        y_center = sum(y_coords) / len(y_coords)
        x_left = min(point[0] for point in bbox)
        results_with_y.append((y_center, x_left, bbox, text, conf))
    
    results_with_y.sort(key=lambda x: x[0])
    
    # Group into lines
    lines = []
    current_line = [results_with_y[0]]
    
    for i in range(1, len(results_with_y)):
        if abs(results_with_y[i][0] - results_with_y[i-1][0]) <= line_threshold:
            current_line.append(results_with_y[i])
        else:
            lines.append(current_line)
            current_line = [results_with_y[i]]
    
    if current_line:
        lines.append(current_line)
    
    # Sort each line by X position
    for line in lines:
        line.sort(key=lambda x: x[1])
    
    return lines


def extract_text_from_image(image_path: str, include_arabic: bool = True) -> Dict[str, Any]:
    """
    Extract text from an image using OCR.
    
    Args:
        image_path: Path to the image file
        include_arabic: Whether to also run Arabic OCR
        
    Returns:
        Dictionary containing:
        - text: Full extracted text
        - lines: List of text lines
        - confidence: Average confidence score
        - languages: Detected languages
    """
    if not _check_ocr_available():
        raise RuntimeError("OCR service not available. Please install easyocr.")
    
    try:
        # Get FR/EN reader and run OCR
        reader_fr_en = _get_reader_fr_en()
        logger.info(f"Running FR/EN OCR on: {image_path}")
        results_fr_en = reader_fr_en.readtext(image_path)
        
        all_results = list(results_fr_en)
        
        # Optionally run Arabic OCR
        if include_arabic:
            reader_ar_en = _get_reader_ar_en()
            logger.info(f"Running AR/EN OCR on: {image_path}")
            results_ar_en = reader_ar_en.readtext(image_path)
            
            # Merge results, avoiding duplicates based on position
            seen_positions = set()
            for bbox, text, conf in results_fr_en:
                pos_key = (int(bbox[0][0]) // 10, int(bbox[0][1]) // 10)
                seen_positions.add(pos_key)
            
            for bbox, text, conf in results_ar_en:
                pos_key = (int(bbox[0][0]) // 10, int(bbox[0][1]) // 10)
                if pos_key not in seen_positions:
                    all_results.append((bbox, text, conf))
        
        if not all_results:
            return {
                "text": "",
                "lines": [],
                "confidence": 0.0,
                "languages": []
            }
        
        # Group by lines
        lines = _group_by_lines(all_results)
        
        # Build text output
        text_lines = []
        all_confidences = []
        detected_langs = set()
        
        import re
        arabic_pattern = re.compile(r'[\u0600-\u06FF]')
        french_pattern = re.compile(r'[àâäéèêëïîôùûüÿçÀÂÄÉÈÊËÏÎÔÙÛÜŸÇ]')
        
        for line in lines:
            line_texts = [item[3] for item in line]
            line_confs = [item[4] for item in line]
            
            # Detect RTL for Arabic
            combined = " ".join(line_texts)
            arabic_chars = len(arabic_pattern.findall(combined))
            if arabic_chars > len(combined.replace(" ", "")) * 0.3:
                line_texts = line_texts[::-1]  # Reverse for RTL
                detected_langs.add("ar")
            elif french_pattern.search(combined):
                detected_langs.add("fr")
            else:
                detected_langs.add("en")
            
            text_lines.append(" ".join(line_texts))
            all_confidences.extend(line_confs)
        
        full_text = "\n".join(text_lines)
        avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.0
        
        logger.info(f"OCR completed: {len(text_lines)} lines, {len(full_text)} chars, conf={avg_confidence:.2f}")
        
        return {
            "text": full_text,
            "lines": text_lines,
            "confidence": round(avg_confidence, 2),
            "languages": list(detected_langs)
        }
        
    except Exception as e:
        logger.error(f"OCR extraction failed: {e}")
        raise


async def extract_text_from_bytes(
    image_bytes: bytes, 
    filename: str = "document.jpg",
    include_arabic: bool = True
) -> Dict[str, Any]:
    """
    Extract text from image bytes.
    
    Args:
        image_bytes: Raw image bytes
        filename: Original filename (used to determine extension)
        include_arabic: Whether to include Arabic language detection
        
    Returns:
        OCR result dictionary
    """
    # Determine file extension
    ext = Path(filename).suffix.lower() if filename else '.jpg'
    if ext not in ['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif']:
        ext = '.jpg'
    
    # Write to temporary file
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp_file:
        tmp_file.write(image_bytes)
        tmp_path = tmp_file.name
    
    try:
        result = extract_text_from_image(tmp_path, include_arabic=include_arabic)
        return result
    finally:
        # Clean up temp file
        try:
            os.unlink(tmp_path)
        except:
            pass


def is_ocr_available() -> bool:
    """Check if OCR service is available."""
    return _check_ocr_available()


# Preload check on module import
_check_ocr_available()
