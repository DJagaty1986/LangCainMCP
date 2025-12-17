"""
Input and Output Guardrails for the Sales Enablement AI.

These guardrails ensure:
1. Input validation and content filtering
2. Context-appropriate query handling
3. Output quality and safety checks
4. PII detection and redaction
"""
import re
import logging
from typing import List, Optional, Tuple, Dict, Any
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import settings
from app.models.schemas import GuardrailResult

logger = logging.getLogger(__name__)


class InputGuardrails:
    """
    Input validation and content filtering guardrails.
    """

    # Sales-related keywords for context validation
    SALES_CONTEXT_KEYWORDS = [
        # Financial terms
        'revenue', 'sales', 'booking', 'margin', 'profit', 'expense', 'cost',
        'budget', 'forecast', 'pipeline', 'deal', 'opportunity', 'quota',
        'commission', 'discount', 'pricing', 'invoice', 'payment',

        # Business terms
        'client', 'customer', 'account', 'prospect', 'lead', 'contract',
        'proposal', 'sow', 'statement of work', 'rfp', 'rfq', 'bid',

        # Product/Service terms
        'product', 'service', 'offering', 'solution', 'accelerator',
        'implementation', 'deployment', 'integration', 'consulting',

        # Analytics terms
        'report', 'analysis', 'trend', 'growth', 'performance', 'metric',
        'kpi', 'dashboard', 'comparison', 'quarter', 'q1', 'q2', 'q3', 'q4',

        # Document terms
        'document', 'pdf', 'file', 'case study', 'playbook', 'template',

        # General business
        'team', 'region', 'territory', 'segment', 'industry', 'vertical'
    ]

    # Blocked patterns for harmful content
    BLOCKED_PATTERNS = [
        r'\b(hack|exploit|bypass)\s+(security|system|password)\b',
        r'\b(personal|private)\s+(information|data|details)\b',
        r'\b(credit\s*card|ssn|social\s*security)\b',
        r'\b(attack|harm|damage)\s+(competitor|system|network)\b',
    ]

    # Off-topic patterns
    OFF_TOPIC_PATTERNS = [
        r'\b(weather|sports|movie|recipe|joke)\b',
        r'\b(dating|relationship|personal\s+advice)\b',
        r'\b(political|election|vote)\b',
    ]

    @classmethod
    def validate(cls, query: str) -> GuardrailResult:
        """
        Validate user input.

        Args:
            query: User's input query

        Returns:
            GuardrailResult with validation status
        """
        violations = []

        # Check query length
        if len(query) > settings.input_max_length:
            violations.append(f"Query exceeds maximum length of {settings.input_max_length} characters")

        if len(query.strip()) < 3:
            violations.append("Query is too short. Please provide more details.")

        # Check for blocked patterns
        query_lower = query.lower()
        for pattern in cls.BLOCKED_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                violations.append("Query contains prohibited content")
                break

        # Check for off-topic content
        off_topic = False
        for pattern in cls.OFF_TOPIC_PATTERNS:
            if re.search(pattern, query_lower, re.IGNORECASE):
                off_topic = True
                break

        # Check for sales context
        has_sales_context = any(
            keyword in query_lower for keyword in cls.SALES_CONTEXT_KEYWORDS
        )

        if off_topic and not has_sales_context:
            return GuardrailResult(
                passed=False,
                message="I'm specialized in sales enablement topics. Please ask questions about "
                        "revenue, bookings, clients, proposals, service offerings, or other "
                        "sales-related topics. How can I help you with your sales needs?",
                violations=["Off-topic query detected"]
            )

        if violations:
            return GuardrailResult(
                passed=False,
                message="Your query could not be processed due to policy restrictions. "
                        "Please rephrase your question focusing on sales-related topics.",
                violations=violations
            )

        # Sanitize the query
        sanitized = cls._sanitize_input(query)

        return GuardrailResult(
            passed=True,
            message="Input validation passed",
            sanitized_content=sanitized
        )

    @classmethod
    def _sanitize_input(cls, query: str) -> str:
        """Sanitize input by removing potentially harmful characters."""
        # Remove multiple spaces
        sanitized = re.sub(r'\s+', ' ', query)

        # Remove potential SQL injection characters (but keep legitimate ones)
        sanitized = re.sub(r'[;\-]{2,}', '', sanitized)

        return sanitized.strip()


class OutputGuardrails:
    """
    Output validation and filtering guardrails.
    """

    # PII patterns to detect and redact
    PII_PATTERNS = {
        'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'phone': r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b',
        'ssn': r'\b\d{3}[-.\s]?\d{2}[-.\s]?\d{4}\b',
        'credit_card': r'\b(?:\d{4}[-.\s]?){3}\d{4}\b',
    }

    # Quality check patterns
    QUALITY_PATTERNS = {
        'empty_response': r'^\s*$',
        'error_leak': r'(traceback|exception|stack\s*trace|error\s*at\s*line)',
        'placeholder': r'\b(TODO|FIXME|XXX|PLACEHOLDER)\b',
    }

    @classmethod
    def validate(cls, response: str, context: Optional[Dict[str, Any]] = None) -> GuardrailResult:
        """
        Validate and sanitize output.

        Args:
            response: The response to validate
            context: Optional context for validation

        Returns:
            GuardrailResult with validation status and sanitized content
        """
        violations = []

        # Check response length
        if len(response) > settings.output_max_length:
            response = response[:settings.output_max_length] + "..."
            violations.append("Response truncated due to length")

        # Check for quality issues
        for issue_name, pattern in cls.QUALITY_PATTERNS.items():
            if re.search(pattern, response, re.IGNORECASE):
                if issue_name == 'empty_response':
                    violations.append("Empty response detected")
                elif issue_name == 'error_leak':
                    violations.append("Technical error information detected")
                elif issue_name == 'placeholder':
                    violations.append("Placeholder content detected")

        # Detect and redact PII
        redacted_response, pii_found = cls._redact_pii(response)

        if pii_found:
            violations.append(f"PII detected and redacted: {', '.join(pii_found)}")

        # If critical violations, don't pass
        critical_violations = ['empty_response']
        has_critical = any(v in str(violations) for v in critical_violations)

        return GuardrailResult(
            passed=not has_critical,
            message="Output validation completed" if not has_critical else "Output validation failed",
            violations=violations if violations else None,
            sanitized_content=redacted_response
        )

    @classmethod
    def _redact_pii(cls, text: str) -> Tuple[str, List[str]]:
        """
        Detect and redact PII from text.

        Args:
            text: Text to process

        Returns:
            Tuple of (redacted_text, list of PII types found)
        """
        pii_found = []
        redacted = text

        for pii_type, pattern in cls.PII_PATTERNS.items():
            matches = re.findall(pattern, redacted, re.IGNORECASE)
            if matches:
                pii_found.append(pii_type)
                redacted = re.sub(pattern, f'[REDACTED_{pii_type.upper()}]', redacted, flags=re.IGNORECASE)

        return redacted, pii_found

    @classmethod
    def validate_sql_result(cls, result: Dict[str, Any]) -> GuardrailResult:
        """
        Validate SQL query results for sensitive data.

        Args:
            result: SQL query result dictionary

        Returns:
            GuardrailResult with validation status
        """
        violations = []
        sanitized_data = result.copy()

        # Check column names for sensitive fields
        sensitive_columns = ['password', 'secret', 'token', 'key', 'ssn', 'credit_card']
        if 'columns' in result:
            for i, col in enumerate(result['columns']):
                if any(sens in col.lower() for sens in sensitive_columns):
                    violations.append(f"Sensitive column detected: {col}")
                    # Remove the column from results
                    if 'data' in sanitized_data:
                        for row in sanitized_data['data']:
                            if i < len(row):
                                row[i] = '[REDACTED]'

        # Check for excessive data
        if 'row_count' in result and result['row_count'] > 1000:
            violations.append("Large result set - consider adding filters")

        return GuardrailResult(
            passed=len(violations) == 0 or all('consider' in v.lower() for v in violations),
            message="SQL result validation completed",
            violations=violations if violations else None,
            sanitized_content=str(sanitized_data)
        )


class InputGuardrailMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for input validation.
    """

    async def dispatch(self, request: Request, call_next):
        # Only validate POST requests to query endpoints
        if request.method == "POST" and "/query" in request.url.path:
            try:
                # Read and cache the body
                body = await request.body()

                # Parse JSON body
                import json
                try:
                    data = json.loads(body)
                except json.JSONDecodeError:
                    return JSONResponse(
                        status_code=400,
                        content={"detail": "Invalid JSON in request body"}
                    )

                # Validate query if present
                if 'query' in data:
                    result = InputGuardrails.validate(data['query'])

                    if not result.passed:
                        logger.warning(f"Input guardrail blocked query: {result.violations}")
                        return JSONResponse(
                            status_code=400,
                            content={
                                "detail": result.message,
                                "type": "guardrail_violation"
                            }
                        )

                # Reconstruct request with validated body
                from starlette.datastructures import MutableHeaders

                async def receive():
                    return {"type": "http.request", "body": body}

                request._receive = receive

            except Exception as e:
                logger.error(f"Error in input guardrail middleware: {e}")
                # Continue processing - don't block on middleware errors

        response = await call_next(request)
        return response
