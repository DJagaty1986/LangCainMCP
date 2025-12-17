#!/usr/bin/env python3
"""
Synthetic Data Seeding Script for Sales Enablement AI.

This script populates the database with realistic synthetic data
for demonstration and testing purposes.
"""
import os
import sys
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


# Configuration
REGIONS = ["North", "South", "East", "West", "Central"]
PRODUCT_LINES = ["Cloud Services", "Data Analytics", "Enterprise Suite", "Consulting", "Managed Services"]
INDUSTRIES = ["Technology", "Finance", "Healthcare", "Manufacturing", "Retail", "Energy", "Media"]
EXPENSE_CATEGORIES = ["Marketing", "R&D", "Sales", "Operations", "Admin", "IT", "HR"]
DEAL_STAGES = ["Prospecting", "Qualification", "Proposal", "Negotiation", "Closed Won", "Closed Lost"]
DEAL_TYPES = ["New Business", "Expansion", "Renewal", "Cross-sell", "Up-sell"]

# Client names (realistic company names)
CLIENT_NAMES = [
    "Acme Corporation", "TechStart Inc", "Global Systems Ltd", "InnovateTech",
    "DataFlow LLC", "CloudNine Solutions", "Enterprise Dynamics", "Digital Ventures",
    "Synergy Partners", "NextGen Technologies", "Alpha Industries", "Omega Corp",
    "Summit Financial", "Horizon Healthcare", "Velocity Retail", "Quantum Energy",
    "Atlas Manufacturing", "Pinnacle Media", "Fusion Labs", "Catalyst Group",
    "Premier Solutions", "Apex Consulting", "Sterling Industries", "Vanguard Tech",
    "Momentum Partners", "Precision Systems", "Elevate Corp", "Nexus Enterprises",
    "Paradigm Shift Inc", "Titan Holdings"
]

SALES_REPS = [
    "John Smith", "Sarah Johnson", "Michael Chen", "Emily Davis", "David Wilson",
    "Jennifer Brown", "Robert Taylor", "Lisa Anderson", "James Martinez", "Amanda White"
]


def generate_revenue_data() -> List[Dict[str, Any]]:
    """Generate quarterly revenue data."""
    data = []
    base_revenue = 1000000

    for year in [2023, 2024]:
        for quarter in ["Q1", "Q2", "Q3", "Q4"]:
            for region in REGIONS:
                for product_line in PRODUCT_LINES:
                    # Add some variation
                    revenue = base_revenue * random.uniform(0.5, 2.0)

                    # Seasonal adjustment
                    if quarter == "Q4":
                        revenue *= 1.2  # Q4 typically higher
                    elif quarter == "Q1":
                        revenue *= 0.9  # Q1 typically lower

                    # Product line variation
                    if product_line == "Cloud Services":
                        revenue *= 1.3
                    elif product_line == "Consulting":
                        revenue *= 0.7

                    # Region variation
                    if region == "North":
                        revenue *= 1.15
                    elif region == "Central":
                        revenue *= 0.85

                    # Growth percentage
                    growth_pct = random.uniform(-5, 20)
                    if year == 2024:
                        growth_pct += 3  # Trending up in 2024

                    data.append({
                        "quarter": quarter,
                        "year": year,
                        "region": region,
                        "product_line": product_line,
                        "revenue": round(revenue, 2),
                        "growth_pct": round(growth_pct, 2)
                    })

    return data


def generate_bookings_data() -> List[Dict[str, Any]]:
    """Generate booking/deal data."""
    data = []
    start_date = datetime(2023, 1, 1)
    end_date = datetime(2024, 12, 31)

    for _ in range(200):
        booking_date = start_date + timedelta(days=random.randint(0, (end_date - start_date).days))
        amount = random.uniform(50000, 500000)

        # Some large deals
        if random.random() < 0.1:
            amount *= 3

        data.append({
            "client_name": random.choice(CLIENT_NAMES),
            "booking_date": booking_date.strftime("%Y-%m-%d"),
            "amount": round(amount, 2),
            "product_line": random.choice(PRODUCT_LINES),
            "status": random.choice(["Closed Won", "Closed Won", "Closed Won", "In Progress"]),
            "sales_rep": random.choice(SALES_REPS),
            "region": random.choice(REGIONS),
            "deal_type": random.choice(DEAL_TYPES),
            "contract_length_months": random.choice([12, 24, 36, 12, 12])
        })

    return data


def generate_expenses_data() -> List[Dict[str, Any]]:
    """Generate expense data."""
    data = []
    base_budget = 500000

    for year in [2023, 2024]:
        for quarter in ["Q1", "Q2", "Q3", "Q4"]:
            for category in EXPENSE_CATEGORIES:
                budget = base_budget * random.uniform(0.3, 1.5)

                # Category-specific budgets
                if category == "R&D":
                    budget *= 2
                elif category == "Marketing":
                    budget *= 1.5
                elif category == "Admin":
                    budget *= 0.5

                # Actual spend with some variance
                variance = random.uniform(-0.15, 0.1)
                amount = budget * (1 + variance)

                data.append({
                    "category": category,
                    "quarter": quarter,
                    "year": year,
                    "amount": round(amount, 2),
                    "budget": round(budget, 2),
                    "department": category,
                    "description": f"{category} expenses for {quarter} {year}"
                })

    return data


def generate_clients_data() -> List[Dict[str, Any]]:
    """Generate client master data."""
    data = []

    for i, client_name in enumerate(CLIENT_NAMES):
        total_revenue = random.uniform(500000, 5000000)
        lifetime_value = total_revenue * random.uniform(2, 5)

        data.append({
            "client_name": client_name,
            "industry": random.choice(INDUSTRIES),
            "region": random.choice(REGIONS),
            "segment": random.choice(["Enterprise", "Mid-Market", "SMB"]),
            "total_revenue": round(total_revenue, 2),
            "lifetime_value": round(lifetime_value, 2),
            "account_manager": random.choice(SALES_REPS),
            "contract_start_date": (datetime.now() - timedelta(days=random.randint(90, 1000))).strftime("%Y-%m-%d"),
            "contract_end_date": (datetime.now() + timedelta(days=random.randint(90, 730))).strftime("%Y-%m-%d"),
            "status": random.choice(["Active", "Active", "Active", "At Risk", "Churned"])
        })

    return data


def generate_margins_data() -> List[Dict[str, Any]]:
    """Generate margin data by product line."""
    data = []

    margin_targets = {
        "Cloud Services": 0.50,
        "Data Analytics": 0.45,
        "Enterprise Suite": 0.55,
        "Consulting": 0.30,
        "Managed Services": 0.40
    }

    for year in [2023, 2024]:
        for quarter in ["Q1", "Q2", "Q3", "Q4"]:
            for product_line in PRODUCT_LINES:
                target = margin_targets.get(product_line, 0.40)
                revenue = random.uniform(2000000, 6000000)

                # Cost based on target margin with some variance
                actual_margin = target + random.uniform(-0.08, 0.08)
                cost = revenue * (1 - actual_margin)

                data.append({
                    "product_line": product_line,
                    "quarter": quarter,
                    "year": year,
                    "revenue": round(revenue, 2),
                    "cost": round(cost, 2),
                    "margin_pct": round(actual_margin * 100, 2)
                })

    return data


def generate_pipeline_data() -> List[Dict[str, Any]]:
    """Generate pipeline/opportunity data."""
    data = []

    for _ in range(100):
        stage = random.choice(DEAL_STAGES)
        amount = random.uniform(50000, 1000000)

        # Probability based on stage
        probability_map = {
            "Prospecting": 10,
            "Qualification": 25,
            "Proposal": 50,
            "Negotiation": 75,
            "Closed Won": 100,
            "Closed Lost": 0
        }

        probability = probability_map.get(stage, 50) + random.uniform(-10, 10)
        probability = max(0, min(100, probability))

        close_days = {
            "Prospecting": 90,
            "Qualification": 60,
            "Proposal": 45,
            "Negotiation": 21,
            "Closed Won": 0,
            "Closed Lost": 0
        }

        expected_close = datetime.now() + timedelta(days=close_days.get(stage, 30) + random.randint(-15, 30))

        data.append({
            "opportunity_name": f"{random.choice(['Expansion', 'New', 'Renewal', 'Upgrade'])} - {random.choice(CLIENT_NAMES)[:20]}",
            "client_name": random.choice(CLIENT_NAMES),
            "stage": stage,
            "amount": round(amount, 2),
            "probability_pct": round(probability, 2),
            "expected_close_date": expected_close.strftime("%Y-%m-%d"),
            "product_line": random.choice(PRODUCT_LINES),
            "sales_rep": random.choice(SALES_REPS),
            "region": random.choice(REGIONS)
        })

    return data


def generate_products_data() -> List[Dict[str, Any]]:
    """Generate product catalog data."""
    products = [
        ("Cloud Migration Suite", "Cloud Services", 50000, 25000, 50),
        ("Cloud Hosting - Basic", "Cloud Services", 5000, 2000, 60),
        ("Cloud Hosting - Enterprise", "Cloud Services", 25000, 10000, 60),
        ("Data Analytics Platform", "Data Analytics", 75000, 37500, 50),
        ("BI Dashboard Pro", "Data Analytics", 15000, 6000, 60),
        ("ML/AI Toolkit", "Data Analytics", 100000, 50000, 50),
        ("Enterprise ERP Suite", "Enterprise Suite", 200000, 80000, 60),
        ("CRM Platform", "Enterprise Suite", 50000, 20000, 60),
        ("HR Management System", "Enterprise Suite", 35000, 14000, 60),
        ("Strategy Consulting", "Consulting", 25000, 17500, 30),
        ("Implementation Services", "Consulting", 15000, 10500, 30),
        ("Training & Enablement", "Consulting", 10000, 7000, 30),
        ("24/7 Support - Basic", "Managed Services", 2500, 1500, 40),
        ("24/7 Support - Premium", "Managed Services", 10000, 5000, 50),
        ("Managed Infrastructure", "Managed Services", 20000, 12000, 40)
    ]

    return [
        {
            "product_name": name,
            "product_line": line,
            "description": f"Enterprise-grade {name.lower()} solution for modern businesses.",
            "unit_price": price,
            "cost_basis": cost,
            "margin_target_pct": margin,
            "status": "Active"
        }
        for name, line, price, cost, margin in products
    ]


def save_to_csv(data: List[Dict[str, Any]], filename: str):
    """Save data to CSV file."""
    import csv

    if not data:
        return

    output_dir = project_root / 'data' / 'synthetic'
    output_dir.mkdir(parents=True, exist_ok=True)

    filepath = output_dir / filename

    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

    print(f"Saved {len(data)} records to {filepath}")


def seed_sqlite(db_path: Path = None):
    """Seed SQLite database with synthetic data."""
    import sqlite3

    if db_path is None:
        db_path = project_root / 'data' / 'sales_enablement.db'

    if not db_path.exists():
        print(f"Database not found at {db_path}. Run setup_db.py first.")
        return

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    # Generate and insert data
    datasets = [
        ("REVENUE", generate_revenue_data()),
        ("BOOKINGS", generate_bookings_data()),
        ("EXPENSES", generate_expenses_data()),
        ("CLIENTS", generate_clients_data()),
        ("MARGINS", generate_margins_data()),
        ("PIPELINE", generate_pipeline_data()),
        ("PRODUCTS", generate_products_data())
    ]

    for table_name, data in datasets:
        if not data:
            continue

        # Clear existing data
        cursor.execute(f"DELETE FROM {table_name}")

        # Insert new data
        columns = list(data[0].keys())
        placeholders = ", ".join(["?" for _ in columns])
        column_names = ", ".join(columns)

        for row in data:
            values = [row[col] for col in columns]
            cursor.execute(
                f"INSERT INTO {table_name} ({column_names}) VALUES ({placeholders})",
                values
            )

        print(f"Inserted {len(data)} records into {table_name}")

    conn.commit()
    cursor.close()
    conn.close()
    print("SQLite seeding complete!")


def main():
    """Main seeding function."""
    import argparse

    parser = argparse.ArgumentParser(description="Seed database with synthetic data")
    parser.add_argument('--format', choices=['sqlite', 'csv', 'both'], default='both',
                        help='Output format (default: both)')
    parser.add_argument('--sqlite-path', type=str, help='Path for SQLite database')

    args = parser.parse_args()

    # Generate data
    print("Generating synthetic data...")

    if args.format in ['csv', 'both']:
        save_to_csv(generate_revenue_data(), 'revenue.csv')
        save_to_csv(generate_bookings_data(), 'bookings.csv')
        save_to_csv(generate_expenses_data(), 'expenses.csv')
        save_to_csv(generate_clients_data(), 'clients.csv')
        save_to_csv(generate_margins_data(), 'margins.csv')
        save_to_csv(generate_pipeline_data(), 'pipeline.csv')
        save_to_csv(generate_products_data(), 'products.csv')

    if args.format in ['sqlite', 'both']:
        seed_sqlite(Path(args.sqlite_path) if args.sqlite_path else None)

    print("Data seeding complete!")


if __name__ == "__main__":
    main()
