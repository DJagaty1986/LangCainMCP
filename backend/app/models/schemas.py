"""
Pydantic models for request/response schemas.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field
from enum import Enum


class QueryType(str, Enum):
    """Types of queries the system can handle."""
    SQL = "sql"
    DOCUMENT = "document"
    HYBRID = "hybrid"
    UNKNOWN = "unknown"


class AgentType(str, Enum):
    """Types of agents available in the system."""
    ROUTER = "router"
    SQL_SEARCH = "sql_search"
    SQL_EXECUTION = "sql_execution"
    DOCUMENT_SEARCH = "document_search"


class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    query: str = Field(..., min_length=1, max_length=5000, description="User query")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")
    session_id: Optional[str] = Field(default=None, description="Session identifier")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "What was the total revenue for Q3 2024?",
                "context": {"department": "sales"},
                "session_id": "session_123"
            }
        }


class SQLResult(BaseModel):
    """Model for SQL query results."""
    query: str = Field(..., description="Executed SQL query")
    columns: List[str] = Field(default_factory=list, description="Column names")
    data: List[List[Any]] = Field(default_factory=list, description="Result data rows")
    row_count: int = Field(default=0, description="Number of rows returned")
    execution_time_ms: float = Field(default=0.0, description="Query execution time")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "SELECT * FROM revenue WHERE quarter = 'Q3'",
                "columns": ["quarter", "revenue", "region"],
                "data": [["Q3", 1500000, "North"], ["Q3", 1200000, "South"]],
                "row_count": 2,
                "execution_time_ms": 125.5
            }
        }


class DocumentResult(BaseModel):
    """Model for document search results."""
    document_name: str = Field(..., description="Name of the source document")
    document_type: str = Field(..., description="Type of document (SOW, Proposal, etc.)")
    content: str = Field(..., description="Relevant content excerpt")
    relevance_score: float = Field(..., ge=0, le=1, description="Relevance score")
    page_number: Optional[int] = Field(default=None, description="Page number if applicable")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")

    class Config:
        json_schema_extra = {
            "example": {
                "document_name": "Cloud_Migration_Proposal_2024.pdf",
                "document_type": "Proposal",
                "content": "Our cloud migration service offers...",
                "relevance_score": 0.92,
                "page_number": 5,
                "metadata": {"client": "Acme Corp", "date": "2024-01-15"}
            }
        }


class VisualizationData(BaseModel):
    """Model for visualization data."""
    chart_type: str = Field(..., description="Type of chart (bar, line, pie, etc.)")
    title: str = Field(..., description="Chart title")
    data: Dict[str, Any] = Field(..., description="Chart data")
    options: Optional[Dict[str, Any]] = Field(default=None, description="Chart options")


class AgentResponse(BaseModel):
    """Response from an individual agent."""
    agent_type: AgentType = Field(..., description="Type of agent that processed the request")
    success: bool = Field(..., description="Whether the agent succeeded")
    message: str = Field(..., description="Agent message or response")
    data: Optional[Any] = Field(default=None, description="Agent-specific data")
    execution_time_ms: float = Field(default=0.0, description="Processing time")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")


class QueryResponse(BaseModel):
    """Complete response for a query."""
    success: bool = Field(..., description="Whether the query was successful")
    query_type: QueryType = Field(..., description="Detected query type")
    response: str = Field(..., description="Natural language response")

    # SQL-specific fields
    sql_queries: Optional[List[str]] = Field(default=None, description="Executed SQL queries")
    sql_results: Optional[List[SQLResult]] = Field(default=None, description="SQL query results")

    # Document-specific fields
    document_results: Optional[List[DocumentResult]] = Field(
        default=None, description="Document search results"
    )

    # Visualization
    visualizations: Optional[List[VisualizationData]] = Field(
        default=None, description="Visualization data for charts"
    )

    # Insights and recommendations
    insights: Optional[List[str]] = Field(default=None, description="Business insights")
    recommendations: Optional[List[str]] = Field(default=None, description="Actionable recommendations")

    # Metadata
    session_id: Optional[str] = Field(default=None, description="Session identifier")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    processing_time_ms: float = Field(default=0.0, description="Total processing time")
    agent_trace: Optional[List[Dict[str, Any]]] = Field(
        default=None, description="Agent execution trace for debugging"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "query_type": "sql",
                "response": "The total revenue for Q3 2024 was $15.2M, representing a 12% increase from Q2.",
                "sql_queries": ["SELECT SUM(revenue) FROM sales WHERE quarter = 'Q3' AND year = 2024"],
                "sql_results": [{
                    "query": "SELECT SUM(revenue) FROM sales WHERE quarter = 'Q3' AND year = 2024",
                    "columns": ["total_revenue"],
                    "data": [[15200000]],
                    "row_count": 1,
                    "execution_time_ms": 45.2
                }],
                "insights": ["Revenue grew 12% quarter-over-quarter", "North region led growth"],
                "recommendations": ["Consider expanding North region strategy to other regions"],
                "processing_time_ms": 1250.5
            }
        }


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str = Field(..., description="Overall health status")
    version: str = Field(..., description="Application version")
    components: Dict[str, str] = Field(..., description="Component health statuses")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class GuardrailResult(BaseModel):
    """Result from guardrail validation."""
    passed: bool = Field(..., description="Whether validation passed")
    message: Optional[str] = Field(default=None, description="Validation message")
    violations: Optional[List[str]] = Field(default=None, description="List of violations")
    sanitized_content: Optional[str] = Field(default=None, description="Sanitized content if applicable")


class AgentThought(BaseModel):
    """Represents a thought in the ReAct framework."""
    step: int = Field(..., description="Step number in the reasoning chain")
    thought: str = Field(..., description="Agent's reasoning")
    action: Optional[str] = Field(default=None, description="Planned action")
    action_input: Optional[Dict[str, Any]] = Field(default=None, description="Action parameters")
    observation: Optional[str] = Field(default=None, description="Result of the action")
