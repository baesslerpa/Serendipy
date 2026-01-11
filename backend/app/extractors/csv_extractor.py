"""CSV document extractor using pandas."""

import logging
from pathlib import Path
from typing import Any

from app.extractors.base import BaseExtractor, ExtractionResult

logger = logging.getLogger(__name__)


class CSVExtractor(BaseExtractor):
    """Extract text from CSV files, making rows searchable."""

    @property
    def supported_extensions(self) -> set[str]:
        return {".csv"}

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Extract text from CSV, converting rows to searchable text.

        Each row becomes a searchable unit with column names as context.
        """
        try:
            import pandas as pd
        except ImportError:
            logger.error("pandas not installed")
            return self._create_error_result(file_path, "pandas not installed")

        try:
            # Try to detect encoding
            df = self._read_csv_with_fallback(file_path)
        except Exception as e:
            logger.error(f"Failed to read CSV {file_path}: {e}")
            return self._create_error_result(file_path, f"Failed to read CSV: {e}")

        try:
            # Convert each row to a text representation
            rows: list[dict[str, Any]] = []
            all_text_parts: list[str] = []

            columns = list(df.columns)

            for idx, row in df.iterrows():
                # Create a text representation of the row
                row_parts = []
                for col in columns:
                    value = row[col]
                    if pd.notna(value):
                        row_parts.append(f"{col}: {value}")

                row_text = " | ".join(row_parts)

                row_data = {
                    "page_number": idx + 1,  # 1-indexed
                    "text": row_text,
                    "row_index": idx,
                    "char_start": sum(len(r["text"]) for r in rows),
                }

                rows.append(row_data)
                all_text_parts.append(row_text)

            # Also create a header + full text representation
            header_text = "Columns: " + ", ".join(columns)
            full_text = header_text + "\n\n" + "\n".join(all_text_parts)

            metadata = {
                **self._get_file_metadata(file_path),
                "columns": columns,
                "row_count": len(df),
                "column_count": len(columns),
            }

            return ExtractionResult(
                file_path=file_path,
                file_name=file_path.name,
                file_type="csv",
                text=full_text,
                metadata=metadata,
                pages=rows,
            )

        except Exception as e:
            logger.error(f"Error extracting text from CSV {file_path}: {e}")
            return self._create_error_result(file_path, f"Extraction error: {e}")

    def _read_csv_with_fallback(self, file_path: Path):
        """Try different encodings to read CSV."""
        import pandas as pd

        encodings = ["utf-8", "latin-1", "cp1252", "iso-8859-1"]

        for encoding in encodings:
            try:
                return pd.read_csv(file_path, encoding=encoding)
            except UnicodeDecodeError:
                continue
            except Exception as e:
                # For non-encoding errors, raise immediately
                if "codec" not in str(e).lower():
                    raise

        # Last resort: read with errors='replace'
        return pd.read_csv(file_path, encoding="utf-8", encoding_errors="replace")
