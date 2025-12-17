"""
SQL Execution Agent - Executes SQL queries on Snowflake.

This agent handles:
1. Query validation and safety checks
2. Query execution
3. Result formatting
"""
import logging
import time
from typing import Any, Dict, Optional

from app.agents.base_agent import BaseAgent
from app.models.schemas import AgentResponse, AgentType
from app.core.snowflake_client import SnowflakeClient
from app.middleware.guardrails import OutputGuardrails

logger = logging.getLogger(__name__)


class SQLExecutionAgent(BaseAgent):
    """
    Agent responsible for executing SQL queries on Snowflake.
    """

    def __init__(self, snowflake_client: Optional[SnowflakeClient] = None):
        super().__init__(AgentType.SQL_EXECUTION, "SQLExecutionAgent")
        self.snowflake_client = snowflake_client

    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Execute a SQL query and return formatted results.

        Args:
            query: SQL query to execute
            context: Optional context

        Returns:
            AgentResponse with query results
        """
        start_time = time.time()
        context = context or {}

        self.logger.log_thought(1, f"Preparing to execute SQL: {query[:100]}...")

        try:
            # Step 1: Validate the query
            if self.snowflake_client:
                is_valid, error = await self.snowflake_client.validate_query(query)
                if not is_valid:
                    raise ValueError(f"Query validation failed: {error}")

            self.logger.log_action(1, "validate_query", {"valid": True})

            # Step 2: Execute the query
            self.logger.log_action(2, "execute_query", {"query": query[:50] + "..."})

            if self.snowflake_client:
                result = await self.snowflake_client.execute_query(query)
            else:
                # Create a mock client for demo purposes
                mock_client = SnowflakeClient()
                result = await mock_client.execute_query(query)

            self.logger.log_observation(2, f"Retrieved {result['row_count']} rows")

            # Step 3: Validate result through output guardrails
            guardrail_result = OutputGuardrails.validate_sql_result(result)
            if not guardrail_result.passed:
                self.logger.log_thought(3, "Output guardrail flagged result, applying sanitization")
                # Result is already sanitized in guardrail

            # Step 4: Format the result
            formatted_result = self._format_result(result)

            execution_time = (time.time() - start_time) * 1000
            self.logger.log_completion(f"Query executed with {result['row_count']} rows", execution_time)

            return self.create_response(
                success=True,
                message=f"Query executed successfully. Retrieved {result['row_count']} rows.",
                data=formatted_result,
                execution_time_ms=execution_time,
                metadata={
                    "query_time_ms": result.get("execution_time_ms", 0),
                    "row_count": result.get("row_count", 0)
                }
            )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self.logger.log_error(str(e), e)

            return self.create_response(
                success=False,
                message=f"Query execution failed: {str(e)}",
                execution_time_ms=execution_time
            )

    def _format_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format query result for response.

        Args:
            result: Raw query result

        Returns:
            Formatted result dictionary
        """
        # Create a clean copy of the result
        formatted = {
            "query": result.get("query", ""),
            "columns": result.get("columns", []),
            "data": result.get("data", []),
            "row_count": result.get("row_count", 0),
            "execution_time_ms": result.get("execution_time_ms", 0)
        }

        # Format numeric values for readability
        if formatted["data"] and formatted["columns"]:
            formatted["data"] = self._format_numeric_values(
                formatted["data"],
                formatted["columns"]
            )

        return formatted

    def _format_numeric_values(
        self,
        data: list,
        columns: list
    ) -> list:
        """
        Format numeric values for better readability.

        Args:
            data: Row data
            columns: Column names

        Returns:
            Formatted data
        """
        # Identify numeric columns that should be formatted
        currency_keywords = ['revenue', 'amount', 'cost', 'budget', 'expense', 'value', 'ltv']
        percentage_keywords = ['pct', 'percent', 'growth', 'margin', 'variance']

        formatted_data = []
        for row in data:
            formatted_row = list(row)
            for i, col in enumerate(columns):
                if i >= len(formatted_row):
                    continue

                value = formatted_row[i]
                col_lower = col.lower()

                if isinstance(value, (int, float)):
                    # Format as currency
                    if any(kw in col_lower for kw in currency_keywords):
                        if value >= 1000000:
                            formatted_row[i] = f"${value/1000000:.2f}M"
                        elif value >= 1000:
                            formatted_row[i] = f"${value/1000:.1f}K"
                        else:
                            formatted_row[i] = f"${value:,.2f}"
                    # Format as percentage
                    elif any(kw in col_lower for kw in percentage_keywords):
                        formatted_row[i] = f"{value:.1f}%"

            formatted_data.append(formatted_row)

        return formatted_data

    async def execute_raw(self, query: str) -> Dict[str, Any]:
        """
        Execute a raw SQL query without formatting.

        Args:
            query: SQL query to execute

        Returns:
            Raw query result
        """
        if self.snowflake_client:
            return await self.snowflake_client.execute_query(query)
        else:
            mock_client = SnowflakeClient()
            return await mock_client.execute_query(query)
