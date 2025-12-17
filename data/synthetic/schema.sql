-- ============================================================================
-- Sales Enablement AI - Complete Database Schema
-- ============================================================================
-- This file contains the complete DDL for all database tables.
-- Compatible with Snowflake and can be adapted for other databases.
-- ============================================================================

-- ============================================================================
-- REVENUE Table
-- Stores quarterly revenue data by region and product line
-- ============================================================================
CREATE TABLE IF NOT EXISTS REVENUE (
    revenue_id INTEGER PRIMARY KEY,
    quarter VARCHAR(5) NOT NULL,           -- Q1, Q2, Q3, Q4
    year INTEGER NOT NULL,                  -- 2023, 2024, etc.
    region VARCHAR(50) NOT NULL,            -- North, South, East, West, Central
    product_line VARCHAR(100) NOT NULL,     -- Cloud Services, Data Analytics, etc.
    revenue DECIMAL(18, 2) NOT NULL,        -- Revenue amount
    growth_pct DECIMAL(8, 2),               -- Growth percentage YoY
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- BOOKINGS Table
-- Stores sales booking/deal information
-- ============================================================================
CREATE TABLE IF NOT EXISTS BOOKINGS (
    booking_id INTEGER PRIMARY KEY,
    client_name VARCHAR(200) NOT NULL,
    booking_date DATE NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,
    product_line VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'Open',  -- Open, In Progress, Closed Won, Closed Lost
    sales_rep VARCHAR(100),
    region VARCHAR(50),
    deal_type VARCHAR(50),                  -- New Business, Expansion, Renewal, etc.
    contract_length_months INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- EXPENSES Table
-- Stores expense data by category
-- ============================================================================
CREATE TABLE IF NOT EXISTS EXPENSES (
    expense_id INTEGER PRIMARY KEY,
    category VARCHAR(100) NOT NULL,         -- Marketing, R&D, Sales, Operations, etc.
    quarter VARCHAR(5) NOT NULL,
    year INTEGER NOT NULL,
    amount DECIMAL(18, 2) NOT NULL,         -- Actual expense amount
    budget DECIMAL(18, 2),                  -- Budgeted amount
    department VARCHAR(100),
    description VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- CLIENTS Table
-- Master table for client information
-- ============================================================================
CREATE TABLE IF NOT EXISTS CLIENTS (
    client_id INTEGER PRIMARY KEY,
    client_name VARCHAR(200) NOT NULL UNIQUE,
    industry VARCHAR(100),                  -- Technology, Finance, Healthcare, etc.
    region VARCHAR(50),
    segment VARCHAR(50),                    -- Enterprise, Mid-Market, SMB
    total_revenue DECIMAL(18, 2) DEFAULT 0,
    lifetime_value DECIMAL(18, 2) DEFAULT 0,
    account_manager VARCHAR(100),
    contract_start_date DATE,
    contract_end_date DATE,
    status VARCHAR(50) DEFAULT 'Active',    -- Active, At Risk, Churned
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- MARGINS Table
-- Stores profit margin data by product line
-- ============================================================================
CREATE TABLE IF NOT EXISTS MARGINS (
    margin_id INTEGER PRIMARY KEY,
    product_line VARCHAR(100) NOT NULL,
    quarter VARCHAR(5) NOT NULL,
    year INTEGER NOT NULL,
    revenue DECIMAL(18, 2) NOT NULL,
    cost DECIMAL(18, 2) NOT NULL,
    margin_pct DECIMAL(8, 2),               -- Calculated margin percentage
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- PIPELINE Table
-- Stores sales pipeline opportunities
-- ============================================================================
CREATE TABLE IF NOT EXISTS PIPELINE (
    opportunity_id INTEGER PRIMARY KEY,
    opportunity_name VARCHAR(300) NOT NULL,
    client_name VARCHAR(200) NOT NULL,
    stage VARCHAR(50) NOT NULL,             -- Prospecting, Qualification, Proposal, etc.
    amount DECIMAL(18, 2) NOT NULL,
    probability_pct DECIMAL(5, 2),
    expected_close_date DATE,
    product_line VARCHAR(100),
    sales_rep VARCHAR(100),
    region VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- PRODUCTS Table
-- Product/Service catalog
-- ============================================================================
CREATE TABLE IF NOT EXISTS PRODUCTS (
    product_id INTEGER PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL UNIQUE,
    product_line VARCHAR(100) NOT NULL,
    description VARCHAR(1000),
    unit_price DECIMAL(18, 2),
    cost_basis DECIMAL(18, 2),
    margin_target_pct DECIMAL(5, 2),
    status VARCHAR(50) DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- Sample Queries
-- ============================================================================

-- Total revenue by quarter
-- SELECT quarter, year, SUM(revenue) as total_revenue
-- FROM REVENUE
-- GROUP BY quarter, year
-- ORDER BY year, quarter;

-- Top clients by booking value
-- SELECT client_name, SUM(amount) as total_bookings
-- FROM BOOKINGS
-- WHERE status = 'Closed Won'
-- GROUP BY client_name
-- ORDER BY total_bookings DESC
-- LIMIT 10;

-- Margin analysis by product line
-- SELECT product_line, AVG(margin_pct) as avg_margin
-- FROM MARGINS
-- GROUP BY product_line
-- ORDER BY avg_margin DESC;

-- Expense vs budget variance
-- SELECT category, quarter, year,
--        amount, budget,
--        (amount - budget) as variance,
--        ((amount - budget) / budget * 100) as variance_pct
-- FROM EXPENSES
-- ORDER BY year, quarter, category;
