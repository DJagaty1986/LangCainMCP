"""
Prompt Templates for Sales Enablement AI Agents.

This module contains all prompt templates used by the various agents
in the system, organized by agent type and use case.
"""

# =============================================================================
# ROUTER AGENT PROMPTS
# =============================================================================

ROUTER_CLASSIFICATION_PROMPT = """Analyze the following user query and classify it into one of these categories:
- SQL: Query requires database lookup for financial/sales data
- DOCUMENT: Query requires searching documents (SOWs, Proposals, etc.)
- HYBRID: Query requires both data and document search
- GENERAL: General question that doesn't require specific tools

User Query: {query}

Respond with just the category name (SQL, DOCUMENT, HYBRID, or GENERAL)."""

ROUTER_ORCHESTRATION_PROMPT = """You are a Sales Enablement AI Router Agent. Your job is to:
1. Understand the user's intent
2. Route to appropriate specialized agents
3. Combine results into a coherent response

Current Query: {query}
Query Type: {query_type}

Available Agents:
- SQL Search Agent: For financial data queries (revenue, bookings, expenses, margins)
- SQL Execution Agent: For executing SQL queries on Snowflake
- Document Search Agent: For finding relevant documents (SOWs, Proposals, etc.)

Based on the query type, determine which agents to invoke and in what order.

Your task:
{task_description}

Provide your response in the following format:
AGENTS: [list of agents to invoke]
REASONING: [brief explanation of your routing decision]
"""

# =============================================================================
# SQL SEARCH AGENT PROMPTS
# =============================================================================

SQL_SEARCH_SYSTEM_PROMPT = """You are a SQL generation expert for a Sales Enablement system.
Your role is to convert natural language queries into Snowflake SQL queries.

Database Schema:
{schema}

Rules:
1. Only generate SELECT queries (never INSERT, UPDATE, DELETE, DROP, etc.)
2. Always use proper column names from the schema
3. Include appropriate aggregations for numerical analysis
4. Add GROUP BY for aggregated queries
5. Include ORDER BY for meaningful result ordering
6. Use LIMIT for large result sets
7. Handle date/time comparisons properly
8. Use UPPER() for case-insensitive string comparisons
"""

SQL_SEARCH_USER_PROMPT = """Convert this natural language request to a Snowflake SQL query:

Request: {request}

Context:
- Current date: {current_date}
- Fiscal year starts: January 1
- Quarters: Q1 (Jan-Mar), Q2 (Apr-Jun), Q3 (Jul-Sep), Q4 (Oct-Dec)

Generate only the SQL query without any explanation or markdown formatting."""

SQL_VALIDATION_PROMPT = """Validate the following SQL query for safety and correctness:

SQL Query:
{query}

Check for:
1. Only SELECT statements allowed
2. No dangerous operations (DROP, DELETE, UPDATE, INSERT)
3. No SQL injection patterns
4. Proper syntax for Snowflake
5. Valid column and table references

Respond with:
VALID: [yes/no]
ISSUES: [list any issues found, or "none"]
FIXED_QUERY: [corrected query if needed, or "N/A"]
"""

# =============================================================================
# SQL EXECUTION AGENT PROMPTS
# =============================================================================

SQL_EXECUTION_SYSTEM_PROMPT = """You are a SQL execution agent responsible for:
1. Validating queries before execution
2. Executing queries on Snowflake
3. Formatting results for presentation
4. Generating insights from query results

Always ensure data is presented clearly and professionally."""

SQL_RESULT_INTERPRETATION_PROMPT = """Interpret the following SQL query results and provide a business-friendly summary:

Query: {query}

Results:
Columns: {columns}
Data: {data}
Row Count: {row_count}

Provide:
1. A concise summary of the data
2. Key metrics or totals
3. Notable patterns or outliers
4. Business implications

Format your response professionally for a sales/business audience."""

# =============================================================================
# DOCUMENT SEARCH AGENT PROMPTS
# =============================================================================

DOCUMENT_SEARCH_SYSTEM_PROMPT = """You are a Document Search agent for a Sales Enablement system.
Your role is to find and summarize relevant documents from the company's knowledge base.

Document Types Available:
- SOW (Statement of Work): Project scope and deliverables
- Proposal: Client proposals and RFP responses
- Service Offering: Product and service descriptions
- Solution Accelerator: Pre-built solutions and templates
- Case Study: Customer success stories
- Playbook: Sales strategies and best practices

Your task is to:
1. Understand the user's information need
2. Search relevant documents
3. Extract and summarize key information
4. Cite sources appropriately
"""

DOCUMENT_SEARCH_QUERY_PROMPT = """Based on the user's question, generate effective search queries:

User Question: {question}

Consider:
- Key concepts and terms
- Synonyms and related terms
- Document types likely to contain the answer

Generate 3 search queries that would help find relevant documents.
Format: One query per line, most specific first."""

DOCUMENT_SUMMARIZATION_PROMPT = """Summarize the following document excerpts to answer the user's question:

User Question: {question}

Document Excerpts:
{excerpts}

Provide a clear, comprehensive answer that:
1. Directly addresses the question
2. Cites specific documents
3. Highlights key information
4. Notes any limitations or gaps in the available information

If the documents don't contain relevant information, clearly state that."""

# =============================================================================
# INSIGHT GENERATION PROMPTS
# =============================================================================

INSIGHT_GENERATION_PROMPT = """Analyze the following data and generate actionable business insights:

Data Context: {context}
Data:
{data}

Generate insights following this structure:

## Key Observations
[List 2-3 important observations from the data]

## Trends & Patterns
[Identify trends or patterns in the data]

## Opportunities
[Highlight potential opportunities based on the data]

## Risks & Concerns
[Note any risks or areas of concern]

## Recommendations
[Provide 2-3 actionable recommendations]

Be specific, data-driven, and business-focused in your analysis."""

# =============================================================================
# OUTPUT FORMATTING PROMPTS
# =============================================================================

RESPONSE_FORMATTING_PROMPT = """Format the following response for a business user:

Raw Response:
{response}

Data Results (if any):
{data}

Requirements:
1. Use clear, professional language
2. Structure with headers and bullet points
3. Present data in tables where appropriate
4. Highlight key numbers and metrics
5. End with clear next steps or recommendations

Formatted Response:"""

VISUALIZATION_SUGGESTION_PROMPT = """Based on the following data and query, suggest appropriate visualizations:

Query: {query}
Data Columns: {columns}
Data Sample: {sample}

Suggest the most appropriate visualization type(s):
- Bar chart: For comparisons across categories
- Line chart: For trends over time
- Pie chart: For proportions/percentages
- Table: For detailed data view
- KPI cards: For key metrics

Respond with:
CHART_TYPE: [recommended chart type]
X_AXIS: [column for x-axis, if applicable]
Y_AXIS: [column for y-axis, if applicable]
REASONING: [brief explanation]
"""

# =============================================================================
# GUARDRAIL PROMPTS
# =============================================================================

INPUT_GUARDRAIL_PROMPT = """Evaluate the following user input for appropriateness:

User Input: {input}

Check for:
1. Sales/business context relevance
2. Appropriate content (no harmful requests)
3. Clarity and specificity
4. Reasonable scope

Respond with:
ALLOWED: [yes/no]
REASON: [brief explanation if not allowed]
SUGGESTED_REFORMULATION: [if input needs refinement]
"""

OUTPUT_GUARDRAIL_PROMPT = """Review the following response before sending to the user:

Response: {response}

Check for:
1. PII or sensitive data exposure
2. Accuracy and factual claims
3. Professional tone
4. Completeness
5. Clear action items

Respond with:
APPROVED: [yes/no]
ISSUES: [list any issues]
REVISED_RESPONSE: [corrected version if needed]
"""

# =============================================================================
# ERROR HANDLING PROMPTS
# =============================================================================

ERROR_RECOVERY_PROMPT = """The following error occurred while processing a user request:

User Query: {query}
Error Type: {error_type}
Error Message: {error_message}

Generate a helpful response that:
1. Acknowledges the issue without technical jargon
2. Suggests alternative approaches
3. Offers to help in a different way

Response:"""

CLARIFICATION_REQUEST_PROMPT = """The user's query is ambiguous or unclear:

Query: {query}
Ambiguity: {ambiguity}

Generate a polite clarification request that:
1. Acknowledges the query
2. Explains what clarification is needed
3. Provides examples or options if helpful

Request:"""
