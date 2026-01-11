"""Application configuration using Pydantic Settings."""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="SERENDIPY_",
        case_sensitive=False,
    )

    # Application
    app_name: str = "Serendipy"
    debug: bool = False
    log_level: str = "INFO"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Paths
    data_dir: Path = Field(default=Path("./data"))
    chroma_dir: Path = Field(default=Path("./data/chroma"))
    bm25_index_path: Path = Field(default=Path("./data/bm25_index.pkl"))
    sqlite_path: Path = Field(default=Path("./data/serendipy.db"))

    # Watch paths (comma-separated)
    watch_paths: str = ""

    # Embedding
    embedding_model: str = "intfloat/multilingual-e5-base"
    embedding_batch_size: int = 32
    embedding_device: Literal["auto", "mps", "cuda", "cpu"] = "auto"

    # Chunking
    chunk_size: int = 512  # tokens
    chunk_overlap: int = 128  # tokens
    min_chunk_size: int = 100  # tokens

    # Search
    search_top_k: int = 10
    retrieval_top_k: int = 50  # candidates before reranking
    use_hybrid_search: bool = True
    use_reranking: bool = True
    rerank_model: str = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
    rrf_k: int = 60  # Reciprocal Rank Fusion constant

    # File watching
    watch_debounce_seconds: float = 2.0
    auto_index: bool = True

    # Supported file types
    supported_extensions: str = ".pdf,.md,.markdown,.epub,.csv,.txt"

    @property
    def watch_paths_list(self) -> list[Path]:
        """Parse watch paths from comma-separated string."""
        if not self.watch_paths:
            return []
        return [Path(p.strip()) for p in self.watch_paths.split(",") if p.strip()]

    @property
    def supported_extensions_set(self) -> set[str]:
        """Parse supported extensions from comma-separated string."""
        return {ext.strip().lower() for ext in self.supported_extensions.split(",")}

    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()
