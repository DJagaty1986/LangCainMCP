"""
Formatting utilities for displaying data.
"""
from typing import Any, List, Dict, Optional
import pandas as pd


def format_currency(value: float, decimals: int = 2) -> str:
    """Format a number as currency."""
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.{decimals}f}B"
    elif value >= 1_000_000:
        return f"${value / 1_000_000:.{decimals}f}M"
    elif value >= 1_000:
        return f"${value / 1_000:.{decimals}f}K"
    else:
        return f"${value:,.{decimals}f}"


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a number as percentage."""
    return f"{value:.{decimals}f}%"


def format_number(value: float, decimals: int = 0) -> str:
    """Format a number with thousands separators."""
    return f"{value:,.{decimals}f}"


def format_delta(value: float, is_currency: bool = False) -> str:
    """Format a delta value with +/- sign."""
    sign = "+" if value >= 0 else ""
    if is_currency:
        return f"{sign}{format_currency(value)}"
    return f"{sign}{format_percentage(value)}"


def format_sql_result_for_display(result: Dict[str, Any]) -> pd.DataFrame:
    """Convert SQL result to formatted DataFrame."""
    if not result or not result.get("columns") or not result.get("data"):
        return pd.DataFrame()

    df = pd.DataFrame(result["data"], columns=result["columns"])

    # Format numeric columns
    for col in df.columns:
        col_lower = col.lower()
        if df[col].dtype in ['int64', 'float64']:
            if any(term in col_lower for term in ['revenue', 'amount', 'cost', 'budget', 'value']):
                df[col] = df[col].apply(format_currency)
            elif any(term in col_lower for term in ['pct', 'percent', 'rate', 'growth', 'margin']):
                df[col] = df[col].apply(format_percentage)
            elif df[col].max() > 1000:
                df[col] = df[col].apply(lambda x: format_number(x, 0))

    return df


def format_document_result(doc: Dict[str, Any]) -> Dict[str, str]:
    """Format a document result for display."""
    return {
        "Name": doc.get("document_name", "Unknown"),
        "Type": doc.get("document_type", "Document"),
        "Relevance": format_percentage(doc.get("relevance_score", 0) * 100),
        "Content": doc.get("content", "")[:200] + "..."
    }


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def format_timestamp(timestamp: str) -> str:
    """Format an ISO timestamp for display."""
    from datetime import datetime
    try:
        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return timestamp


def create_markdown_table(data: List[Dict[str, Any]], columns: Optional[List[str]] = None) -> str:
    """Create a markdown table from data."""
    if not data:
        return ""

    cols = columns or list(data[0].keys())

    # Header
    header = "| " + " | ".join(cols) + " |"
    separator = "| " + " | ".join(["---"] * len(cols)) + " |"

    # Rows
    rows = []
    for item in data:
        row_values = [str(item.get(col, "")) for col in cols]
        rows.append("| " + " | ".join(row_values) + " |")

    return "\n".join([header, separator] + rows)
