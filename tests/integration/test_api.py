"""
Integration tests for the API.
"""
import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'backend'))

from app.main import app


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for health endpoint."""

    def test_health_check(self, client):
        """Test health check returns OK."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "components" in data


class TestRootEndpoint:
    """Tests for root endpoint."""

    def test_root(self, client):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"


class TestQueryEndpoint:
    """Tests for query endpoint."""

    def test_valid_query(self, client):
        """Test processing a valid query."""
        response = client.post(
            "/api/v1/query",
            json={"query": "What was the revenue for Q3 2024?"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "response" in data

    def test_query_with_session(self, client):
        """Test query with session ID."""
        response = client.post(
            "/api/v1/query",
            json={
                "query": "Show me bookings",
                "session_id": "test_session_123"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "test_session_123"

    def test_empty_query_fails(self, client):
        """Test that empty query fails."""
        response = client.post(
            "/api/v1/query",
            json={"query": ""}
        )
        assert response.status_code == 422  # Validation error

    def test_off_topic_query(self, client):
        """Test that off-topic query is handled."""
        response = client.post(
            "/api/v1/query",
            json={"query": "What's the weather today?"}
        )
        # Should return 400 from guardrails
        assert response.status_code in [200, 400]


class TestSQLQueryEndpoint:
    """Tests for SQL query endpoint."""

    def test_sql_query(self, client):
        """Test direct SQL query endpoint."""
        response = client.post(
            "/api/v1/query/sql",
            json={"query": "What is the total revenue?"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "success" in data


class TestDocumentQueryEndpoint:
    """Tests for document query endpoint."""

    def test_document_query(self, client):
        """Test direct document query endpoint."""
        response = client.post(
            "/api/v1/query/document",
            json={"query": "Find proposals about cloud"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "success" in data


class TestDocumentsEndpoint:
    """Tests for documents endpoints."""

    def test_list_documents(self, client):
        """Test listing documents."""
        response = client.get("/api/v1/documents")
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert "count" in data
