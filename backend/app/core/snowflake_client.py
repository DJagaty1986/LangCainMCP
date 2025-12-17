"""
Snowflake Database Client for SQL execution.
"""
import logging
import time
from typing import List, Dict, Any, Optional, Tuple
from contextlib import contextmanager

from app.config import settings

logger = logging.getLogger(__name__)


class SnowflakeClient:
    """
    Client for executing SQL queries on Snowflake.
    """

    def __init__(self):
        self.account = settings.snowflake_account
        self.user = settings.snowflake_user
        self.password = settings.snowflake_password
        self.warehouse = settings.snowflake_warehouse
        self.database = settings.snowflake_database
        self.schema = settings.snowflake_schema
        self.role = settings.snowflake_role
        self._connection = None
        self._mock_mode = False

        # Check if we have valid credentials
        if not all([self.account, self.user, self.password]):
            logger.warning("Snowflake credentials not configured. Running in mock mode.")
            self._mock_mode = True

    def _get_connection(self):
        """Get or create Snowflake connection."""
        if self._mock_mode:
            return None

        if self._connection is None:
            try:
                import snowflake.connector
                self._connection = snowflake.connector.connect(
                    account=self.account,
                    user=self.user,
                    password=self.password,
                    warehouse=self.warehouse,
                    database=self.database,
                    schema=self.schema,
                    role=self.role
                )
                logger.info("Snowflake connection established")
            except ImportError:
                logger.warning("snowflake-connector-python not installed. Running in mock mode.")
                self._mock_mode = True
                return None
            except Exception as e:
                logger.error(f"Failed to connect to Snowflake: {e}")
                self._mock_mode = True
                return None

        return self._connection

    async def execute_query(
        self,
        query: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a SQL query and return results.

        Args:
            query: SQL query to execute
            params: Optional query parameters

        Returns:
            Dictionary with columns, data, row_count, and execution_time_ms
        """
        start_time = time.time()

        # If in mock mode, return mock data
        if self._mock_mode:
            return await self._execute_mock_query(query)

        try:
            conn = self._get_connection()
            if conn is None:
                return await self._execute_mock_query(query)

            cursor = conn.cursor()

            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            # Fetch results
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            data = cursor.fetchall()

            execution_time = (time.time() - start_time) * 1000

            result = {
                "query": query,
                "columns": columns,
                "data": [list(row) for row in data],
                "row_count": len(data),
                "execution_time_ms": execution_time
            }

            cursor.close()
            logger.info(f"Query executed successfully. Rows: {len(data)}, Time: {execution_time:.2f}ms")

            return result

        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise

    async def _execute_mock_query(self, query: str) -> Dict[str, Any]:
        """
        Execute a mock query for demonstration purposes.
        Returns synthetic data based on the query pattern.
        """
        query_lower = query.lower()
        start_time = time.time()

        # Simulate query execution delay
        import asyncio
        await asyncio.sleep(0.1)

        # Generate mock data based on query type
        if 'revenue' in query_lower:
            columns = ["quarter", "year", "region", "revenue", "growth_pct"]
            data = [
                ["Q1", 2024, "North", 4500000, 8.5],
                ["Q1", 2024, "South", 3200000, 6.2],
                ["Q1", 2024, "East", 2800000, 12.1],
                ["Q1", 2024, "West", 3800000, 9.8],
                ["Q2", 2024, "North", 4800000, 6.7],
                ["Q2", 2024, "South", 3400000, 6.3],
                ["Q2", 2024, "East", 3100000, 10.7],
                ["Q2", 2024, "West", 4100000, 7.9],
                ["Q3", 2024, "North", 5200000, 8.3],
                ["Q3", 2024, "South", 3600000, 5.9],
                ["Q3", 2024, "East", 3300000, 6.5],
                ["Q3", 2024, "West", 4400000, 7.3],
            ]
        elif 'booking' in query_lower:
            columns = ["client_name", "booking_date", "amount", "product_line", "status"]
            data = [
                ["Acme Corp", "2024-01-15", 250000, "Cloud Services", "Closed Won"],
                ["TechStart Inc", "2024-02-20", 180000, "Data Analytics", "Closed Won"],
                ["Global Systems", "2024-03-10", 420000, "Enterprise Suite", "Closed Won"],
                ["InnovateTech", "2024-04-05", 95000, "Consulting", "Closed Won"],
                ["DataFlow LLC", "2024-05-12", 310000, "Cloud Services", "Closed Won"],
            ]
        elif 'expense' in query_lower:
            columns = ["category", "quarter", "amount", "budget", "variance_pct"]
            data = [
                ["Marketing", "Q3 2024", 850000, 900000, -5.6],
                ["R&D", "Q3 2024", 1200000, 1150000, 4.3],
                ["Sales", "Q3 2024", 650000, 700000, -7.1],
                ["Operations", "Q3 2024", 480000, 500000, -4.0],
                ["Admin", "Q3 2024", 220000, 250000, -12.0],
            ]
        elif 'margin' in query_lower or 'profit' in query_lower:
            columns = ["product_line", "quarter", "revenue", "cost", "margin_pct"]
            data = [
                ["Cloud Services", "Q3 2024", 5200000, 2600000, 50.0],
                ["Data Analytics", "Q3 2024", 3100000, 1705000, 45.0],
                ["Enterprise Suite", "Q3 2024", 4800000, 2160000, 55.0],
                ["Consulting", "Q3 2024", 2400000, 1680000, 30.0],
            ]
        elif 'client' in query_lower or 'customer' in query_lower:
            columns = ["client_id", "client_name", "industry", "total_revenue", "lifetime_value"]
            data = [
                [1001, "Acme Corporation", "Manufacturing", 1250000, 3500000],
                [1002, "TechStart Inc", "Technology", 890000, 2100000],
                [1003, "Global Systems", "Finance", 2100000, 5200000],
                [1004, "InnovateTech", "Healthcare", 650000, 1800000],
                [1005, "DataFlow LLC", "Retail", 1100000, 2800000],
            ]
        else:
            # Default data
            columns = ["id", "name", "value", "date"]
            data = [
                [1, "Item A", 100, "2024-01-01"],
                [2, "Item B", 200, "2024-02-01"],
                [3, "Item C", 150, "2024-03-01"],
            ]

        execution_time = (time.time() - start_time) * 1000

        return {
            "query": query,
            "columns": columns,
            "data": data,
            "row_count": len(data),
            "execution_time_ms": execution_time
        }

    async def validate_query(self, query: str) -> Tuple[bool, Optional[str]]:
        """
        Validate a SQL query for safety and correctness.

        Args:
            query: SQL query to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        query_upper = query.upper().strip()

        # Check for dangerous operations
        dangerous_patterns = [
            'DROP TABLE', 'DROP DATABASE', 'TRUNCATE',
            'DELETE FROM', 'UPDATE ', 'INSERT INTO',
            'ALTER TABLE', 'CREATE TABLE', 'GRANT',
            'REVOKE', 'EXEC ', 'EXECUTE '
        ]

        for pattern in dangerous_patterns:
            if pattern in query_upper:
                return False, f"Query contains forbidden operation: {pattern}"

        # Ensure it's a SELECT query
        if not query_upper.startswith('SELECT'):
            return False, "Only SELECT queries are allowed"

        # Check for SQL injection patterns
        injection_patterns = [
            '--', ';--', '/*', '*/', 'xp_',
            'UNION SELECT', 'OR 1=1', "OR '1'='1'"
        ]

        for pattern in injection_patterns:
            if pattern.upper() in query_upper:
                return False, f"Query contains suspicious pattern: {pattern}"

        return True, None

    def get_schema_info(self) -> Dict[str, Any]:
        """Get information about available tables and columns."""
        return {
            "tables": [
                {
                    "name": "REVENUE",
                    "columns": ["quarter", "year", "region", "product_line", "revenue", "growth_pct"]
                },
                {
                    "name": "BOOKINGS",
                    "columns": ["booking_id", "client_name", "booking_date", "amount", "product_line", "status"]
                },
                {
                    "name": "EXPENSES",
                    "columns": ["expense_id", "category", "quarter", "year", "amount", "budget"]
                },
                {
                    "name": "CLIENTS",
                    "columns": ["client_id", "client_name", "industry", "region", "total_revenue", "lifetime_value"]
                },
                {
                    "name": "MARGINS",
                    "columns": ["product_line", "quarter", "year", "revenue", "cost", "margin_pct"]
                }
            ]
        }

    def close(self) -> None:
        """Close the Snowflake connection."""
        if self._connection:
            try:
                self._connection.close()
                logger.info("Snowflake connection closed")
            except Exception as e:
                logger.error(f"Error closing Snowflake connection: {e}")
            finally:
                self._connection = None
