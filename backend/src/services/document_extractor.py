"""
Document Text Extractor Service
===============================

Fast multi-format document text extraction service.
Supports: PDF, DOCX, XLSX, Images (with optional OCR)

Uses native text extraction when possible (much faster than OCR).
Falls back to OCR only for scanned images/documents.
"""

import logging
import tempfile
import os
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class DocumentType(str, Enum):
    """Supported document types."""
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    IMAGE = "image"
    UNKNOWN = "unknown"


def detect_document_type(filename: str, content_type: Optional[str] = None) -> DocumentType:
    """Detect document type from filename or content type."""
    ext = Path(filename).suffix.lower() if filename else ""
    
    # Map extensions to types
    ext_map = {
        '.pdf': DocumentType.PDF,
        '.docx': DocumentType.DOCX,
        '.doc': DocumentType.DOCX,
        '.xlsx': DocumentType.XLSX,
        '.xls': DocumentType.XLSX,
        '.jpg': DocumentType.IMAGE,
        '.jpeg': DocumentType.IMAGE,
        '.png': DocumentType.IMAGE,
        '.webp': DocumentType.IMAGE,
        '.bmp': DocumentType.IMAGE,
        '.gif': DocumentType.IMAGE,
    }
    
    if ext in ext_map:
        return ext_map[ext]
    
    # Check content type
    if content_type:
        if 'pdf' in content_type:
            return DocumentType.PDF
        elif 'wordprocessingml' in content_type or 'msword' in content_type:
            return DocumentType.DOCX
        elif 'spreadsheetml' in content_type or 'excel' in content_type:
            return DocumentType.XLSX
        elif content_type.startswith('image/'):
            return DocumentType.IMAGE
    
    return DocumentType.UNKNOWN


def extract_text_from_pdf(file_path: str) -> Tuple[str, Dict[str, Any]]:
    """
    Extract text from PDF using PyMuPDF (fitz) - very fast.
    Falls back to pdfplumber if fitz not available.
    """
    text_content = ""
    metadata = {"pages": 0, "method": "unknown"}
    
    # Try PyMuPDF first (fastest)
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        metadata["pages"] = len(doc)
        metadata["method"] = "pymupdf"
        
        for page in doc:
            text_content += page.get_text() + "\n"
        
        doc.close()
        logger.info(f"PDF extracted with PyMuPDF: {len(text_content)} chars, {metadata['pages']} pages")
        return text_content.strip(), metadata
        
    except ImportError:
        logger.debug("PyMuPDF not available, trying pdfplumber")
    except Exception as e:
        logger.warning(f"PyMuPDF failed: {e}, trying pdfplumber")
    
    # Try pdfplumber
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            metadata["pages"] = len(pdf.pages)
            metadata["method"] = "pdfplumber"
            
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_content += page_text + "\n"
        
        logger.info(f"PDF extracted with pdfplumber: {len(text_content)} chars")
        return text_content.strip(), metadata
        
    except ImportError:
        logger.debug("pdfplumber not available, trying PyPDF2")
    except Exception as e:
        logger.warning(f"pdfplumber failed: {e}")
    
    # Try PyPDF2 as last resort
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(file_path)
        metadata["pages"] = len(reader.pages)
        metadata["method"] = "pypdf2"
        
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_content += page_text + "\n"
        
        logger.info(f"PDF extracted with PyPDF2: {len(text_content)} chars")
        return text_content.strip(), metadata
        
    except ImportError:
        raise RuntimeError("No PDF library available. Install pymupdf, pdfplumber, or pypdf2.")
    except Exception as e:
        raise RuntimeError(f"PDF extraction failed: {e}")


def extract_text_from_docx(file_path: str) -> Tuple[str, Dict[str, Any]]:
    """Extract text from Word document (.docx)."""
    try:
        from docx import Document
        
        doc = Document(file_path)
        paragraphs = []
        
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        
        # Also extract from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    paragraphs.append(" | ".join(row_text))
        
        text_content = "\n".join(paragraphs)
        metadata = {
            "paragraphs": len(doc.paragraphs),
            "tables": len(doc.tables),
            "method": "python-docx"
        }
        
        logger.info(f"DOCX extracted: {len(text_content)} chars, {metadata['paragraphs']} paragraphs")
        return text_content.strip(), metadata
        
    except ImportError:
        raise RuntimeError("python-docx not installed. Run: pip install python-docx")
    except Exception as e:
        raise RuntimeError(f"DOCX extraction failed: {e}")


def extract_text_from_xlsx(file_path: str) -> Tuple[str, Dict[str, Any]]:
    """Extract text from Excel spreadsheet (.xlsx)."""
    try:
        import openpyxl
        
        wb = openpyxl.load_workbook(file_path, data_only=True)
        all_text = []
        total_rows = 0
        
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            all_text.append(f"=== Feuille: {sheet_name} ===")
            
            for row in sheet.iter_rows(values_only=True):
                # Filter out None values and convert to strings
                row_values = [str(cell) for cell in row if cell is not None]
                if row_values:
                    all_text.append(" | ".join(row_values))
                    total_rows += 1
        
        text_content = "\n".join(all_text)
        metadata = {
            "sheets": len(wb.sheetnames),
            "rows": total_rows,
            "method": "openpyxl"
        }
        
        logger.info(f"XLSX extracted: {len(text_content)} chars, {total_rows} rows")
        return text_content.strip(), metadata
        
    except ImportError:
        raise RuntimeError("openpyxl not installed. Run: pip install openpyxl")
    except Exception as e:
        raise RuntimeError(f"XLSX extraction failed: {e}")


def extract_text_from_image_fast(file_path: str) -> Tuple[str, Dict[str, Any]]:
    """
    Fast OCR using Tesseract (pytesseract).
    Much faster than EasyOCR, especially for simple documents.
    """
    try:
        import pytesseract
        from PIL import Image
        
        # Open image
        img = Image.open(file_path)
        
        # Run OCR with French + English
        text_content = pytesseract.image_to_string(img, lang='fra+eng')
        
        # Get confidence data
        data = pytesseract.image_to_data(img, lang='fra+eng', output_type=pytesseract.Output.DICT)
        confidences = [int(c) for c in data['conf'] if c != '-1']
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        metadata = {
            "method": "tesseract",
            "confidence": round(avg_confidence / 100, 2),
            "image_size": f"{img.width}x{img.height}"
        }
        
        logger.info(f"Image OCR (Tesseract): {len(text_content)} chars, conf={avg_confidence:.0f}%")
        return text_content.strip(), metadata
        
    except ImportError:
        logger.warning("pytesseract not available, falling back to EasyOCR")
        return extract_text_from_image_easyocr(file_path)
    except Exception as e:
        logger.warning(f"Tesseract failed: {e}, trying EasyOCR")
        return extract_text_from_image_easyocr(file_path)


def extract_text_from_image_easyocr(file_path: str) -> Tuple[str, Dict[str, Any]]:
    """Fallback to EasyOCR if Tesseract not available."""
    try:
        from .ocr_service import extract_text_from_image
        result = extract_text_from_image(file_path, include_arabic=False)  # Skip Arabic for speed
        return result["text"], {
            "method": "easyocr",
            "confidence": result.get("confidence", 0),
            "languages": result.get("languages", [])
        }
    except Exception as e:
        raise RuntimeError(f"Image OCR failed: {e}")


def extract_text(
    file_bytes: bytes,
    filename: str,
    content_type: Optional[str] = None,
    use_ocr_for_images: bool = True
) -> Dict[str, Any]:
    """
    Main extraction function - detects type and extracts text.
    
    Args:
        file_bytes: Raw file content
        filename: Original filename
        content_type: MIME type (optional)
        use_ocr_for_images: Whether to run OCR on images
        
    Returns:
        Dictionary with:
        - text: Extracted text content
        - document_type: Detected document type
        - metadata: Extraction metadata
        - success: Whether extraction succeeded
    """
    doc_type = detect_document_type(filename, content_type)
    
    if doc_type == DocumentType.UNKNOWN:
        return {
            "text": "",
            "document_type": "unknown",
            "metadata": {},
            "success": False,
            "error": f"Format non supporté: {filename}"
        }
    
    # Write to temp file
    ext = Path(filename).suffix.lower() if filename else '.tmp'
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    
    try:
        if doc_type == DocumentType.PDF:
            text, metadata = extract_text_from_pdf(tmp_path)
        elif doc_type == DocumentType.DOCX:
            text, metadata = extract_text_from_docx(tmp_path)
        elif doc_type == DocumentType.XLSX:
            text, metadata = extract_text_from_xlsx(tmp_path)
        elif doc_type == DocumentType.IMAGE and use_ocr_for_images:
            text, metadata = extract_text_from_image_fast(tmp_path)
        else:
            return {
                "text": "",
                "document_type": doc_type.value,
                "metadata": {},
                "success": False,
                "error": "Type de document non traité"
            }
        
        return {
            "text": text,
            "document_type": doc_type.value,
            "metadata": metadata,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Document extraction failed for {filename}: {e}")
        return {
            "text": "",
            "document_type": doc_type.value,
            "metadata": {},
            "success": False,
            "error": str(e)
        }
    finally:
        # Cleanup
        try:
            os.unlink(tmp_path)
        except:
            pass


# Check available libraries on import
def check_dependencies():
    """Check which extraction libraries are available."""
    available = {
        "pdf": [],
        "docx": False,
        "xlsx": False,
        "ocr": []
    }
    
    try:
        import fitz
        available["pdf"].append("pymupdf")
    except ImportError:
        pass
    
    try:
        import pdfplumber
        available["pdf"].append("pdfplumber")
    except ImportError:
        pass
    
    try:
        from PyPDF2 import PdfReader
        available["pdf"].append("pypdf2")
    except ImportError:
        pass
    
    try:
        from docx import Document
        available["docx"] = True
    except ImportError:
        pass
    
    try:
        import openpyxl
        available["xlsx"] = True
    except ImportError:
        pass
    
    try:
        import pytesseract
        available["ocr"].append("tesseract")
    except ImportError:
        pass
    
    try:
        import easyocr
        available["ocr"].append("easyocr")
    except ImportError:
        pass
    
    logger.info(f"Document extraction dependencies: {available}")
    return available


# Run check on import
_dependencies = check_dependencies()
