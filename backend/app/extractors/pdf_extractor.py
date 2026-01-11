"""PDF document extractor using PyMuPDF."""

import logging
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

from app.extractors.base import BaseExtractor, ExtractionResult

logger = logging.getLogger(__name__)


class PDFExtractor(BaseExtractor):
    """Extract text and metadata from PDF documents using PyMuPDF."""

    @property
    def supported_extensions(self) -> set[str]:
        return {".pdf"}

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Extract text from PDF, preserving page structure.

        Uses PyMuPDF (fitz) for fast and accurate text extraction.
        Falls back to handling encrypted or damaged PDFs gracefully.
        """
        try:
            doc = fitz.open(file_path)
        except Exception as e:
            logger.error(f"Failed to open PDF {file_path}: {e}")
            return self._create_error_result(file_path, f"Failed to open PDF: {e}")

        try:
            pages: list[dict[str, Any]] = []
            all_text_parts: list[str] = []

            for page_num in range(len(doc)):
                page = doc[page_num]

                # Extract text with layout preservation
                text = page.get_text("text")

                # Get page dimensions
                rect = page.rect

                page_data = {
                    "page_number": page_num + 1,
                    "text": text,
                    "char_start": sum(len(p["text"]) for p in pages),
                    "width": rect.width,
                    "height": rect.height,
                }

                pages.append(page_data)
                all_text_parts.append(text)

            full_text = "\n\n".join(all_text_parts)

            # Extract document metadata
            pdf_metadata = doc.metadata or {}
            file_metadata = self._get_file_metadata(file_path)

            metadata = {
                **file_metadata,
                "title": pdf_metadata.get("title", ""),
                "author": pdf_metadata.get("author", ""),
                "subject": pdf_metadata.get("subject", ""),
                "keywords": pdf_metadata.get("keywords", ""),
                "creator": pdf_metadata.get("creator", ""),
                "producer": pdf_metadata.get("producer", ""),
                "page_count": len(doc),
                "is_encrypted": doc.is_encrypted,
            }

            doc.close()

            return ExtractionResult(
                file_path=file_path,
                file_name=file_path.name,
                file_type="pdf",
                text=full_text,
                metadata=metadata,
                pages=pages,
            )

        except Exception as e:
            logger.error(f"Error extracting text from PDF {file_path}: {e}")
            doc.close()
            return self._create_error_result(file_path, f"Extraction error: {e}")

    def extract_with_fallback(self, file_path: Path) -> ExtractionResult:
        """
        Extract text with pdfplumber fallback for complex PDFs.

        Use this method when standard extraction fails or returns poor results.
        """
        result = self.extract(file_path)

        # If extraction failed or returned very little text, try pdfplumber
        if not result.success or len(result.text.strip()) < 100:
            try:
                import pdfplumber

                with pdfplumber.open(file_path) as pdf:
                    pages = []
                    all_text_parts = []

                    for i, page in enumerate(pdf.pages):
                        text = page.extract_text() or ""

                        page_data = {
                            "page_number": i + 1,
                            "text": text,
                            "char_start": sum(len(p["text"]) for p in pages),
                            "width": page.width,
                            "height": page.height,
                        }

                        pages.append(page_data)
                        all_text_parts.append(text)

                    full_text = "\n\n".join(all_text_parts)

                    if len(full_text.strip()) > len(result.text.strip()):
                        result = ExtractionResult(
                            file_path=file_path,
                            file_name=file_path.name,
                            file_type="pdf",
                            text=full_text,
                            metadata={
                                **self._get_file_metadata(file_path),
                                "page_count": len(pdf.pages),
                                "extraction_method": "pdfplumber",
                            },
                            pages=pages,
                        )

            except ImportError:
                logger.warning("pdfplumber not installed, skipping fallback")
            except Exception as e:
                logger.warning(f"pdfplumber fallback failed: {e}")

        return result
