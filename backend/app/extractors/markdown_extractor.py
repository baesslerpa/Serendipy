"""Markdown document extractor."""

import logging
import re
from pathlib import Path
from typing import Any

from app.extractors.base import BaseExtractor, ExtractionResult

logger = logging.getLogger(__name__)


class MarkdownExtractor(BaseExtractor):
    """Extract text and structure from Markdown documents."""

    @property
    def supported_extensions(self) -> set[str]:
        return {".md", ".markdown", ".txt"}

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Extract text from Markdown, preserving structure information.

        Parses headers to create section hierarchy for better chunking.
        """
        try:
            text = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            try:
                text = file_path.read_text(encoding="latin-1")
            except Exception as e:
                logger.error(f"Failed to read {file_path}: {e}")
                return self._create_error_result(file_path, f"Failed to read file: {e}")
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return self._create_error_result(file_path, f"Failed to read file: {e}")

        # Parse structure
        sections = self._parse_sections(text)
        headers = self._extract_headers(text)

        metadata = {
            **self._get_file_metadata(file_path),
            "title": self._extract_title(text, file_path.stem),
            "headers": headers,
            "section_count": len(sections),
            "has_code_blocks": "```" in text,
            "has_tables": "|" in text and "---" in text,
            "word_count": len(text.split()),
        }

        # Create page-like structure from sections for consistency
        pages = [
            {
                "page_number": i + 1,
                "text": section["text"],
                "header": section.get("header", ""),
                "level": section.get("level", 0),
                "char_start": section.get("char_start", 0),
            }
            for i, section in enumerate(sections)
        ]

        return ExtractionResult(
            file_path=file_path,
            file_name=file_path.name,
            file_type="md" if file_path.suffix.lower() in {".md", ".markdown"} else "txt",
            text=text,
            metadata=metadata,
            pages=pages if pages else [{"page_number": 1, "text": text, "char_start": 0}],
        )

    def _extract_title(self, text: str, fallback: str) -> str:
        """Extract title from first H1 header or use filename."""
        match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        if match:
            return match.group(1).strip()
        return fallback

    def _extract_headers(self, text: str) -> list[dict[str, Any]]:
        """Extract all headers with their levels and positions."""
        headers = []
        for match in re.finditer(r"^(#{1,6})\s+(.+)$", text, re.MULTILINE):
            headers.append({
                "level": len(match.group(1)),
                "text": match.group(2).strip(),
                "position": match.start(),
            })
        return headers

    def _parse_sections(self, text: str) -> list[dict[str, Any]]:
        """Parse text into sections based on headers."""
        sections = []
        header_pattern = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)

        matches = list(header_pattern.finditer(text))

        if not matches:
            # No headers, return entire text as one section
            return [{"text": text, "header": "", "level": 0, "char_start": 0}]

        # Add content before first header if exists
        if matches[0].start() > 0:
            sections.append({
                "text": text[: matches[0].start()].strip(),
                "header": "",
                "level": 0,
                "char_start": 0,
            })

        # Process each section
        for i, match in enumerate(matches):
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)

            section_text = text[start:end].strip()
            sections.append({
                "text": section_text,
                "header": match.group(2).strip(),
                "level": len(match.group(1)),
                "char_start": start,
            })

        return sections
