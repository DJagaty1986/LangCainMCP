# API Documentation

## Base URL

- **Development**: `http://localhost:8000`
- **Production**: `https://your-api-domain.com`

## Authentication

Currently, the API does not require authentication. For production deployments, add API key authentication.

## Endpoints

### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "components": {
    "vector_store": "healthy",
    "snowflake": "healthy",
    "llm": "healthy"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Process Query

Main endpoint for processing user queries.

```http
POST /api/v1/query
```

**Request Body:**
```json
{
  "query": "What was the total revenue for Q3 2024?",
  "context": {
    "department": "sales"
  },
  "session_id": "session_123"
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `query` | string | Yes | User's natural language query |
| `context` | object | No | Additional context for the query |
| `session_id` | string | No | Session identifier for tracking |

**Response:**
```json
{
  "success": true,
  "query_type": "sql",
  "response": "Based on your query, here's what I found:\n\n**Data Analysis:**\nRetrieved 4 records in 45.2ms...",
  "sql_queries": [
    "SELECT quarter, year, SUM(revenue) as total_revenue FROM REVENUE WHERE quarter = 'Q3' AND year = 2024 GROUP BY quarter, year"
  ],
  "sql_results": [
    {
      "query": "SELECT ...",
      "columns": ["quarter", "year", "total_revenue"],
      "data": [["Q3", 2024, 15200000]],
      "row_count": 1,
      "execution_time_ms": 45.2
    }
  ],
  "document_results": null,
  "visualizations": [
    {
      "chart_type": "bar",
      "title": "Revenue Analysis",
      "data": {...}
    }
  ],
  "insights": [
    "Revenue data shows performance across different segments"
  ],
  "recommendations": [
    "Consider analyzing revenue by segment to identify growth opportunities"
  ],
  "session_id": "session_123",
  "timestamp": "2024-01-15T10:30:00Z",
  "processing_time_ms": 1250.5,
  "agent_trace": [
    {
      "agent": "sql_search",
      "success": true,
      "time_ms": 150
    }
  ]
}
```

### SQL Query

Direct endpoint for SQL-related queries.

```http
POST /api/v1/query/sql
```

**Request Body:**
```json
{
  "query": "Show me top 5 clients by revenue",
  "session_id": "session_123"
}
```

**Response:**
```json
{
  "agent_type": "sql_execution",
  "success": true,
  "message": "Query executed successfully. Retrieved 5 rows.",
  "data": {
    "query": "SELECT client_name, total_revenue FROM CLIENTS ORDER BY total_revenue DESC LIMIT 5",
    "columns": ["client_name", "total_revenue"],
    "data": [
      ["Global Systems", 2100000],
      ["Acme Corp", 1250000],
      ["DataFlow LLC", 1100000],
      ["TechStart Inc", 890000],
      ["InnovateTech", 650000]
    ],
    "row_count": 5,
    "execution_time_ms": 32.1
  },
  "execution_time_ms": 180.5,
  "metadata": {
    "query_time_ms": 32.1,
    "row_count": 5
  }
}
```

### Document Search

Direct endpoint for document search queries.

```http
POST /api/v1/query/document
```

**Request Body:**
```json
{
  "query": "Find proposals about cloud migration",
  "session_id": "session_123"
}
```

**Response:**
```json
{
  "agent_type": "document_search",
  "success": true,
  "message": "Found 3 relevant document(s).",
  "data": [
    {
      "document_name": "Cloud_Migration_Service_Offering.txt",
      "document_type": "Service Offering",
      "content": "Our Cloud Migration Services provide end-to-end support...",
      "relevance_score": 0.92,
      "page_number": null,
      "metadata": {
        "chunk_index": 0,
        "total_chunks": 5
      }
    }
  ],
  "execution_time_ms": 85.3,
  "metadata": {
    "search_query": "proposals cloud migration",
    "doc_type_filter": null
  }
}
```

### List Documents

List all indexed documents.

```http
GET /api/v1/documents
```

**Response:**
```json
{
  "documents": [
    {
      "name": "Cloud_Migration_Service_Offering.txt",
      "type": "Service Offering",
      "chunks": 5
    },
    {
      "name": "Enterprise_Data_Analytics_Proposal.txt",
      "type": "Proposal",
      "chunks": 8
    }
  ],
  "count": 2
}
```

### Index Documents

Trigger document indexing.

```http
POST /api/v1/documents/index
```

**Response:**
```json
{
  "message": "Successfully indexed 5 documents"
}
```

## Error Responses

### Validation Error (400)

```json
{
  "detail": "I'm specialized in sales enablement topics. Please ask questions about revenue, bookings, clients, proposals, or other sales-related topics.",
  "type": "guardrail_violation"
}
```

### Internal Error (500)

```json
{
  "detail": "An unexpected error occurred. Please try again later.",
  "type": "internal_error"
}
```

## Query Types

The system classifies queries into the following types:

| Type | Description | Example |
|------|-------------|---------|
| `sql` | Queries requiring database lookup | "What was revenue in Q3?" |
| `document` | Queries requiring document search | "Find proposals about cloud" |
| `hybrid` | Queries requiring both | "Compare revenue with projections in proposal" |
| `unknown` | Unclassified queries | General questions |

## Rate Limits

| Endpoint | Rate Limit |
|----------|------------|
| `/api/v1/query` | 10 requests/minute |
| `/api/v1/documents/index` | 1 request/minute |
| All others | 60 requests/minute |

## SDKs and Examples

### Python

```python
import requests

def query_sales_ai(query: str, session_id: str = None):
    response = requests.post(
        "http://localhost:8000/api/v1/query",
        json={
            "query": query,
            "session_id": session_id
        }
    )
    return response.json()

# Example usage
result = query_sales_ai("What was total revenue for Q3 2024?")
print(result["response"])
```

### JavaScript

```javascript
async function querySalesAI(query, sessionId = null) {
  const response = await fetch('http://localhost:8000/api/v1/query', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      query: query,
      session_id: sessionId,
    }),
  });
  return response.json();
}

// Example usage
const result = await querySalesAI('What was total revenue for Q3 2024?');
console.log(result.response);
```

### cURL

```bash
curl -X POST "http://localhost:8000/api/v1/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What was total revenue for Q3 2024?"}'
```

## OpenAPI Specification

The full OpenAPI specification is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
