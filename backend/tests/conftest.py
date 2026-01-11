"""Pytest configuration and fixtures."""

import pytest
from pathlib import Path
import tempfile


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_pdf_text():
    """Sample text that might come from a PDF."""
    return """
    Introduction to Machine Learning

    Machine learning is a subset of artificial intelligence that focuses on
    building systems that learn from data. These systems improve their performance
    over time without being explicitly programmed.

    1. Supervised Learning

    In supervised learning, the algorithm learns from labeled training data.
    Common examples include classification and regression tasks.

    2. Unsupervised Learning

    Unsupervised learning works with unlabeled data to discover hidden patterns.
    Clustering and dimensionality reduction are typical applications.
    """


@pytest.fixture
def sample_markdown():
    """Sample markdown content."""
    return """
# Research Notes

## Overview

This document contains notes about semantic search implementation.

## Key Concepts

- Embeddings convert text to vectors
- Cosine similarity measures semantic closeness
- Chunking breaks documents into searchable units

## Implementation Details

The system uses the E5 model for multilingual support.
    """
