#!/usr/bin/env python3
"""
Database Setup Script for Sales Enablement AI.

This script creates the necessary Snowflake tables for the application.
Can also be used with SQLite for local development.
"""
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


# Snowflake DDL statements
SNOWFLAKE_DDL = """
-- ============================================================================
-- Sales Enablement AI - Database Schema
-- ============================================================================

-- Create schema if not exists
CREATE SCHEMA IF NOT EXISTS SALES_ENABLEMENT;

USE SCHEMA SALES_ENABLEMENT;

-- ============================================================================
-- REVENUE Table
-- Stores quarterly revenue data by region and product line
-- ============================================================================
CREATE TABLE IF NOT EXISTS REVENUE (
    revenue_id INTEGER AUTOINCREMENT PRIMARY KEY,
    quarter VARCHAR(5) NOT NULL,
    year INTEGER NOT NULL,
    region VARCHAR(50) NOT NULL,
    product_line VARCHAR(100) NOT NULL,
    revenue DECIMAL(18, 2) NOT NULL,
    growth_pct DECIMAL(8, 2),
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_revenue_quarter_year ON REVENUE(quarter, year);
CREATE INDEX IF NOT EXISTS idx_revenue_region ON REVENUE(region);
CREATE INDEX IF NOT EXISTS idx_revenue_product_line ON REVENUE(product_line);

-- ============================================================================
-- BOOKINGS Table
-- Stores sales booking/deal information
-- ============================================================================
CREATE TABLE IF NOT EXISTS BOOKINGS (
    booking_id INTEGER AUTOINCREMENT PRIMARY KEY,
    client_name VARCHAR(200) NOT NULL,
    booking_date DATE NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    product_line VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'Open',
    sales_rep VARCHAR(100),
    region VARCHAR(50),
    deal_type VARCHAR(50),
    contract_length_months INTEGER,
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_bookings_date ON BOOKINGS(booking_date);
CREATE INDEX IF NOT EXISTS idx_bookings_client ON BOOKINGS(client_name);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON BOOKINGS(status);

-- ============================================================================
-- EXPENSES Table
-- Stores expense data by category
-- ============================================================================
CREATE TABLE IF NOT EXISTS EXPENSES (
    expense_id INTEGER AUTOINCREMENT PRIMARY KEY,
    category VARCHAR(100) NOT NULL,
    quarter VARCHAR(5) NOT NULL,
    year INTEGER NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    budget DECIMAL(18, 2),
    department VARCHAR(100),
    description VARCHAR(500),
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_expenses_quarter_year ON EXPENSES(quarter, year);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON EXPENSES(category);

-- ============================================================================
-- CLIENTS Table
-- Master table for client information
-- ============================================================================
CREATE TABLE IF NOT EXISTS CLIENTS (
    client_id INTEGER AUTOINCREMENT PRIMARY KEY,
    client_name VARCHAR(200) NOT NULL UNIQUE,
    industry VARCHAR(100),
    region VARCHAR(50),
    segment VARCHAR(50),
    total_revenue DECIMAL(18, 2) DEFAULT 0,
    lifetime_value DECIMAL(18, 2) DEFAULT 0,
    account_manager VARCHAR(100),
    contract_start_date DATE,
    contract_end_date DATE,
    status VARCHAR(50) DEFAULT 'Active',
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_clients_name ON CLIENTS(client_name);
CREATE INDEX IF NOT EXISTS idx_clients_industry ON CLIENTS(industry);
CREATE INDEX IF NOT EXISTS idx_clients_region ON CLIENTS(region);

-- ============================================================================
-- MARGINS Table
-- Stores profit margin data by product line
-- ============================================================================
CREATE TABLE IF NOT EXISTS MARGINS (
    margin_id INTEGER AUTOINCREMENT PRIMARY KEY,
    product_line VARCHAR(100) NOT NULL,
    quarter VARCHAR(5) NOT NULL,
    year INTEGER NOT NULL,
    revenue DECIMAL(18, 2) NOT NULL,
    cost DECIMAL(18, 2) NOT NULL,
    margin_pct DECIMAL(8, 2),
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_margins_quarter_year ON MARGINS(quarter, year);
CREATE INDEX IF NOT EXISTS idx_margins_product_line ON MARGINS(product_line);

-- ============================================================================
-- PIPELINE Table
-- Stores sales pipeline opportunities
-- ============================================================================
CREATE TABLE IF NOT EXISTS PIPELINE (
    opportunity_id INTEGER AUTOINCREMENT PRIMARY KEY,
    opportunity_name VARCHAR(300) NOT NULL,
    client_name VARCHAR(200) NOT NULL,
    stage VARCHAR(50) NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    probability_pct DECIMAL(5, 2),
    expected_close_date DATE,
    product_line VARCHAR(100),
    sales_rep VARCHAR(100),
    region VARCHAR(50),
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_pipeline_stage ON PIPELINE(stage);
CREATE INDEX IF NOT EXISTS idx_pipeline_client ON PIPELINE(client_name);
CREATE INDEX IF NOT EXISTS idx_pipeline_close_date ON PIPELINE(expected_close_date);

-- ============================================================================
-- PRODUCTS Table
-- Product/Service catalog
-- ============================================================================
CREATE TABLE IF NOT EXISTS PRODUCTS (
    product_id INTEGER AUTOINCREMENT PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL UNIQUE,
    product_line VARCHAR(100) NOT NULL,
    description VARCHAR(1000),
    unit_price DECIMAL(18, 2),
    cost_basis DECIMAL(18, 2),
    margin_target_pct DECIMAL(5, 2),
    status VARCHAR(50) DEFAULT 'Active',
    created_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    updated_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_products_line ON PRODUCTS(product_line);
CREATE INDEX IF NOT EXISTS idx_products_status ON PRODUCTS(status);

-- ============================================================================
-- Views for common queries
-- ============================================================================

-- Revenue Summary View
CREATE OR REPLACE VIEW VW_REVENUE_SUMMARY AS
SELECT
    year,
    quarter,
    region,
    product_line,
    SUM(revenue) as total_revenue,
    AVG(growth_pct) as avg_growth_pct
FROM REVENUE
GROUP BY year, quarter, region, product_line;

-- Client Value View
CREATE OR REPLACE VIEW VW_CLIENT_VALUE AS
SELECT
    c.client_name,
    c.industry,
    c.region,
    c.total_revenue,
    c.lifetime_value,
    COUNT(b.booking_id) as total_bookings,
    SUM(b.amount) as total_booking_value
FROM CLIENTS c
LEFT JOIN BOOKINGS b ON c.client_name = b.client_name
GROUP BY c.client_name, c.industry, c.region, c.total_revenue, c.lifetime_value;

-- Pipeline Summary View
CREATE OR REPLACE VIEW VW_PIPELINE_SUMMARY AS
SELECT
    stage,
    COUNT(*) as opportunity_count,
    SUM(amount) as total_value,
    AVG(probability_pct) as avg_probability,
    SUM(amount * probability_pct / 100) as weighted_value
FROM PIPELINE
GROUP BY stage;

COMMIT;
"""

# SQLite DDL for local development
SQLITE_DDL = """
-- SQLite Schema for local development

-- REVENUE Table
CREATE TABLE IF NOT EXISTS REVENUE (
    revenue_id INTEGER PRIMARY KEY AUTOINCREMENT,
    quarter TEXT NOT NULL,
    year INTEGER NOT NULL,
    region TEXT NOT NULL,
    product_line TEXT NOT NULL,
    revenue REAL NOT NULL,
    growth_pct REAL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- BOOKINGS Table
CREATE TABLE IF NOT EXISTS BOOKINGS (
    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT NOT NULL,
    booking_date TEXT NOT NULL,
    amount REAL NOT NULL,
    product_line TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open',
    sales_rep TEXT,
    region TEXT,
    deal_type TEXT,
    contract_length_months INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- EXPENSES Table
CREATE TABLE IF NOT EXISTS EXPENSES (
    expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    quarter TEXT NOT NULL,
    year INTEGER NOT NULL,
    amount REAL NOT NULL,
    budget REAL,
    department TEXT,
    description TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- CLIENTS Table
CREATE TABLE IF NOT EXISTS CLIENTS (
    client_id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT NOT NULL UNIQUE,
    industry TEXT,
    region TEXT,
    segment TEXT,
    total_revenue REAL DEFAULT 0,
    lifetime_value REAL DEFAULT 0,
    account_manager TEXT,
    contract_start_date TEXT,
    contract_end_date TEXT,
    status TEXT DEFAULT 'Active',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- MARGINS Table
CREATE TABLE IF NOT EXISTS MARGINS (
    margin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_line TEXT NOT NULL,
    quarter TEXT NOT NULL,
    year INTEGER NOT NULL,
    revenue REAL NOT NULL,
    cost REAL NOT NULL,
    margin_pct REAL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- PIPELINE Table
CREATE TABLE IF NOT EXISTS PIPELINE (
    opportunity_id INTEGER PRIMARY KEY AUTOINCREMENT,
    opportunity_name TEXT NOT NULL,
    client_name TEXT NOT NULL,
    stage TEXT NOT NULL,
    amount REAL NOT NULL,
    probability_pct REAL,
    expected_close_date TEXT,
    product_line TEXT,
    sales_rep TEXT,
    region TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- PRODUCTS Table
CREATE TABLE IF NOT EXISTS PRODUCTS (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name TEXT NOT NULL UNIQUE,
    product_line TEXT NOT NULL,
    description TEXT,
    unit_price REAL,
    cost_basis REAL,
    margin_target_pct REAL,
    status TEXT DEFAULT 'Active',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def setup_snowflake():
    """Setup Snowflake database."""
    try:
        import snowflake.connector

        conn = snowflake.connector.connect(
            account=os.getenv('SNOWFLAKE_ACCOUNT'),
            user=os.getenv('SNOWFLAKE_USER'),
            password=os.getenv('SNOWFLAKE_PASSWORD'),
            warehouse=os.getenv('SNOWFLAKE_WAREHOUSE', 'COMPUTE_WH'),
            database=os.getenv('SNOWFLAKE_DATABASE', 'SALES_ENABLEMENT'),
            role=os.getenv('SNOWFLAKE_ROLE')
        )

        cursor = conn.cursor()

        # Execute DDL statements
        for statement in SNOWFLAKE_DDL.split(';'):
            statement = statement.strip()
            if statement and not statement.startswith('--'):
                try:
                    cursor.execute(statement)
                    print(f"Executed: {statement[:50]}...")
                except Exception as e:
                    print(f"Warning: {e}")

        cursor.close()
        conn.close()
        print("Snowflake setup complete!")

    except ImportError:
        print("snowflake-connector-python not installed. Skipping Snowflake setup.")
    except Exception as e:
        print(f"Snowflake setup failed: {e}")


def setup_sqlite(db_path: str = None):
    """Setup SQLite database for local development."""
    import sqlite3

    if db_path is None:
        db_path = project_root / 'data' / 'sales_enablement.db'

    # Create data directory if it doesn't exist
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    # Execute DDL statements
    for statement in SQLITE_DDL.split(';'):
        statement = statement.strip()
        if statement and not statement.startswith('--'):
            try:
                cursor.execute(statement)
            except Exception as e:
                print(f"Warning: {e}")

    conn.commit()
    cursor.close()
    conn.close()
    print(f"SQLite database created at: {db_path}")


def main():
    """Main setup function."""
    import argparse

    parser = argparse.ArgumentParser(description="Setup database for Sales Enablement AI")
    parser.add_argument('--db', choices=['snowflake', 'sqlite', 'both'], default='sqlite',
                        help='Database to setup (default: sqlite)')
    parser.add_argument('--sqlite-path', type=str, help='Path for SQLite database')

    args = parser.parse_args()

    if args.db in ['sqlite', 'both']:
        setup_sqlite(Path(args.sqlite_path) if args.sqlite_path else None)

    if args.db in ['snowflake', 'both']:
        setup_snowflake()

    print("Database setup complete!")


if __name__ == "__main__":
    main()
