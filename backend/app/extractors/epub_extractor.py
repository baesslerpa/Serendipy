"""EPUB document extractor using ebooklib."""

import logging
import re
from html.parser import HTMLParser
from io import StringIO
from pathlib import Path
from typing import Any

from app.extractors.base import BaseExtractor, ExtractionResult

logger = logging.getLogger(__name__)


class HTMLTextExtractor(HTMLParser):
    """Simple HTML to text converter."""

    def __init__(self):
        super().__init__()
        self.result = StringIO()
        self.skip_tags = {"script", "style", "head", "meta", "link"}
        self.current_skip = False

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.skip_tags:
            self.current_skip = True
        elif tag.lower() in {"p", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6", "li"}:
            self.result.write("\n")

    def handle_endtag(self, tag):
        if tag.lower() in self.skip_tags:
            self.current_skip = False
        elif tag.lower() in {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self.result.write("\n")

    def handle_data(self, data):
        if not self.current_skip:
            self.result.write(data)

    def get_text(self) -> str:
        return self.result.getvalue()


def html_to_text(html: str) -> str:
    """Convert HTML to plain text."""
    parser = HTMLTextExtractor()
    parser.feed(html)
    text = parser.get_text()
    # Clean up multiple newlines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


class EPUBExtractor(BaseExtractor):
    """Extract text and metadata from EPUB documents."""

    @property
    def supported_extensions(self) -> set[str]:
        return {".epub"}

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Extract text from EPUB, preserving chapter structure.

        Uses ebooklib for robust EPUB parsing.
        """
        try:
            import ebooklib
            from ebooklib import epub
        except ImportError:
            logger.error("ebooklib not installed")
            return self._create_error_result(file_path, "ebooklib not installed")

        try:
            book = epub.read_epub(str(file_path), options={"ignore_ncx": True})
        except Exception as e:
            logger.error(f"Failed to open EPUB {file_path}: {e}")
            return self._create_error_result(file_path, f"Failed to open EPUB: {e}")

        try:
            chapters: list[dict[str, Any]] = []
            all_text_parts: list[str] = []

            # Get all document items (chapters)
            for item in book.get_items():
                if item.get_type() == ebooklib.ITEM_DOCUMENT:
                    content = item.get_content().decode("utf-8", errors="ignore")
                    text = html_to_text(content)

                    if text.strip():
                        # Try to extract chapter title from HTML
                        title_match = re.search(
                            r"<h[1-3][^>]*>([^<]+)</h[1-3]>", content, re.IGNORECASE
                        )
                        title = title_match.group(1).strip() if title_match else item.get_name()

                        chapter_data = {
                            "page_number": len(chapters) + 1,
                            "text": text,
                            "title": title,
                            "item_name": item.get_name(),
                            "char_start": sum(len(c["text"]) for c in chapters),
                        }

                        chapters.append(chapter_data)
                        all_text_parts.append(text)

            full_text = "\n\n".join(all_text_parts)

            # Extract book metadata
            epub_metadata = self._extract_epub_metadata(book)
            file_metadata = self._get_file_metadata(file_path)

            metadata = {
                **file_metadata,
                **epub_metadata,
                "chapter_count": len(chapters),
            }

            return ExtractionResult(
                file_path=file_path,
                file_name=file_path.name,
                file_type="epub",
                text=full_text,
                metadata=metadata,
                pages=chapters,
            )

        except Exception as e:
            logger.error(f"Error extracting text from EPUB {file_path}: {e}")
            return self._create_error_result(file_path, f"Extraction error: {e}")

    def _extract_epub_metadata(self, book) -> dict[str, Any]:
        """Extract metadata from EPUB book object."""
        metadata = {}

        try:
            # Title
            title = book.get_metadata("DC", "title")
            if title:
                metadata["title"] = title[0][0] if title else ""

            # Author
            creator = book.get_metadata("DC", "creator")
            if creator:
                metadata["author"] = creator[0][0] if creator else ""

            # Language
            language = book.get_metadata("DC", "language")
            if language:
                metadata["language"] = language[0][0] if language else ""

            # Publisher
            publisher = book.get_metadata("DC", "publisher")
            if publisher:
                metadata["publisher"] = publisher[0][0] if publisher else ""

            # Description
            description = book.get_metadata("DC", "description")
            if description:
                metadata["description"] = description[0][0] if description else ""

            # Subject/Keywords
            subjects = book.get_metadata("DC", "subject")
            if subjects:
                metadata["subjects"] = [s[0] for s in subjects]

        except Exception as e:
            logger.warning(f"Error extracting EPUB metadata: {e}")

        return metadata
