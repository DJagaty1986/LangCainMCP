"""
Sales Enablement AI - Streamlit Frontend Application

This is the main entry point for the Streamlit application that provides
a user interface for the Sales Enablement AI system.
"""
import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, Any, List, Optional
import os

# Page configuration
st.set_page_config(
    page_title="Sales Enablement AI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    .insight-box {
        background-color: #e8f4ea;
        border-left: 4px solid #28a745;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 0 5px 5px 0;
    }
    .recommendation-box {
        background-color: #fff3cd;
        border-left: 4px solid #ffc107;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 0 5px 5px 0;
    }
    .sql-box {
        background-color: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 5px;
        padding: 1rem;
        font-family: monospace;
        font-size: 0.9rem;
    }
    .stButton>button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def init_session_state():
    """Initialize session state variables."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    if "query_history" not in st.session_state:
        st.session_state.query_history = []


def make_api_request(endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Make API request to the backend."""
    try:
        response = requests.post(
            f"{API_BASE_URL}{endpoint}",
            json=data,
            timeout=120
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "error": "Unable to connect to the backend server. Please ensure the server is running."
        }
    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error": "Request timed out. Please try again."
        }
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": f"Request failed: {str(e)}"
        }


def render_sidebar():
    """Render the sidebar with navigation and settings."""
    with st.sidebar:
        st.markdown("## 🎯 Sales Enablement AI")
        st.markdown("---")

        # Navigation
        st.markdown("### Navigation")
        page = st.radio(
            "Select Page",
            ["💬 Chat", "📊 Dashboard", "📄 Documents", "⚙️ Settings"],
            label_visibility="collapsed"
        )

        st.markdown("---")

        # Quick Actions
        st.markdown("### Quick Actions")
        if st.button("🔄 Clear Chat"):
            st.session_state.messages = []
            st.rerun()

        if st.button("📥 Export Chat"):
            export_chat_history()

        st.markdown("---")

        # Sample Queries
        st.markdown("### Sample Queries")
        sample_queries = [
            "What was the total revenue for Q3 2024?",
            "Show me top 5 clients by booking value",
            "Find proposals about cloud migration",
            "Compare margins across product lines",
            "What are our data analytics services?"
        ]

        for query in sample_queries:
            if st.button(query, key=f"sample_{query[:20]}"):
                st.session_state.pending_query = query
                st.rerun()

        st.markdown("---")

        # System Status
        st.markdown("### System Status")
        try:
            health = requests.get(f"{API_BASE_URL}/health", timeout=5)
            if health.status_code == 200:
                st.success("✅ Backend Online")
            else:
                st.warning("⚠️ Backend Issues")
        except:
            st.error("❌ Backend Offline")

        return page


def render_chat_interface():
    """Render the main chat interface."""
    st.markdown('<p class="main-header">💬 Sales Enablement AI Assistant</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Ask questions about revenue, bookings, proposals, and more</p>', unsafe_allow_html=True)

    # Chat container
    chat_container = st.container()

    with chat_container:
        # Display message history
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

                # Display additional data if present
                if "data" in message and message["data"]:
                    render_response_data(message["data"])

    # Chat input
    if "pending_query" in st.session_state:
        query = st.session_state.pending_query
        del st.session_state.pending_query
        process_query(query)

    if prompt := st.chat_input("Ask about sales data, documents, or insights..."):
        process_query(prompt)


def process_query(query: str):
    """Process a user query and display results."""
    # Add user message
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    # Show processing indicator
    with st.chat_message("assistant"):
        with st.spinner("Analyzing your request..."):
            # Make API request
            response = make_api_request(
                "/api/v1/query",
                {
                    "query": query,
                    "session_id": st.session_state.session_id
                }
            )

            if response.get("success"):
                # Format and display response
                content = response.get("response", "No response generated.")
                st.markdown(content)

                # Store message with data
                message_data = {
                    "sql_queries": response.get("sql_queries"),
                    "sql_results": response.get("sql_results"),
                    "document_results": response.get("document_results"),
                    "visualizations": response.get("visualizations"),
                    "insights": response.get("insights"),
                    "recommendations": response.get("recommendations")
                }

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": content,
                    "data": message_data
                })

                # Render additional data
                render_response_data(message_data)

                # Add to query history
                st.session_state.query_history.append({
                    "query": query,
                    "timestamp": datetime.now().isoformat(),
                    "type": response.get("query_type", "unknown")
                })

            elif "error" in response:
                error_msg = response.get("error", "An error occurred")
                st.error(f"⚠️ {error_msg}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"I encountered an issue: {error_msg}"
                })
            else:
                detail = response.get("detail", "Unable to process your request")
                st.warning(detail)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": detail
                })


def render_response_data(data: Dict[str, Any]):
    """Render additional response data like tables, charts, and insights."""
    if not data:
        return

    # SQL Queries
    if data.get("sql_queries"):
        with st.expander("🔍 SQL Queries Executed", expanded=False):
            for i, query in enumerate(data["sql_queries"]):
                st.markdown(f"**Query {i+1}:**")
                st.code(query, language="sql")

    # SQL Results as Tables
    if data.get("sql_results"):
        for i, result in enumerate(data["sql_results"]):
            if result.get("data") and result.get("columns"):
                with st.expander(f"📊 Data Results {i+1}", expanded=True):
                    df = pd.DataFrame(result["data"], columns=result["columns"])
                    st.dataframe(df, use_container_width=True)

                    # Generate visualization if applicable
                    if len(df) > 1 and len(df.columns) >= 2:
                        render_auto_visualization(df, result.get("query", ""))

    # Document Results
    if data.get("document_results"):
        with st.expander("📄 Document References", expanded=True):
            for doc in data["document_results"]:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.markdown(f"**{doc.get('document_name', 'Unknown')}** ({doc.get('document_type', 'Document')})")
                    st.markdown(doc.get("content", "")[:300] + "...")
                with col2:
                    score = doc.get("relevance_score", 0)
                    st.metric("Relevance", f"{score:.0%}")

    # Insights
    if data.get("insights"):
        st.markdown("### 💡 Key Insights")
        for insight in data["insights"]:
            st.markdown(f'<div class="insight-box">• {insight}</div>', unsafe_allow_html=True)

    # Recommendations
    if data.get("recommendations"):
        st.markdown("### 📋 Recommendations")
        for rec in data["recommendations"]:
            st.markdown(f'<div class="recommendation-box">• {rec}</div>', unsafe_allow_html=True)


def render_auto_visualization(df: pd.DataFrame, query: str = ""):
    """Automatically generate appropriate visualization for data."""
    query_lower = query.lower()
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    categorical_cols = df.select_dtypes(include=['object']).columns.tolist()

    if not numeric_cols:
        return

    # Determine chart type based on data and query
    if any(term in query_lower for term in ['trend', 'over time', 'monthly', 'quarterly']):
        # Line chart for trends
        if categorical_cols and numeric_cols:
            fig = px.line(df, x=categorical_cols[0], y=numeric_cols[0], title="Trend Analysis")
            st.plotly_chart(fig, use_container_width=True)

    elif any(term in query_lower for term in ['by region', 'by product', 'compare', 'comparison']):
        # Bar chart for comparisons
        if categorical_cols and numeric_cols:
            fig = px.bar(df, x=categorical_cols[0], y=numeric_cols[0], title="Comparison Analysis")
            st.plotly_chart(fig, use_container_width=True)

    elif len(df) <= 10 and len(numeric_cols) == 1:
        # Pie chart for small categorical data
        if categorical_cols:
            fig = px.pie(df, names=categorical_cols[0], values=numeric_cols[0], title="Distribution")
            st.plotly_chart(fig, use_container_width=True)

    else:
        # Default bar chart
        if categorical_cols and numeric_cols:
            fig = px.bar(df.head(10), x=categorical_cols[0], y=numeric_cols[0])
            st.plotly_chart(fig, use_container_width=True)


def render_dashboard():
    """Render the dashboard page with analytics and metrics."""
    st.markdown('<p class="main-header">📊 Analytics Dashboard</p>', unsafe_allow_html=True)

    # Key Metrics Row
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Queries", len(st.session_state.query_history), delta="Today")
    with col2:
        sql_queries = len([q for q in st.session_state.query_history if q.get("type") == "sql"])
        st.metric("SQL Queries", sql_queries)
    with col3:
        doc_queries = len([q for q in st.session_state.query_history if q.get("type") == "document"])
        st.metric("Document Searches", doc_queries)
    with col4:
        st.metric("Active Session", st.session_state.session_id[:12] + "...")

    st.markdown("---")

    # Query History
    if st.session_state.query_history:
        st.markdown("### 📜 Recent Query History")
        history_df = pd.DataFrame(st.session_state.query_history)
        st.dataframe(history_df, use_container_width=True)

        # Query Type Distribution
        col1, col2 = st.columns(2)
        with col1:
            if "type" in history_df.columns:
                type_counts = history_df["type"].value_counts()
                fig = px.pie(values=type_counts.values, names=type_counts.index,
                           title="Query Type Distribution")
                st.plotly_chart(fig, use_container_width=True)

        with col2:
            if "timestamp" in history_df.columns:
                history_df["timestamp"] = pd.to_datetime(history_df["timestamp"])
                fig = px.histogram(history_df, x="timestamp", title="Query Timeline")
                st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No queries yet. Start asking questions in the Chat tab!")


def render_documents_page():
    """Render the documents management page."""
    st.markdown('<p class="main-header">📄 Document Library</p>', unsafe_allow_html=True)

    # Document search
    search_query = st.text_input("🔍 Search documents", placeholder="Enter keywords...")

    col1, col2 = st.columns([3, 1])
    with col1:
        doc_type = st.selectbox(
            "Filter by Type",
            ["All", "SOW", "Proposal", "Service Offering", "Solution Accelerator", "Case Study", "Playbook"]
        )
    with col2:
        if st.button("🔄 Refresh Index"):
            with st.spinner("Indexing documents..."):
                response = make_api_request("/api/v1/documents/index", {})
                if "message" in response:
                    st.success(response["message"])
                else:
                    st.error("Failed to index documents")

    # List documents
    st.markdown("---")
    st.markdown("### 📚 Indexed Documents")

    try:
        response = requests.get(f"{API_BASE_URL}/api/v1/documents", timeout=10)
        if response.status_code == 200:
            docs = response.json().get("documents", [])
            if docs:
                for doc in docs:
                    with st.expander(f"📄 {doc.get('name', 'Unknown')}"):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.write(f"**Type:** {doc.get('type', 'Unknown')}")
                        with col2:
                            st.write(f"**Chunks:** {doc.get('chunks', 0)}")
                        with col3:
                            if st.button("Search", key=f"search_{doc.get('name', '')}"):
                                st.session_state.pending_query = f"Find information from {doc.get('name')}"
                                st.rerun()
            else:
                st.info("No documents indexed yet. Add PDF files to the data/pdfs directory and click Refresh Index.")
        else:
            st.warning("Could not fetch document list")
    except:
        st.error("Unable to connect to backend")


def render_settings_page():
    """Render the settings page."""
    st.markdown('<p class="main-header">⚙️ Settings</p>', unsafe_allow_html=True)

    # API Configuration
    st.markdown("### 🔗 API Configuration")
    api_url = st.text_input("Backend API URL", value=API_BASE_URL)
    if st.button("Test Connection"):
        try:
            response = requests.get(f"{api_url}/health", timeout=5)
            if response.status_code == 200:
                st.success("✅ Connection successful!")
                st.json(response.json())
            else:
                st.error(f"❌ Connection failed: {response.status_code}")
        except Exception as e:
            st.error(f"❌ Connection failed: {str(e)}")

    st.markdown("---")

    # Session Management
    st.markdown("### 🔑 Session Management")
    st.write(f"**Current Session ID:** {st.session_state.session_id}")

    if st.button("Start New Session"):
        st.session_state.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        st.session_state.messages = []
        st.session_state.query_history = []
        st.success("New session started!")
        st.rerun()

    st.markdown("---")

    # About
    st.markdown("### ℹ️ About")
    st.markdown("""
    **Sales Enablement AI** is an intelligent assistant powered by:
    - 🤖 LLaMA-3 via Hugging Face
    - 🔗 LangChain for agent orchestration
    - 🗄️ Snowflake for data analytics
    - 📚 ChromaDB for document search
    - ⚡ FastAPI backend

    Version: 1.0.0
    """)


def export_chat_history():
    """Export chat history as JSON."""
    if st.session_state.messages:
        chat_data = json.dumps(st.session_state.messages, indent=2, default=str)
        st.download_button(
            label="Download Chat History",
            data=chat_data,
            file_name=f"chat_history_{st.session_state.session_id}.json",
            mime="application/json"
        )


def main():
    """Main application entry point."""
    init_session_state()

    # Render sidebar and get selected page
    page = render_sidebar()

    # Render selected page
    if page == "💬 Chat":
        render_chat_interface()
    elif page == "📊 Dashboard":
        render_dashboard()
    elif page == "📄 Documents":
        render_documents_page()
    elif page == "⚙️ Settings":
        render_settings_page()


if __name__ == "__main__":
    main()
