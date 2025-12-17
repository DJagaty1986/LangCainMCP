"""
Unit tests for Pydantic models.
"""
import pytest
from datetime import datetime
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'backend'))

from app.models.schemas import (
    QueryRequest,
    QueryResponse,
    SQLResult,
    DocumentResult,
    QueryType,
    AgentType
)


class TestQueryRequest:
    """Tests for QueryRequest model."""

    def test_valid_request(self):
        """Test creating a valid request."""
        request = QueryRequest(query="What is the revenue?")
        assert request.query == "What is the revenue?"
        assert request.context is None
        assert request.session_id is None

    def test_request_with_context(self):
        """Test request with context."""
        request = QueryRequest(
            query="Show revenue",
            context={"department": "sales"},
            session_id="session_123"
        )
        assert request.context == {"department": "sales"}
        assert request.session_id == "session_123"

    def test_empty_query_fails(self):
        """Test that empty query fails validation."""
        with pytest.raises(ValueError):
            QueryRequest(query="")


class TestQueryResponse:
    """Tests for QueryResponse model."""

    def test_successful_response(self):
        """Test creating a successful response."""
        response = QueryResponse(
            success=True,
            query_type=QueryType.SQL,
            response="Revenue is $1M"
        )
        assert response.success is True
        assert response.query_type == QueryType.SQL

    def test_response_with_sql_results(self):
        """Test response with SQL results."""
        sql_result = SQLResult(
            query="SELECT * FROM revenue",
            columns=["quarter", "revenue"],
            data=[["Q3", 1000000]],
            row_count=1,
            execution_time_ms=50.0
        )
        response = QueryResponse(
            success=True,
            query_type=QueryType.SQL,
            response="Here's the data",
            sql_results=[sql_result]
        )
        assert len(response.sql_results) == 1
        assert response.sql_results[0].row_count == 1

    def test_response_with_document_results(self):
        """Test response with document results."""
        doc_result = DocumentResult(
            document_name="proposal.pdf",
            document_type="Proposal",
            content="Cloud migration proposal...",
            relevance_score=0.92
        )
        response = QueryResponse(
            success=True,
            query_type=QueryType.DOCUMENT,
            response="Found documents",
            document_results=[doc_result]
        )
        assert len(response.document_results) == 1
        assert response.document_results[0].relevance_score == 0.92


class TestSQLResult:
    """Tests for SQLResult model."""

    def test_valid_result(self):
        """Test creating a valid SQL result."""
        result = SQLResult(
            query="SELECT COUNT(*) FROM clients",
            columns=["count"],
            data=[[100]],
            row_count=1,
            execution_time_ms=25.5
        )
        assert result.query == "SELECT COUNT(*) FROM clients"
        assert result.row_count == 1
        assert result.execution_time_ms == 25.5

    def test_empty_result(self):
        """Test creating an empty result."""
        result = SQLResult(
            query="SELECT * FROM empty_table",
            columns=[],
            data=[],
            row_count=0,
            execution_time_ms=10.0
        )
        assert result.row_count == 0
        assert len(result.data) == 0


class TestDocumentResult:
    """Tests for DocumentResult model."""

    def test_valid_result(self):
        """Test creating a valid document result."""
        result = DocumentResult(
            document_name="Cloud_Migration.pdf",
            document_type="Service Offering",
            content="Our cloud services...",
            relevance_score=0.95,
            page_number=5
        )
        assert result.document_name == "Cloud_Migration.pdf"
        assert result.relevance_score == 0.95
        assert result.page_number == 5

    def test_relevance_score_bounds(self):
        """Test that relevance score is bounded."""
        # Valid score
        result = DocumentResult(
            document_name="test.pdf",
            document_type="Test",
            content="Test content",
            relevance_score=0.5
        )
        assert 0 <= result.relevance_score <= 1


class TestEnums:
    """Tests for enum types."""

    def test_query_type_values(self):
        """Test QueryType enum values."""
        assert QueryType.SQL.value == "sql"
        assert QueryType.DOCUMENT.value == "document"
        assert QueryType.HYBRID.value == "hybrid"
        assert QueryType.UNKNOWN.value == "unknown"

    def test_agent_type_values(self):
        """Test AgentType enum values."""
        assert AgentType.ROUTER.value == "router"
        assert AgentType.SQL_SEARCH.value == "sql_search"
        assert AgentType.SQL_EXECUTION.value == "sql_execution"
        assert AgentType.DOCUMENT_SEARCH.value == "document_search"
