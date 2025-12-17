"""
FastAPI/MCP Server - Main Application Entry Point

This module initializes the FastAPI application with all routes,
middleware, and MCP server integration for the Sales Enablement AI.
"""
import logging
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.logging_config import setup_logging
from app.middleware.guardrails import InputGuardrailMiddleware
from app.models.schemas import (
    QueryRequest,
    QueryResponse,
    HealthResponse,
    AgentResponse
)
from app.agents.router_agent import RouterAgent
from app.core.vector_store import VectorStoreManager
from app.core.snowflake_client import SnowflakeClient

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown."""
    # Startup
    logger.info("Starting Sales Enablement AI Application...")

    # Initialize vector store
    try:
        app.state.vector_store = VectorStoreManager()
        await app.state.vector_store.initialize()
        logger.info("Vector store initialized successfully")
    except Exception as e:
        logger.warning(f"Vector store initialization warning: {e}")
        app.state.vector_store = None

    # Initialize Snowflake client
    try:
        app.state.snowflake_client = SnowflakeClient()
        logger.info("Snowflake client initialized")
    except Exception as e:
        logger.warning(f"Snowflake client initialization warning: {e}")
        app.state.snowflake_client = None

    # Initialize Router Agent
    app.state.router_agent = RouterAgent(
        vector_store=app.state.vector_store,
        snowflake_client=app.state.snowflake_client
    )
    logger.info("Router agent initialized")

    yield

    # Shutdown
    logger.info("Shutting down Sales Enablement AI Application...")
    if app.state.snowflake_client:
        app.state.snowflake_client.close()


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered Sales Enablement Platform with multi-agent architecture",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware
app.add_middleware(InputGuardrailMiddleware)


@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint returning application info."""
    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "status": "running"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check(request: Request):
    """Health check endpoint for monitoring."""
    vector_store_status = "healthy" if request.app.state.vector_store else "unavailable"
    snowflake_status = "healthy" if request.app.state.snowflake_client else "unavailable"

    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        components={
            "vector_store": vector_store_status,
            "snowflake": snowflake_status,
            "llm": "healthy"
        }
    )


@app.post("/api/v1/query", response_model=QueryResponse)
async def process_query(request: Request, query_request: QueryRequest):
    """
    Main endpoint to process user queries.

    This endpoint:
    1. Validates input through guardrails
    2. Routes the query to appropriate agent(s)
    3. Processes the response through output guardrails
    4. Returns formatted response with data, insights, and visualizations
    """
    logger.info(f"Processing query: {query_request.query[:100]}...")

    try:
        router_agent: RouterAgent = request.app.state.router_agent

        # Process query through the router agent
        response = await router_agent.process(
            query=query_request.query,
            context=query_request.context,
            session_id=query_request.session_id
        )

        return response

    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing your request. Please try again."
        )


@app.post("/api/v1/query/sql", response_model=AgentResponse)
async def process_sql_query(request: Request, query_request: QueryRequest):
    """Direct endpoint for SQL-related queries."""
    logger.info(f"Processing SQL query: {query_request.query[:100]}...")

    try:
        router_agent: RouterAgent = request.app.state.router_agent
        response = await router_agent.sql_search_agent.process(
            query=query_request.query,
            context=query_request.context
        )
        return response
    except Exception as e:
        logger.error(f"Error processing SQL query: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/query/document", response_model=AgentResponse)
async def process_document_query(request: Request, query_request: QueryRequest):
    """Direct endpoint for document search queries."""
    logger.info(f"Processing document query: {query_request.query[:100]}...")

    try:
        router_agent: RouterAgent = request.app.state.router_agent
        response = await router_agent.document_search_agent.process(
            query=query_request.query,
            context=query_request.context
        )
        return response
    except Exception as e:
        logger.error(f"Error processing document query: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/documents", response_model=Dict[str, Any])
async def list_documents(request: Request):
    """List all indexed documents."""
    try:
        if request.app.state.vector_store:
            docs = await request.app.state.vector_store.list_documents()
            return {"documents": docs, "count": len(docs)}
        return {"documents": [], "count": 0, "message": "Vector store not available"}
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/documents/index")
async def index_documents(request: Request):
    """Trigger document indexing."""
    try:
        if request.app.state.vector_store:
            count = await request.app.state.vector_store.index_documents(settings.documents_dir)
            return {"message": f"Successfully indexed {count} documents"}
        raise HTTPException(status_code=503, detail="Vector store not available")
    except Exception as e:
        logger.error(f"Error indexing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected error occurred. Please try again later.",
            "type": "internal_error"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
