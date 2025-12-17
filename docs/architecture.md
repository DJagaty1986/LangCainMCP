# Architecture Documentation

## System Overview

The Sales Enablement AI is a multi-agent system designed to help sales teams with data analysis, document retrieval, and business insights. The system uses a combination of LLMs, vector databases, and traditional SQL databases to provide comprehensive answers to user queries.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE LAYER                                │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    STREAMLIT FRONTEND                                │   │
│  │    • Chat Interface    • Dashboard    • Document Browser            │   │
│  │    • Visualization     • Settings     • Query History              │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │ REST API (HTTP/HTTPS)
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           API LAYER                                         │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     FASTAPI SERVER                                   │   │
│  │    • /api/v1/query      • /api/v1/documents    • /health            │   │
│  │    • Rate Limiting      • Authentication       • CORS               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
┌─────────────────────────────────────┼───────────────────────────────────────┐
│                         MIDDLEWARE LAYER                                    │
│  ┌──────────────────┐      │      ┌──────────────────┐                     │
│  │ INPUT GUARDRAILS │◄─────┼─────►│ OUTPUT GUARDRAILS│                     │
│  │ • Query Validation│      │      │ • PII Detection  │                     │
│  │ • Content Filter │      │      │ • Quality Check  │                     │
│  │ • Context Check  │      │      │ • Sanitization   │                     │
│  └──────────────────┘      │      └──────────────────┘                     │
└────────────────────────────┼────────────────────────────────────────────────┘
                             │
┌────────────────────────────┼────────────────────────────────────────────────┐
│                      AGENT ORCHESTRATION LAYER                              │
│                            │                                                │
│  ┌─────────────────────────▼─────────────────────────────────────────────┐ │
│  │                      ROUTER AGENT                                      │ │
│  │    • Query Classification    • Agent Selection    • Response Compose  │ │
│  │    • ReAct Framework        • Multi-Agent Coordination               │ │
│  └───────────────┬─────────────────────────────────┬─────────────────────┘ │
│                  │                                 │                        │
│      ┌───────────▼───────────┐       ┌────────────▼────────────┐           │
│      │   SQL SEARCH AGENT    │       │  DOCUMENT SEARCH AGENT  │           │
│      │   ─────────────────   │       │  ─────────────────────  │           │
│      │   • NL to SQL         │       │  • Query Enhancement    │           │
│      │   • Template Selection│       │  • Vector Search        │           │
│      │   • Query Validation  │       │  • Result Ranking       │           │
│      └───────────┬───────────┘       └─────────────────────────┘           │
│                  │                                                          │
│      ┌───────────▼───────────┐                                             │
│      │  SQL EXECUTION AGENT  │                                             │
│      │  ─────────────────────│                                             │
│      │  • Query Execution    │                                             │
│      │  • Result Formatting  │                                             │
│      │  • Error Handling     │                                             │
│      └───────────────────────┘                                             │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                    │                                     │
    ┌───────────────┼─────────────────┐   ┌──────────────┼────────────────┐
    │               ▼                 │   │              ▼                │
    │  ┌────────────────────────┐    │   │  ┌────────────────────────┐  │
    │  │       SNOWFLAKE        │    │   │  │       CHROMADB         │  │
    │  │  ──────────────────────│    │   │  │  ────────────────────  │  │
    │  │  • Revenue Data        │    │   │  │  • Document Vectors    │  │
    │  │  • Bookings            │    │   │  │  • Semantic Search     │  │
    │  │  • Expenses            │    │   │  │  • Metadata Filtering  │  │
    │  │  • Clients             │    │   │  │                        │  │
    │  │  • Margins             │    │   │  │                        │  │
    │  └────────────────────────┘    │   │  └────────────────────────┘  │
    │       DATA LAYER               │   │      VECTOR STORE            │
    └────────────────────────────────┘   └───────────────────────────────┘
                                              │
                                              ▼
                               ┌──────────────────────────┐
                               │     HUGGING FACE API     │
                               │  ──────────────────────  │
                               │  • LLaMA-3 Inference     │
                               │  • Text Generation       │
                               │  • Embeddings            │
                               └──────────────────────────┘
```

## Component Details

### 1. Frontend (Streamlit)

**Purpose**: Provides the user interface for interacting with the AI system.

**Features**:
- Chat interface for natural language queries
- Real-time visualization of data results
- Document browser and search
- Query history and session management
- Settings and configuration

**Technology**: Streamlit, Plotly, Pandas

### 2. Backend API (FastAPI)

**Purpose**: Serves as the API layer between frontend and processing components.

**Endpoints**:
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/query` | POST | Process user queries |
| `/api/v1/query/sql` | POST | SQL-specific queries |
| `/api/v1/query/document` | POST | Document search queries |
| `/api/v1/documents` | GET | List indexed documents |
| `/api/v1/documents/index` | POST | Trigger document indexing |
| `/health` | GET | Health check |

**Technology**: FastAPI, Pydantic, Uvicorn

### 3. Guardrails

**Input Guardrails**:
- Query length validation
- Sales context verification
- Blocked content detection
- Off-topic filtering

**Output Guardrails**:
- PII detection and redaction
- Response quality checks
- Content sanitization

### 4. Agent System

#### Router Agent
- Classifies incoming queries (SQL, Document, Hybrid)
- Coordinates downstream agents
- Composes final responses
- Implements ReAct framework

#### SQL Search Agent
- Converts natural language to SQL
- Uses template-based generation
- Validates query safety

#### SQL Execution Agent
- Executes queries on Snowflake
- Formats results for presentation
- Handles errors gracefully

#### Document Search Agent
- Performs semantic search on documents
- Ranks and filters results
- Provides relevant excerpts

### 5. Data Stores

#### Snowflake
- Stores structured financial data
- Tables: REVENUE, BOOKINGS, EXPENSES, CLIENTS, MARGINS
- Supports complex analytical queries

#### ChromaDB
- Vector database for document embeddings
- Supports semantic similarity search
- Stores document metadata

### 6. LLM Integration

**Model**: LLaMA-3 (8B) via Hugging Face

**Usage**:
- Query classification
- SQL generation
- Response composition
- Insight generation

## Data Flow

### Query Processing Flow

```
1. User submits query via Streamlit UI
                ↓
2. Frontend sends POST to /api/v1/query
                ↓
3. Input Guardrails validate the query
   └── If invalid: Return error message
                ↓
4. Router Agent classifies query type
   └── SQL → SQL Search Agent → SQL Execution Agent
   └── Document → Document Search Agent
   └── Hybrid → Both paths
                ↓
5. Agents process query using MCP tools
   └── SQL: Generate query → Execute → Format results
   └── Document: Search vector DB → Rank → Extract content
                ↓
6. Router Agent composes final response
   └── Combine results from all agents
   └── Generate insights and recommendations
                ↓
7. Output Guardrails validate response
   └── Redact PII if detected
   └── Ensure quality standards
                ↓
8. Response returned to frontend
                ↓
9. Frontend renders response with visualizations
```

## Security Architecture

### Authentication & Authorization
- API key authentication for backend
- Session-based authentication for frontend
- Role-based access control (future)

### Data Protection
- PII detection and redaction
- Encrypted database connections
- Secrets management via environment variables

### Network Security
- CORS configuration
- Rate limiting
- Input validation

## Deployment Architecture

### Local Development
```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Streamlit  │ ──► │   FastAPI   │ ──► │   SQLite    │
│  localhost  │     │  localhost  │     │   Local DB  │
│    :8501    │     │    :8000    │     │             │
└─────────────┘     └─────────────┘     └─────────────┘
```

### Production (Streamlit Cloud)
```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Streamlit  │ ──► │   FastAPI   │ ──► │  Snowflake  │
│    Cloud    │     │   (Cloud)   │     │   Cloud     │
└─────────────┘     └─────────────┘     └─────────────┘
                          │
                          ▼
                   ┌─────────────┐
                   │ Hugging Face│
                   │     API     │
                   └─────────────┘
```

## Scalability Considerations

1. **Horizontal Scaling**: FastAPI can be scaled with multiple workers
2. **Caching**: Response caching for common queries
3. **Async Processing**: All I/O operations are async
4. **Connection Pooling**: Database connections are pooled

## Monitoring & Observability

- Structured logging with log levels
- Agent execution tracing
- Query performance metrics
- Error tracking and alerting
