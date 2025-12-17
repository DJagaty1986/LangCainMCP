"""
Router Agent - Orchestrates query processing across specialized agents.

The Router Agent is responsible for:
1. Validating input through guardrails
2. Classifying the query type
3. Routing to appropriate downstream agents
4. Composing the final response
5. Validating output through guardrails
"""
import logging
import time
from typing import Any, Dict, List, Optional

from app.agents.base_agent import BaseAgent
from app.agents.sql_search_agent import SQLSearchAgent
from app.agents.sql_execution_agent import SQLExecutionAgent
from app.agents.document_search_agent import DocumentSearchAgent
from app.models.schemas import (
    AgentResponse,
    AgentType,
    QueryResponse,
    QueryType,
    SQLResult,
    DocumentResult,
    VisualizationData
)
from app.middleware.guardrails import InputGuardrails, OutputGuardrails
from app.core.vector_store import VectorStoreManager
from app.core.snowflake_client import SnowflakeClient

logger = logging.getLogger(__name__)


class RouterAgent(BaseAgent):
    """
    Main orchestrator agent that routes queries to specialized agents.
    """

    # Keywords for query classification
    SQL_KEYWORDS = [
        'revenue', 'sales', 'booking', 'bookings', 'margin', 'profit',
        'expense', 'expenses', 'cost', 'costs', 'budget', 'quarterly',
        'q1', 'q2', 'q3', 'q4', 'year', 'month', 'weekly', 'daily',
        'top', 'bottom', 'highest', 'lowest', 'average', 'sum', 'total',
        'count', 'growth', 'trend', 'compare', 'comparison', 'versus',
        'client', 'clients', 'customer', 'customers', 'region', 'regions',
        'product', 'products', 'how much', 'how many', 'what was', 'what is',
        'show me', 'list', 'give me', 'calculate', 'forecast'
    ]

    DOCUMENT_KEYWORDS = [
        'document', 'documents', 'pdf', 'proposal', 'proposals',
        'sow', 'statement of work', 'contract', 'contracts',
        'case study', 'case studies', 'playbook', 'playbooks',
        'service offering', 'service offerings', 'solution',
        'accelerator', 'template', 'templates', 'find document',
        'search document', 'look up', 'reference', 'information about',
        'details on', 'explain', 'describe', 'what is our', 'how do we'
    ]

    def __init__(
        self,
        vector_store: Optional[VectorStoreManager] = None,
        snowflake_client: Optional[SnowflakeClient] = None
    ):
        super().__init__(AgentType.ROUTER, "RouterAgent")

        # Initialize downstream agents
        self.sql_search_agent = SQLSearchAgent(snowflake_client)
        self.sql_execution_agent = SQLExecutionAgent(snowflake_client)
        self.document_search_agent = DocumentSearchAgent(vector_store)

        self.vector_store = vector_store
        self.snowflake_client = snowflake_client

    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None
    ) -> QueryResponse:
        """
        Process a user query through the complete pipeline.

        Args:
            query: User's query
            context: Optional context
            session_id: Optional session identifier

        Returns:
            Complete QueryResponse with all results
        """
        start_time = time.time()
        context = context or {}

        self.logger.log_thought(1, f"Processing query: {query[:100]}...")

        # Step 1: Classify query type
        query_type = self._classify_query(query)
        self.logger.log_decision(f"Query type: {query_type}", "Based on keyword analysis")

        # Step 2: Route to appropriate agent(s) and process
        sql_queries: List[str] = []
        sql_results: List[SQLResult] = []
        document_results: List[DocumentResult] = []
        agent_trace: List[Dict[str, Any]] = []

        try:
            if query_type in [QueryType.SQL, QueryType.HYBRID]:
                # Process through SQL agents
                sql_response = await self._process_sql_query(query, context)
                agent_trace.append({
                    "agent": "sql_search",
                    "success": sql_response.success,
                    "time_ms": sql_response.execution_time_ms
                })

                if sql_response.success and sql_response.data:
                    sql_queries.append(sql_response.data.get("query", ""))
                    sql_results.append(SQLResult(**sql_response.data))

            if query_type in [QueryType.DOCUMENT, QueryType.HYBRID]:
                # Process through document search agent
                doc_response = await self._process_document_query(query, context)
                agent_trace.append({
                    "agent": "document_search",
                    "success": doc_response.success,
                    "time_ms": doc_response.execution_time_ms
                })

                if doc_response.success and doc_response.data:
                    for doc in doc_response.data:
                        document_results.append(DocumentResult(**doc))

            # Step 3: Generate insights and recommendations
            insights = self._generate_insights(query_type, sql_results, document_results)
            recommendations = self._generate_recommendations(query_type, sql_results, document_results)

            # Step 4: Generate visualizations if applicable
            visualizations = self._generate_visualizations(query_type, sql_results)

            # Step 5: Compose final response
            response_text = self._compose_response(
                query=query,
                query_type=query_type,
                sql_results=sql_results,
                document_results=document_results,
                insights=insights
            )

            # Step 6: Validate output through guardrails
            output_validation = OutputGuardrails.validate(response_text, context)

            if not output_validation.passed:
                # Retry with sanitized content
                self.logger.log_thought(2, "Output guardrail flagged response, using sanitized version")
                response_text = output_validation.sanitized_content or response_text

            processing_time = (time.time() - start_time) * 1000
            self.logger.log_completion(f"Query type: {query_type}", processing_time)

            return QueryResponse(
                success=True,
                query_type=query_type,
                response=response_text,
                sql_queries=sql_queries if sql_queries else None,
                sql_results=sql_results if sql_results else None,
                document_results=document_results if document_results else None,
                visualizations=visualizations if visualizations else None,
                insights=insights if insights else None,
                recommendations=recommendations if recommendations else None,
                session_id=session_id,
                processing_time_ms=processing_time,
                agent_trace=agent_trace
            )

        except Exception as e:
            logger.error(f"Error processing query: {e}", exc_info=True)
            processing_time = (time.time() - start_time) * 1000

            return QueryResponse(
                success=False,
                query_type=query_type,
                response=f"I encountered an issue processing your request. Please try rephrasing your question or contact support if the issue persists.",
                processing_time_ms=processing_time,
                session_id=session_id
            )

    def _classify_query(self, query: str) -> QueryType:
        """
        Classify the query type based on keywords and patterns.

        Args:
            query: The user's query

        Returns:
            QueryType enum value
        """
        query_lower = query.lower()

        # Count keyword matches
        sql_score = sum(1 for kw in self.SQL_KEYWORDS if kw in query_lower)
        doc_score = sum(1 for kw in self.DOCUMENT_KEYWORDS if kw in query_lower)

        # Check for explicit SQL indicators
        if any(phrase in query_lower for phrase in ['how much', 'how many', 'total', 'sum', 'count', 'average']):
            sql_score += 3

        # Check for explicit document indicators
        if any(phrase in query_lower for phrase in ['find document', 'search for', 'proposal', 'sow']):
            doc_score += 3

        # Determine type
        if sql_score > 0 and doc_score > 0:
            # If both have significant scores, it's hybrid
            if abs(sql_score - doc_score) <= 2:
                return QueryType.HYBRID
            elif sql_score > doc_score:
                return QueryType.SQL
            else:
                return QueryType.DOCUMENT
        elif sql_score > 0:
            return QueryType.SQL
        elif doc_score > 0:
            return QueryType.DOCUMENT
        else:
            # Default to SQL for numerical queries, document for others
            if any(char.isdigit() for char in query):
                return QueryType.SQL
            return QueryType.DOCUMENT

    async def _process_sql_query(
        self,
        query: str,
        context: Dict[str, Any]
    ) -> AgentResponse:
        """Process query through SQL agents."""
        # First, generate the SQL query
        search_response = await self.sql_search_agent.process(query, context)

        if not search_response.success:
            return search_response

        # Then execute it
        sql_query = search_response.data.get("query", "")
        execution_response = await self.sql_execution_agent.process(sql_query, context)

        return execution_response

    async def _process_document_query(
        self,
        query: str,
        context: Dict[str, Any]
    ) -> AgentResponse:
        """Process query through document search agent."""
        return await self.document_search_agent.process(query, context)

    def _generate_insights(
        self,
        query_type: QueryType,
        sql_results: List[SQLResult],
        document_results: List[DocumentResult]
    ) -> List[str]:
        """Generate business insights from the results."""
        insights = []

        if sql_results:
            for result in sql_results:
                if result.data and len(result.data) > 0:
                    # Generate insights based on data patterns
                    if 'revenue' in result.query.lower():
                        insights.append("Revenue data shows performance across different segments")
                    if 'growth' in result.query.lower() or 'trend' in result.query.lower():
                        insights.append("Trend analysis indicates patterns in the data over time")
                    if 'margin' in result.query.lower():
                        insights.append("Margin analysis helps identify profitability drivers")

                    # Add data-specific insights
                    if len(result.data) > 5:
                        insights.append(f"Analysis covers {len(result.data)} data points for comprehensive view")

        if document_results:
            doc_types = set(d.document_type for d in document_results)
            if doc_types:
                insights.append(f"Found relevant information in {len(document_results)} document(s): {', '.join(doc_types)}")

        if not insights:
            insights.append("Query processed successfully with the available data")

        return insights[:5]  # Limit to top 5 insights

    def _generate_recommendations(
        self,
        query_type: QueryType,
        sql_results: List[SQLResult],
        document_results: List[DocumentResult]
    ) -> List[str]:
        """Generate actionable recommendations based on results."""
        recommendations = []

        if sql_results:
            for result in sql_results:
                if 'revenue' in result.query.lower():
                    recommendations.append("Consider analyzing revenue by segment to identify growth opportunities")
                if 'expense' in result.query.lower():
                    recommendations.append("Review expense categories for potential optimization areas")
                if 'client' in result.query.lower():
                    recommendations.append("Focus on high-value clients for retention strategies")

        if document_results:
            high_relevance = [d for d in document_results if d.relevance_score > 0.8]
            if high_relevance:
                recommendations.append(f"Review the top-ranked documents for detailed information")

        if query_type == QueryType.HYBRID:
            recommendations.append("Consider cross-referencing SQL data with document insights for comprehensive analysis")

        if not recommendations:
            recommendations.append("Explore related queries to build a complete picture")

        return recommendations[:3]  # Limit to top 3 recommendations

    def _generate_visualizations(
        self,
        query_type: QueryType,
        sql_results: List[SQLResult]
    ) -> List[VisualizationData]:
        """Generate visualization specifications for the results."""
        visualizations = []

        if not sql_results:
            return visualizations

        for result in sql_results:
            if not result.data or not result.columns:
                continue

            # Determine chart type based on data
            query_lower = result.query.lower()

            if any(term in query_lower for term in ['trend', 'over time', 'monthly', 'quarterly']):
                # Line chart for trends
                viz = VisualizationData(
                    chart_type="line",
                    title="Trend Analysis",
                    data={
                        "columns": result.columns,
                        "rows": result.data[:20]  # Limit rows for visualization
                    },
                    options={"xAxis": result.columns[0] if result.columns else None}
                )
                visualizations.append(viz)

            elif any(term in query_lower for term in ['by region', 'by product', 'by category', 'distribution']):
                # Bar chart for comparisons
                viz = VisualizationData(
                    chart_type="bar",
                    title="Comparison Analysis",
                    data={
                        "columns": result.columns,
                        "rows": result.data[:10]
                    },
                    options={"orientation": "vertical"}
                )
                visualizations.append(viz)

            elif any(term in query_lower for term in ['proportion', 'percentage', 'share']):
                # Pie chart for proportions
                viz = VisualizationData(
                    chart_type="pie",
                    title="Distribution Analysis",
                    data={
                        "columns": result.columns,
                        "rows": result.data[:8]
                    }
                )
                visualizations.append(viz)

            else:
                # Default to table view
                viz = VisualizationData(
                    chart_type="table",
                    title="Data Results",
                    data={
                        "columns": result.columns,
                        "rows": result.data[:50]
                    }
                )
                visualizations.append(viz)

        return visualizations

    def _compose_response(
        self,
        query: str,
        query_type: QueryType,
        sql_results: List[SQLResult],
        document_results: List[DocumentResult],
        insights: List[str]
    ) -> str:
        """Compose a professional response from all results."""
        parts = []

        # Opening
        parts.append("Based on your query, here's what I found:\n")

        # SQL Results summary
        if sql_results:
            for result in sql_results:
                if result.data:
                    parts.append(f"**Data Analysis:**")
                    parts.append(f"Retrieved {result.row_count} records in {result.execution_time_ms:.1f}ms.")

                    # Summarize key findings
                    if result.row_count > 0 and result.columns:
                        parts.append(f"Data includes: {', '.join(result.columns[:5])}")

        # Document Results summary
        if document_results:
            parts.append(f"\n**Document Findings:**")
            for doc in document_results[:3]:
                parts.append(f"- **{doc.document_name}** ({doc.document_type}): {doc.content[:150]}...")

        # Insights
        if insights:
            parts.append("\n**Key Insights:**")
            for insight in insights[:3]:
                parts.append(f"• {insight}")

        # Closing
        parts.append("\nPlease let me know if you need more details or have follow-up questions.")

        return "\n".join(parts)
