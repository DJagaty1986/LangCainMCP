"""
Chart components for data visualization.
"""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import Dict, Any, List, Optional


def create_bar_chart(
    data: pd.DataFrame,
    x: str,
    y: str,
    title: str = "Bar Chart",
    color: Optional[str] = None,
    orientation: str = "v"
) -> go.Figure:
    """Create a bar chart."""
    fig = px.bar(
        data,
        x=x if orientation == "v" else y,
        y=y if orientation == "v" else x,
        color=color,
        title=title,
        orientation="v" if orientation == "v" else "h"
    )
    fig.update_layout(
        xaxis_title=x if orientation == "v" else y,
        yaxis_title=y if orientation == "v" else x,
        showlegend=color is not None
    )
    return fig


def create_line_chart(
    data: pd.DataFrame,
    x: str,
    y: str,
    title: str = "Line Chart",
    color: Optional[str] = None
) -> go.Figure:
    """Create a line chart."""
    fig = px.line(
        data,
        x=x,
        y=y,
        color=color,
        title=title,
        markers=True
    )
    fig.update_layout(
        xaxis_title=x,
        yaxis_title=y,
        showlegend=color is not None
    )
    return fig


def create_pie_chart(
    data: pd.DataFrame,
    names: str,
    values: str,
    title: str = "Pie Chart"
) -> go.Figure:
    """Create a pie chart."""
    fig = px.pie(
        data,
        names=names,
        values=values,
        title=title,
        hole=0.3  # Donut chart style
    )
    fig.update_traces(textposition='inside', textinfo='percent+label')
    return fig


def create_kpi_card(
    value: Any,
    label: str,
    delta: Optional[Any] = None,
    delta_color: str = "normal"
) -> Dict[str, Any]:
    """Create KPI card data for st.metric."""
    return {
        "value": value,
        "label": label,
        "delta": delta,
        "delta_color": delta_color
    }


def create_table_chart(
    data: pd.DataFrame,
    title: str = "Data Table"
) -> go.Figure:
    """Create a table visualization."""
    fig = go.Figure(data=[go.Table(
        header=dict(
            values=list(data.columns),
            fill_color='#1f77b4',
            font=dict(color='white', size=12),
            align='left'
        ),
        cells=dict(
            values=[data[col] for col in data.columns],
            fill_color='#f8f9fa',
            align='left'
        )
    )])
    fig.update_layout(title=title)
    return fig


def create_trend_chart(
    data: pd.DataFrame,
    time_col: str,
    value_cols: List[str],
    title: str = "Trend Analysis"
) -> go.Figure:
    """Create a multi-line trend chart."""
    fig = go.Figure()

    for col in value_cols:
        fig.add_trace(go.Scatter(
            x=data[time_col],
            y=data[col],
            mode='lines+markers',
            name=col
        ))

    fig.update_layout(
        title=title,
        xaxis_title=time_col,
        yaxis_title="Value",
        showlegend=True
    )
    return fig


def create_comparison_chart(
    data: pd.DataFrame,
    category_col: str,
    value_cols: List[str],
    title: str = "Comparison"
) -> go.Figure:
    """Create a grouped bar chart for comparisons."""
    fig = go.Figure()

    for col in value_cols:
        fig.add_trace(go.Bar(
            name=col,
            x=data[category_col],
            y=data[col]
        ))

    fig.update_layout(
        title=title,
        barmode='group',
        xaxis_title=category_col,
        yaxis_title="Value"
    )
    return fig


def auto_select_chart(
    data: pd.DataFrame,
    query: str = ""
) -> Optional[go.Figure]:
    """Automatically select and create appropriate chart based on data."""
    if data.empty:
        return None

    query_lower = query.lower()
    numeric_cols = data.select_dtypes(include=['number']).columns.tolist()
    categorical_cols = data.select_dtypes(include=['object']).columns.tolist()

    if not numeric_cols:
        return None

    # Trend/time series
    if any(term in query_lower for term in ['trend', 'time', 'monthly', 'quarterly', 'yearly']):
        if categorical_cols and numeric_cols:
            return create_line_chart(data, categorical_cols[0], numeric_cols[0], "Trend Analysis")

    # Comparison
    if any(term in query_lower for term in ['compare', 'comparison', 'versus', 'vs']):
        if categorical_cols and len(numeric_cols) >= 2:
            return create_comparison_chart(data, categorical_cols[0], numeric_cols[:2], "Comparison")
        elif categorical_cols and numeric_cols:
            return create_bar_chart(data, categorical_cols[0], numeric_cols[0], "Comparison")

    # Distribution/proportion
    if any(term in query_lower for term in ['distribution', 'proportion', 'percentage', 'share']):
        if categorical_cols and numeric_cols and len(data) <= 10:
            return create_pie_chart(data, categorical_cols[0], numeric_cols[0], "Distribution")

    # Default: bar chart for categorical + numeric
    if categorical_cols and numeric_cols:
        return create_bar_chart(data.head(10), categorical_cols[0], numeric_cols[0], "Analysis Results")

    return None
