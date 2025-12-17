"""
Unit tests for agent modules.
"""
import pytest
import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'backend'))

from app.agents.sql_search_agent import SQLSearchAgent
from app.agents.document_search_agent import DocumentSearchAgent
from app.models.schemas import AgentType


class TestSQLSearchAgent:
    """Tests for SQL Search Agent."""

    @pytest.fixture
    def agent(self):
        """Create a SQL Search Agent instance."""
        return SQLSearchAgent()

    def test_agent_initialization(self, agent):
        """Test agent initializes correctly."""
        assert agent.agent_type == AgentType.SQL_SEARCH
        assert agent.name == "SQLSearchAgent"

    def test_extract_intent_revenue(self, agent):
        """Test intent extraction for revenue queries."""
        query = "What was the total revenue for Q3 2024?"
        intent = agent._extract_intent(query)

        assert intent["metric"] == "revenue"
        assert intent["filters"]["quarter"] == "Q3"
        assert intent["filters"]["year"] == 2024

    def test_extract_intent_bookings(self, agent):
        """Test intent extraction for booking queries."""
        query = "Show me bookings for the North region"
        intent = agent._extract_intent(query)

        assert intent["metric"] == "bookings"

    def test_extract_intent_top_n(self, agent):
        """Test intent extraction for top N queries."""
        query = "What are the top 5 clients by revenue?"
        intent = agent._extract_intent(query)

        assert intent["limit"] == 5
        assert intent["order_by"] == "DESC"

    def test_select_template_revenue(self, agent):
        """Test template selection for revenue queries."""
        intent = {"metric": "revenue", "group_by": []}
        template = agent._select_template(intent)
        assert template == "revenue_total"

    def test_select_template_revenue_by_region(self, agent):
        """Test template selection for regional revenue."""
        intent = {"metric": "revenue", "group_by": ["region"]}
        template = agent._select_template(intent)
        assert template == "revenue_by_region"

    @pytest.mark.asyncio
    async def test_process_query(self, agent):
        """Test processing a query."""
        response = await agent.process("What is the total revenue?")

        assert response.success is True
        assert response.agent_type == AgentType.SQL_SEARCH
        assert "query" in response.data


class TestDocumentSearchAgent:
    """Tests for Document Search Agent."""

    @pytest.fixture
    def agent(self):
        """Create a Document Search Agent instance."""
        return DocumentSearchAgent()

    def test_agent_initialization(self, agent):
        """Test agent initializes correctly."""
        assert agent.agent_type == AgentType.DOCUMENT_SEARCH
        assert agent.name == "DocumentSearchAgent"

    def test_detect_document_type_sow(self, agent):
        """Test document type detection for SOW."""
        query = "Find the statement of work for Acme"
        doc_type = agent._detect_document_type(query)
        assert doc_type == "sow"

    def test_detect_document_type_proposal(self, agent):
        """Test document type detection for proposal."""
        query = "Show me the proposal for cloud migration"
        doc_type = agent._detect_document_type(query)
        assert doc_type == "proposal"

    def test_detect_document_type_none(self, agent):
        """Test document type detection when no specific type."""
        query = "Find information about our services"
        doc_type = agent._detect_document_type(query)
        assert doc_type is None

    def test_enhance_query(self, agent):
        """Test query enhancement."""
        query = "Please can you show me cloud proposals"
        enhanced = agent._enhance_query(query)

        assert "please" not in enhanced
        assert "can you" not in enhanced
        assert "cloud" in enhanced

    @pytest.mark.asyncio
    async def test_process_query(self, agent):
        """Test processing a document search query."""
        response = await agent.process("Find proposals about cloud migration")

        assert response.success is True
        assert response.agent_type == AgentType.DOCUMENT_SEARCH
