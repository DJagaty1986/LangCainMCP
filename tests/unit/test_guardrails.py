"""
Unit tests for guardrails module.
"""
import pytest
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'backend'))

from app.middleware.guardrails import InputGuardrails, OutputGuardrails


class TestInputGuardrails:
    """Tests for input guardrails."""

    def test_valid_sales_query(self):
        """Test that valid sales queries pass."""
        query = "What was the total revenue for Q3 2024?"
        result = InputGuardrails.validate(query)
        assert result.passed is True

    def test_valid_booking_query(self):
        """Test that booking queries pass."""
        query = "Show me the top 5 clients by booking value"
        result = InputGuardrails.validate(query)
        assert result.passed is True

    def test_valid_document_query(self):
        """Test that document queries pass."""
        query = "Find proposals related to cloud migration"
        result = InputGuardrails.validate(query)
        assert result.passed is True

    def test_off_topic_query(self):
        """Test that off-topic queries are blocked."""
        query = "What's the weather like today?"
        result = InputGuardrails.validate(query)
        assert result.passed is False
        assert "sales enablement" in result.message.lower()

    def test_too_short_query(self):
        """Test that very short queries are rejected."""
        query = "Hi"
        result = InputGuardrails.validate(query)
        assert result.passed is False

    def test_query_sanitization(self):
        """Test that queries are properly sanitized."""
        query = "What   is   the   revenue   for   Q3?"
        result = InputGuardrails.validate(query)
        assert result.passed is True
        assert "  " not in result.sanitized_content


class TestOutputGuardrails:
    """Tests for output guardrails."""

    def test_valid_response(self):
        """Test that valid responses pass."""
        response = "The total revenue for Q3 2024 was $15.2M."
        result = OutputGuardrails.validate(response)
        assert result.passed is True

    def test_pii_detection_email(self):
        """Test that emails are detected and redacted."""
        response = "Contact john.doe@example.com for more info."
        result = OutputGuardrails.validate(response)
        assert "[REDACTED_EMAIL]" in result.sanitized_content

    def test_pii_detection_phone(self):
        """Test that phone numbers are detected and redacted."""
        response = "Call us at 555-123-4567 for support."
        result = OutputGuardrails.validate(response)
        assert "[REDACTED_PHONE]" in result.sanitized_content

    def test_empty_response(self):
        """Test that empty responses are flagged."""
        response = "   "
        result = OutputGuardrails.validate(response)
        assert result.passed is False

    def test_sql_result_validation(self):
        """Test SQL result validation."""
        result = {
            "columns": ["client_name", "revenue"],
            "data": [["Acme Corp", 1000000]],
            "row_count": 1
        }
        validation = OutputGuardrails.validate_sql_result(result)
        assert validation.passed is True

    def test_sql_result_sensitive_column(self):
        """Test that sensitive columns are flagged."""
        result = {
            "columns": ["client_name", "password"],
            "data": [["Acme Corp", "secret123"]],
            "row_count": 1
        }
        validation = OutputGuardrails.validate_sql_result(result)
        assert "Sensitive column" in str(validation.violations)
