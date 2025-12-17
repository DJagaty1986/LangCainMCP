"""
SQL Search Agent - Generates Snowflake SQL queries from natural language.

This agent uses the ReAct framework to:
1. Understand the user's data request
2. Map it to available schema
3. Generate optimized SQL queries
"""
import logging
import time
import re
from typing import Any, Dict, Optional

from app.agents.base_agent import BaseAgent
from app.models.schemas import AgentResponse, AgentType
from app.core.snowflake_client import SnowflakeClient

logger = logging.getLogger(__name__)


class SQLSearchAgent(BaseAgent):
    """
    Agent responsible for generating SQL queries from natural language.
    """

    # SQL templates for common query patterns
    SQL_TEMPLATES = {
        "revenue_total": """
SELECT
    {time_period},
    SUM(revenue) as total_revenue,
    AVG(growth_pct) as avg_growth
FROM REVENUE
{where_clause}
GROUP BY {time_period}
ORDER BY {time_period}
""",
        "revenue_by_region": """
SELECT
    region,
    {time_period},
    SUM(revenue) as total_revenue,
    AVG(growth_pct) as avg_growth
FROM REVENUE
{where_clause}
GROUP BY region, {time_period}
ORDER BY total_revenue DESC
""",
        "bookings_summary": """
SELECT
    client_name,
    booking_date,
    amount,
    product_line,
    status
FROM BOOKINGS
{where_clause}
ORDER BY amount DESC
{limit_clause}
""",
        "top_clients": """
SELECT
    client_name,
    industry,
    SUM(total_revenue) as total_revenue,
    SUM(lifetime_value) as total_ltv
FROM CLIENTS
{where_clause}
GROUP BY client_name, industry
ORDER BY total_revenue DESC
{limit_clause}
""",
        "expenses_analysis": """
SELECT
    category,
    {time_period},
    SUM(amount) as total_expense,
    SUM(budget) as total_budget,
    (SUM(amount) - SUM(budget)) / NULLIF(SUM(budget), 0) * 100 as variance_pct
FROM EXPENSES
{where_clause}
GROUP BY category, {time_period}
ORDER BY total_expense DESC
""",
        "margin_analysis": """
SELECT
    product_line,
    {time_period},
    SUM(revenue) as total_revenue,
    SUM(cost) as total_cost,
    (SUM(revenue) - SUM(cost)) / NULLIF(SUM(revenue), 0) * 100 as margin_pct
FROM MARGINS
{where_clause}
GROUP BY product_line, {time_period}
ORDER BY margin_pct DESC
"""
    }

    def __init__(self, snowflake_client: Optional[SnowflakeClient] = None):
        super().__init__(AgentType.SQL_SEARCH, "SQLSearchAgent")
        self.snowflake_client = snowflake_client
        self.schema_info = self._get_schema_info()

    def _get_schema_info(self) -> Dict[str, Any]:
        """Get schema information for query generation."""
        if self.snowflake_client:
            return self.snowflake_client.get_schema_info()
        return {
            "tables": [
                {
                    "name": "REVENUE",
                    "columns": ["quarter", "year", "region", "product_line", "revenue", "growth_pct"],
                    "description": "Revenue data by quarter, year, and region"
                },
                {
                    "name": "BOOKINGS",
                    "columns": ["booking_id", "client_name", "booking_date", "amount", "product_line", "status"],
                    "description": "Sales bookings and deals"
                },
                {
                    "name": "EXPENSES",
                    "columns": ["expense_id", "category", "quarter", "year", "amount", "budget"],
                    "description": "Operating expenses by category"
                },
                {
                    "name": "CLIENTS",
                    "columns": ["client_id", "client_name", "industry", "region", "total_revenue", "lifetime_value"],
                    "description": "Client master data"
                },
                {
                    "name": "MARGINS",
                    "columns": ["product_line", "quarter", "year", "revenue", "cost", "margin_pct"],
                    "description": "Profit margins by product line"
                }
            ]
        }

    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Generate SQL query from natural language.

        Args:
            query: Natural language query
            context: Optional context

        Returns:
            AgentResponse with generated SQL
        """
        start_time = time.time()
        context = context or {}

        self.logger.log_thought(1, f"Analyzing query to generate SQL: {query[:100]}...")

        try:
            # Step 1: Extract query intent and parameters
            intent = self._extract_intent(query)
            self.logger.log_action(1, "extract_intent", intent)

            # Step 2: Select appropriate template
            template = self._select_template(intent)
            self.logger.log_action(2, "select_template", {"template": template})

            # Step 3: Build the SQL query
            sql_query = self._build_query(intent, template)
            self.logger.log_action(3, "build_query", {"sql": sql_query[:100]})

            # Step 4: Validate the query
            if self.snowflake_client:
                is_valid, error = await self.snowflake_client.validate_query(sql_query)
                if not is_valid:
                    raise ValueError(f"Invalid SQL: {error}")

            execution_time = (time.time() - start_time) * 1000
            self.logger.log_completion("SQL generated successfully", execution_time)

            return self.create_response(
                success=True,
                message="SQL query generated successfully",
                data={
                    "query": sql_query,
                    "intent": intent,
                    "template_used": template
                },
                execution_time_ms=execution_time,
                metadata={"schema_tables": [t["name"] for t in self.schema_info["tables"]]}
            )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self.logger.log_error(str(e), e)

            return self.create_response(
                success=False,
                message=f"Failed to generate SQL: {str(e)}",
                execution_time_ms=execution_time
            )

    def _extract_intent(self, query: str) -> Dict[str, Any]:
        """
        Extract intent and parameters from natural language query.

        Args:
            query: Natural language query

        Returns:
            Dictionary with extracted intent and parameters
        """
        query_lower = query.lower()
        intent = {
            "metric": None,
            "aggregation": "SUM",
            "time_period": "quarter",
            "filters": {},
            "group_by": [],
            "order_by": None,
            "limit": None
        }

        # Detect metric type
        if any(term in query_lower for term in ['revenue', 'sales', 'income']):
            intent["metric"] = "revenue"
        elif any(term in query_lower for term in ['booking', 'bookings', 'deal', 'deals']):
            intent["metric"] = "bookings"
        elif any(term in query_lower for term in ['expense', 'expenses', 'cost', 'costs', 'spending']):
            intent["metric"] = "expenses"
        elif any(term in query_lower for term in ['margin', 'profit', 'profitability']):
            intent["metric"] = "margin"
        elif any(term in query_lower for term in ['client', 'clients', 'customer', 'customers']):
            intent["metric"] = "clients"

        # Detect aggregation
        if 'average' in query_lower or 'avg' in query_lower:
            intent["aggregation"] = "AVG"
        elif 'count' in query_lower or 'how many' in query_lower:
            intent["aggregation"] = "COUNT"
        elif 'minimum' in query_lower or 'min' in query_lower or 'lowest' in query_lower:
            intent["aggregation"] = "MIN"
        elif 'maximum' in query_lower or 'max' in query_lower or 'highest' in query_lower:
            intent["aggregation"] = "MAX"

        # Detect time period
        if 'yearly' in query_lower or 'annual' in query_lower or 'by year' in query_lower:
            intent["time_period"] = "year"
        elif 'monthly' in query_lower or 'by month' in query_lower:
            intent["time_period"] = "month"
        elif 'weekly' in query_lower or 'by week' in query_lower:
            intent["time_period"] = "week"

        # Detect specific quarter references
        quarter_match = re.search(r'q([1-4])\s*(\d{4})?', query_lower)
        if quarter_match:
            intent["filters"]["quarter"] = f"Q{quarter_match.group(1)}"
            if quarter_match.group(2):
                intent["filters"]["year"] = int(quarter_match.group(2))

        # Detect year references
        year_match = re.search(r'\b(20\d{2})\b', query_lower)
        if year_match and "year" not in intent["filters"]:
            intent["filters"]["year"] = int(year_match.group(1))

        # Detect grouping
        if 'by region' in query_lower or 'per region' in query_lower:
            intent["group_by"].append("region")
        if 'by product' in query_lower or 'per product' in query_lower:
            intent["group_by"].append("product_line")
        if 'by client' in query_lower or 'per client' in query_lower:
            intent["group_by"].append("client_name")
        if 'by category' in query_lower or 'per category' in query_lower:
            intent["group_by"].append("category")

        # Detect top N
        top_match = re.search(r'top\s*(\d+)', query_lower)
        if top_match:
            intent["limit"] = int(top_match.group(1))
            intent["order_by"] = "DESC"

        bottom_match = re.search(r'bottom\s*(\d+)', query_lower)
        if bottom_match:
            intent["limit"] = int(bottom_match.group(1))
            intent["order_by"] = "ASC"

        return intent

    def _select_template(self, intent: Dict[str, Any]) -> str:
        """
        Select the appropriate SQL template based on intent.

        Args:
            intent: Extracted intent dictionary

        Returns:
            Template name
        """
        metric = intent.get("metric", "revenue")
        group_by = intent.get("group_by", [])

        if metric == "revenue":
            if "region" in group_by:
                return "revenue_by_region"
            return "revenue_total"
        elif metric == "bookings":
            return "bookings_summary"
        elif metric == "expenses":
            return "expenses_analysis"
        elif metric == "margin":
            return "margin_analysis"
        elif metric == "clients":
            return "top_clients"
        else:
            return "revenue_total"

    def _build_query(self, intent: Dict[str, Any], template_name: str) -> str:
        """
        Build SQL query from template and intent.

        Args:
            intent: Extracted intent
            template_name: Name of template to use

        Returns:
            Complete SQL query string
        """
        template = self.SQL_TEMPLATES.get(template_name, self.SQL_TEMPLATES["revenue_total"])

        # Build WHERE clause
        where_conditions = []
        filters = intent.get("filters", {})

        if "quarter" in filters:
            where_conditions.append(f"quarter = '{filters['quarter']}'")
        if "year" in filters:
            where_conditions.append(f"year = {filters['year']}")
        if "region" in filters:
            where_conditions.append(f"region = '{filters['region']}'")

        where_clause = ""
        if where_conditions:
            where_clause = "WHERE " + " AND ".join(where_conditions)

        # Build LIMIT clause
        limit_clause = ""
        if intent.get("limit"):
            limit_clause = f"LIMIT {intent['limit']}"

        # Determine time period column
        time_period = intent.get("time_period", "quarter")
        if time_period == "year":
            time_period_col = "year"
        elif time_period == "month":
            time_period_col = "DATE_TRUNC('month', booking_date)"
        else:
            time_period_col = "quarter, year"

        # Fill template
        sql = template.format(
            time_period=time_period_col,
            where_clause=where_clause,
            limit_clause=limit_clause
        )

        # Clean up empty lines and extra whitespace
        sql = re.sub(r'\n\s*\n', '\n', sql)
        sql = sql.strip()

        return sql
