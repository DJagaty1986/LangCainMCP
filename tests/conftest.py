"""
Pytest configuration and fixtures.
"""
import pytest
import os
import sys
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / 'backend'))

# Set environment for testing
os.environ.setdefault("LOG_LEVEL", "WARNING")
os.environ.setdefault("DEBUG", "false")


@pytest.fixture(scope="session")
def project_root():
    """Return project root path."""
    return Path(__file__).parent.parent


@pytest.fixture(scope="session")
def sample_data_dir(project_root):
    """Return sample data directory."""
    return project_root / "data" / "synthetic"


@pytest.fixture(scope="session")
def sample_pdfs_dir(project_root):
    """Return sample PDFs directory."""
    return project_root / "data" / "pdfs"


@pytest.fixture
def sample_query_request():
    """Create a sample query request."""
    return {
        "query": "What was the total revenue for Q3 2024?",
        "session_id": "test_session",
        "context": {}
    }


@pytest.fixture
def sample_sql_result():
    """Create a sample SQL result."""
    return {
        "query": "SELECT SUM(revenue) FROM REVENUE WHERE quarter = 'Q3'",
        "columns": ["total_revenue"],
        "data": [[15200000]],
        "row_count": 1,
        "execution_time_ms": 45.5
    }


@pytest.fixture
def sample_document_result():
    """Create a sample document result."""
    return {
        "document_name": "Cloud_Migration_Service.pdf",
        "document_type": "Service Offering",
        "content": "Our cloud migration services provide...",
        "relevance_score": 0.92,
        "page_number": 1,
        "metadata": {"chunk_index": 0}
    }
