"""
Snowflake Configuration and Connection Management.

This module provides utilities for managing Snowflake connections
and configuration in a secure manner.
"""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class SnowflakeConfig:
    """Snowflake connection configuration."""

    account: str
    user: str
    password: str
    warehouse: str = "COMPUTE_WH"
    database: str = "SALES_ENABLEMENT"
    schema: str = "PUBLIC"
    role: Optional[str] = None

    @classmethod
    def from_env(cls) -> "SnowflakeConfig":
        """Create configuration from environment variables."""
        return cls(
            account=os.getenv("SNOWFLAKE_ACCOUNT", ""),
            user=os.getenv("SNOWFLAKE_USER", ""),
            password=os.getenv("SNOWFLAKE_PASSWORD", ""),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
            database=os.getenv("SNOWFLAKE_DATABASE", "SALES_ENABLEMENT"),
            schema=os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC"),
            role=os.getenv("SNOWFLAKE_ROLE"),
        )

    def is_valid(self) -> bool:
        """Check if configuration has required fields."""
        return bool(self.account and self.user and self.password)

    def get_connection_params(self) -> dict:
        """Get connection parameters for snowflake.connector."""
        params = {
            "account": self.account,
            "user": self.user,
            "password": self.password,
            "warehouse": self.warehouse,
            "database": self.database,
            "schema": self.schema,
        }
        if self.role:
            params["role"] = self.role
        return params

    def get_sqlalchemy_url(self) -> str:
        """Get SQLAlchemy connection URL."""
        return (
            f"snowflake://{self.user}:{self.password}@{self.account}/"
            f"{self.database}/{self.schema}?warehouse={self.warehouse}"
        )


# Example usage in production:
"""
# In your application:
from infra.snowflake_config import SnowflakeConfig

config = SnowflakeConfig.from_env()
if config.is_valid():
    # Use snowflake.connector
    import snowflake.connector
    conn = snowflake.connector.connect(**config.get_connection_params())

    # Or use SQLAlchemy
    from sqlalchemy import create_engine
    engine = create_engine(config.get_sqlalchemy_url())
"""
