"""Base extractor interface and common data structures."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class ExtractionResult:
    """Result of document extraction."""

    file_path: Path
    file_name: str
    file_type: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
    pages: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None

    @property
    def success(self) -> bool:
        """Check if extraction was successful."""
        return self.error is None and bool(self.text.strip())

    @property
    def page_count(self) -> int:
        """Get number of pages (if applicable)."""
        return len(self.pages) if self.pages else 1

    @property
    def char_count(self) -> int:
        """Get total character count."""
        return len(self.text)


class BaseExtractor(ABC):
    """Abstract base class for document extractors."""

    @property
    @abstractmethod
    def supported_extensions(self) -> set[str]:
        """Return set of supported file extensions (e.g., {'.pdf', '.PDF'})."""
        pass

    def can_extract(self, file_path: Path) -> bool:
        """Check if this extractor can handle the given file."""
        return file_path.suffix.lower() in {ext.lower() for ext in self.supported_extensions}

    @abstractmethod
    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Extract text and metadata from a document.

        Args:
            file_path: Path to the document file

        Returns:
            ExtractionResult with extracted text, metadata, and any errors
        """
        pass

    def _get_file_metadata(self, file_path: Path) -> dict[str, Any]:
        """Get basic file metadata."""
        stat = file_path.stat()
        return {
            "file_size": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        }

    def _create_error_result(self, file_path: Path, error: str) -> ExtractionResult:
        """Create an error result."""
        return ExtractionResult(
            file_path=file_path,
            file_name=file_path.name,
            file_type=file_path.suffix.lower().lstrip("."),
            text="",
            error=error,
        )
