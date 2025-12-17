"""
MCP (Model Context Protocol) Tools for Sales Enablement AI.

These tools are exposed via the MCP server and can be called by agents.
"""
import logging
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


@dataclass
class ToolParameter:
    """Definition of a tool parameter."""
    name: str
    type: str
    description: str
    required: bool = True
    default: Any = None


@dataclass
class ToolDefinition:
    """Definition of an MCP tool."""
    name: str
    description: str
    parameters: List[ToolParameter] = field(default_factory=list)
    handler: Optional[Callable] = None


class BaseMCPTool(ABC):
    """Base class for MCP tools."""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.logger = logging.getLogger(f"tool.{name}")

    @abstractmethod
    async def execute(self, **kwargs) -> Dict[str, Any]:
        """Execute the tool with given parameters."""
        pass

    def get_definition(self) -> ToolDefinition:
        """Get the tool definition for MCP registration."""
        return ToolDefinition(
            name=self.name,
            description=self.description,
            parameters=self._get_parameters(),
            handler=self.execute
        )

    @abstractmethod
    def _get_parameters(self) -> List[ToolParameter]:
        """Get the list of parameters for this tool."""
        pass


class SQLQueryTool(BaseMCPTool):
    """
    Tool for executing SQL queries on Snowflake.
    """

    def __init__(self, snowflake_client=None):
        super().__init__(
            name="sql_query",
            description="Execute a SQL query on the Snowflake database to retrieve financial and sales data."
        )
        self.snowflake_client = snowflake_client

    def _get_parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="The SQL query to execute. Must be a SELECT statement.",
                required=True
            ),
            ToolParameter(
                name="limit",
                type="integer",
                description="Maximum number of rows to return (default: 100)",
                required=False,
                default=100
            )
        ]

    async def execute(self, query: str, limit: int = 100, **kwargs) -> Dict[str, Any]:
        """
        Execute a SQL query.

        Args:
            query: SQL query to execute
            limit: Maximum rows to return

        Returns:
            Query results
        """
        self.logger.info(f"Executing SQL query: {query[:100]}...")

        try:
            # Add LIMIT if not present
            query_upper = query.upper().strip()
            if "LIMIT" not in query_upper:
                query = f"{query.rstrip().rstrip(';')} LIMIT {limit}"

            if self.snowflake_client:
                result = await self.snowflake_client.execute_query(query)
            else:
                # Mock execution
                from app.core.snowflake_client import SnowflakeClient
                mock_client = SnowflakeClient()
                result = await mock_client.execute_query(query)

            return {
                "success": True,
                "data": result
            }

        except Exception as e:
            self.logger.error(f"SQL query failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }


class DocumentSearchTool(BaseMCPTool):
    """
    Tool for searching documents using vector similarity.
    """

    def __init__(self, vector_store=None):
        super().__init__(
            name="document_search",
            description="Search through company documents (SOWs, Proposals, Service Offerings, etc.) using semantic search."
        )
        self.vector_store = vector_store

    def _get_parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="The search query to find relevant documents.",
                required=True
            ),
            ToolParameter(
                name="document_type",
                type="string",
                description="Optional filter for document type (SOW, Proposal, Service Offering, etc.)",
                required=False
            ),
            ToolParameter(
                name="max_results",
                type="integer",
                description="Maximum number of results to return (default: 5)",
                required=False,
                default=5
            )
        ]

    async def execute(
        self,
        query: str,
        document_type: Optional[str] = None,
        max_results: int = 5,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Search for relevant documents.

        Args:
            query: Search query
            document_type: Optional document type filter
            max_results: Maximum results to return

        Returns:
            Search results
        """
        self.logger.info(f"Searching documents: {query[:100]}...")

        try:
            filter_dict = None
            if document_type:
                filter_dict = {"document_type": document_type}

            if self.vector_store:
                results = await self.vector_store.search(
                    query=query,
                    n_results=max_results,
                    filter_dict=filter_dict
                )
            else:
                # Return mock results
                results = self._get_mock_results(query, document_type)

            return {
                "success": True,
                "results": results,
                "count": len(results)
            }

        except Exception as e:
            self.logger.error(f"Document search failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _get_mock_results(
        self,
        query: str,
        document_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get mock search results."""
        results = [
            {
                "content": "Cloud migration services enable seamless transition to cloud platforms...",
                "metadata": {
                    "source": "Cloud_Migration_Service.pdf",
                    "document_type": "Service Offering"
                },
                "relevance_score": 0.92
            },
            {
                "content": "Our enterprise analytics proposal outlines a comprehensive data strategy...",
                "metadata": {
                    "source": "Analytics_Proposal.pdf",
                    "document_type": "Proposal"
                },
                "relevance_score": 0.87
            }
        ]

        if document_type:
            results = [r for r in results if r["metadata"]["document_type"] == document_type]

        return results


class DataAnalysisTool(BaseMCPTool):
    """
    Tool for analyzing data and generating insights.
    """

    def __init__(self):
        super().__init__(
            name="data_analysis",
            description="Analyze data to generate insights, trends, and recommendations."
        )

    def _get_parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="data",
                type="object",
                description="The data to analyze (columns and rows)",
                required=True
            ),
            ToolParameter(
                name="analysis_type",
                type="string",
                description="Type of analysis: 'summary', 'trend', 'comparison', 'distribution'",
                required=False,
                default="summary"
            )
        ]

    async def execute(
        self,
        data: Dict[str, Any],
        analysis_type: str = "summary",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Analyze data and generate insights.

        Args:
            data: Data to analyze
            analysis_type: Type of analysis to perform

        Returns:
            Analysis results with insights
        """
        self.logger.info(f"Analyzing data with type: {analysis_type}")

        try:
            columns = data.get("columns", [])
            rows = data.get("rows", data.get("data", []))

            insights = []
            metrics = {}

            if analysis_type == "summary":
                # Generate summary statistics
                metrics["row_count"] = len(rows)
                metrics["column_count"] = len(columns)

                # Find numeric columns and calculate stats
                for i, col in enumerate(columns):
                    try:
                        values = [row[i] for row in rows if isinstance(row[i], (int, float))]
                        if values:
                            metrics[f"{col}_avg"] = sum(values) / len(values)
                            metrics[f"{col}_min"] = min(values)
                            metrics[f"{col}_max"] = max(values)
                    except (IndexError, TypeError):
                        continue

                insights.append(f"Dataset contains {len(rows)} records across {len(columns)} columns")

            elif analysis_type == "trend":
                insights.append("Trend analysis shows patterns over time")
                if rows:
                    insights.append(f"Data spans {len(rows)} time periods")

            elif analysis_type == "comparison":
                insights.append("Comparison analysis highlights differences between segments")

            elif analysis_type == "distribution":
                insights.append("Distribution analysis shows data spread and concentration")

            return {
                "success": True,
                "analysis_type": analysis_type,
                "metrics": metrics,
                "insights": insights
            }

        except Exception as e:
            self.logger.error(f"Data analysis failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }


class MCPToolRegistry:
    """
    Registry for MCP tools.
    Manages tool registration and lookup.
    """

    def __init__(self):
        self._tools: Dict[str, BaseMCPTool] = {}

    def register(self, tool: BaseMCPTool) -> None:
        """Register a tool."""
        self._tools[tool.name] = tool
        logger.info(f"Registered MCP tool: {tool.name}")

    def get(self, name: str) -> Optional[BaseMCPTool]:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> List[ToolDefinition]:
        """List all registered tools."""
        return [tool.get_definition() for tool in self._tools.values()]

    async def execute(self, tool_name: str, **kwargs) -> Dict[str, Any]:
        """Execute a tool by name."""
        tool = self.get(tool_name)
        if not tool:
            return {"success": False, "error": f"Tool not found: {tool_name}"}

        return await tool.execute(**kwargs)

    def get_tools_schema(self) -> List[Dict[str, Any]]:
        """Get OpenAI-compatible tools schema."""
        schemas = []
        for tool in self._tools.values():
            definition = tool.get_definition()
            schema = {
                "type": "function",
                "function": {
                    "name": definition.name,
                    "description": definition.description,
                    "parameters": {
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                }
            }

            for param in definition.parameters:
                schema["function"]["parameters"]["properties"][param.name] = {
                    "type": param.type,
                    "description": param.description
                }
                if param.required:
                    schema["function"]["parameters"]["required"].append(param.name)

            schemas.append(schema)

        return schemas


def create_tool_registry(
    snowflake_client=None,
    vector_store=None
) -> MCPToolRegistry:
    """
    Create and configure the tool registry with all available tools.

    Args:
        snowflake_client: Snowflake client instance
        vector_store: Vector store instance

    Returns:
        Configured MCPToolRegistry
    """
    registry = MCPToolRegistry()

    # Register tools
    registry.register(SQLQueryTool(snowflake_client))
    registry.register(DocumentSearchTool(vector_store))
    registry.register(DataAnalysisTool())

    return registry
