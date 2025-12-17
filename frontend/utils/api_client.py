"""
API Client for communicating with the backend.
"""
import requests
from typing import Dict, Any, Optional
import logging
import os

logger = logging.getLogger(__name__)


class APIClient:
    """Client for making requests to the backend API."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or os.getenv("API_BASE_URL", "http://localhost:8000")
        self.timeout = 120

    def health_check(self) -> Dict[str, Any]:
        """Check backend health."""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            response.raise_for_status()
            return {"status": "healthy", "data": response.json()}
        except requests.exceptions.RequestException as e:
            return {"status": "unhealthy", "error": str(e)}

    def query(
        self,
        query: str,
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Send a query to the backend."""
        try:
            payload = {
                "query": query,
                "session_id": session_id,
                "context": context or {}
            }
            response = requests.post(
                f"{self.base_url}/api/v1/query",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Query failed: {e}")
            return {"success": False, "error": str(e)}

    def sql_query(
        self,
        query: str,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send a SQL-specific query."""
        try:
            payload = {"query": query, "session_id": session_id}
            response = requests.post(
                f"{self.base_url}/api/v1/query/sql",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": str(e)}

    def document_query(
        self,
        query: str,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send a document search query."""
        try:
            payload = {"query": query, "session_id": session_id}
            response = requests.post(
                f"{self.base_url}/api/v1/query/document",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": str(e)}

    def list_documents(self) -> Dict[str, Any]:
        """List all indexed documents."""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/documents",
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"documents": [], "error": str(e)}

    def index_documents(self) -> Dict[str, Any]:
        """Trigger document indexing."""
        try:
            response = requests.post(
                f"{self.base_url}/api/v1/documents/index",
                timeout=300  # Longer timeout for indexing
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": str(e)}
