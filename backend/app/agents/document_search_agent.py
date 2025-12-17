"""
Document Search Agent - RAG-based document retrieval.

This agent handles:
1. Query understanding for document search
2. Vector similarity search
3. Result ranking and formatting
"""
import logging
import time
from typing import Any, Dict, List, Optional

from app.agents.base_agent import BaseAgent
from app.models.schemas import AgentResponse, AgentType, DocumentResult
from app.core.vector_store import VectorStoreManager

logger = logging.getLogger(__name__)


class DocumentSearchAgent(BaseAgent):
    """
    Agent responsible for searching and retrieving relevant documents.
    Uses RAG (Retrieval Augmented Generation) for intelligent search.
    """

    # Document type keywords for filtering
    DOCUMENT_TYPE_KEYWORDS = {
        "sow": ["sow", "statement of work", "scope", "deliverables"],
        "proposal": ["proposal", "rfp", "response", "bid", "offer"],
        "service_offering": ["service", "offering", "capability", "solution"],
        "solution_accelerator": ["accelerator", "template", "framework", "quickstart"],
        "case_study": ["case study", "success story", "customer story", "reference"],
        "playbook": ["playbook", "guide", "handbook", "best practices"]
    }

    def __init__(self, vector_store: Optional[VectorStoreManager] = None):
        super().__init__(AgentType.DOCUMENT_SEARCH, "DocumentSearchAgent")
        self.vector_store = vector_store

    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Search for relevant documents based on the query.

        Args:
            query: Search query
            context: Optional context

        Returns:
            AgentResponse with document results
        """
        start_time = time.time()
        context = context or {}

        self.logger.log_thought(1, f"Searching documents for: {query[:100]}...")

        try:
            # Step 1: Analyze query for document type hints
            doc_type_filter = self._detect_document_type(query)
            self.logger.log_action(1, "detect_doc_type", {"type": doc_type_filter})

            # Step 2: Prepare search query
            enhanced_query = self._enhance_query(query)
            self.logger.log_action(2, "enhance_query", {"query": enhanced_query[:50]})

            # Step 3: Execute vector search
            if self.vector_store:
                filter_dict = None
                if doc_type_filter:
                    filter_dict = {"document_type": doc_type_filter}

                results = await self.vector_store.search(
                    query=enhanced_query,
                    n_results=5,
                    filter_dict=filter_dict
                )
            else:
                # Use mock results for demo
                results = self._get_mock_results(query)

            self.logger.log_observation(2, f"Found {len(results)} relevant documents")

            # Step 4: Format and rank results
            formatted_results = self._format_results(results)

            execution_time = (time.time() - start_time) * 1000
            self.logger.log_completion(f"Found {len(formatted_results)} documents", execution_time)

            return self.create_response(
                success=True,
                message=f"Found {len(formatted_results)} relevant document(s).",
                data=formatted_results,
                execution_time_ms=execution_time,
                metadata={
                    "search_query": enhanced_query,
                    "doc_type_filter": doc_type_filter
                }
            )

        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            self.logger.log_error(str(e), e)

            return self.create_response(
                success=False,
                message=f"Document search failed: {str(e)}",
                execution_time_ms=execution_time
            )

    def _detect_document_type(self, query: str) -> Optional[str]:
        """
        Detect if the query is looking for a specific document type.

        Args:
            query: Search query

        Returns:
            Document type or None
        """
        query_lower = query.lower()

        for doc_type, keywords in self.DOCUMENT_TYPE_KEYWORDS.items():
            if any(kw in query_lower for kw in keywords):
                return doc_type

        return None

    def _enhance_query(self, query: str) -> str:
        """
        Enhance the query for better search results.

        Args:
            query: Original query

        Returns:
            Enhanced query
        """
        # Remove common filler words
        filler_words = ['please', 'can you', 'i want', 'show me', 'find', 'search for', 'look for']
        enhanced = query.lower()

        for filler in filler_words:
            enhanced = enhanced.replace(filler, '')

        # Clean up whitespace
        enhanced = ' '.join(enhanced.split())

        return enhanced if enhanced else query

    def _format_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Format search results as DocumentResult dictionaries.

        Args:
            results: Raw search results

        Returns:
            List of formatted document result dictionaries
        """
        formatted = []

        for result in results:
            metadata = result.get("metadata", {})

            doc_result = {
                "document_name": metadata.get("source", "Unknown Document"),
                "document_type": metadata.get("document_type", "General"),
                "content": result.get("content", "")[:500],  # Truncate content
                "relevance_score": result.get("relevance_score", 0.0),
                "page_number": metadata.get("page_number"),
                "metadata": {
                    "chunk_index": metadata.get("chunk_index"),
                    "total_chunks": metadata.get("total_chunks")
                }
            }

            formatted.append(doc_result)

        # Sort by relevance score
        formatted.sort(key=lambda x: x["relevance_score"], reverse=True)

        return formatted

    def _get_mock_results(self, query: str) -> List[Dict[str, Any]]:
        """
        Get mock results for demonstration purposes.

        Args:
            query: Search query

        Returns:
            List of mock results
        """
        query_lower = query.lower()

        mock_documents = [
            {
                "content": """Cloud Migration Service Offering

Our comprehensive cloud migration services help organizations seamlessly transition their workloads to the cloud. We offer:

1. Assessment and Planning
   - Current infrastructure analysis
   - Cloud readiness assessment
   - Migration roadmap development
   - Cost-benefit analysis

2. Migration Execution
   - Application migration
   - Data migration
   - Infrastructure setup
   - Security configuration

3. Post-Migration Support
   - Performance optimization
   - Monitoring setup
   - Training and documentation
   - 24/7 support options

Our team has successfully migrated over 500 enterprise applications across AWS, Azure, and GCP platforms.""",
                "metadata": {
                    "source": "Cloud_Migration_Service_Offering.pdf",
                    "document_type": "Service Offering",
                    "chunk_index": 0,
                    "total_chunks": 5
                },
                "relevance_score": 0.92
            },
            {
                "content": """Enterprise Data Analytics Proposal

Executive Summary:
We propose implementing a comprehensive data analytics platform that will enable real-time insights and decision-making capabilities.

Scope of Work:
- Data warehouse modernization
- Business intelligence dashboard development
- Advanced analytics and ML capabilities
- Data governance framework

Timeline: 12 weeks
Investment: $450,000

Expected Outcomes:
- 40% reduction in reporting time
- Real-time visibility into KPIs
- Self-service analytics for business users
- Improved data quality and governance""",
                "metadata": {
                    "source": "Enterprise_Data_Analytics_Proposal.pdf",
                    "document_type": "Proposal",
                    "chunk_index": 0,
                    "total_chunks": 8
                },
                "relevance_score": 0.88
            },
            {
                "content": """Statement of Work - Digital Transformation Initiative

Project: Enterprise Digital Transformation
Client: Acme Corporation
Duration: 24 months

Objectives:
1. Modernize legacy systems
2. Implement cloud-first architecture
3. Enable omnichannel customer experience
4. Establish data-driven decision making

Deliverables:
- Phase 1: Assessment and roadmap (3 months)
- Phase 2: Cloud infrastructure setup (4 months)
- Phase 3: Application modernization (12 months)
- Phase 4: Change management and training (5 months)

Total Investment: $2.4M""",
                "metadata": {
                    "source": "SOW_Digital_Transformation_Acme.pdf",
                    "document_type": "SOW",
                    "chunk_index": 0,
                    "total_chunks": 12
                },
                "relevance_score": 0.85
            },
            {
                "content": """Sales Playbook - Enterprise Accounts

This playbook provides strategies and tactics for winning enterprise deals.

Key Principles:
1. Value-based selling - Focus on business outcomes
2. Multi-threaded approach - Engage multiple stakeholders
3. Competitive positioning - Know your differentiators
4. Solution selling - Address complete business needs

Qualifying Questions:
- What business problem are you trying to solve?
- What is the impact of not solving this problem?
- What is your timeline for implementation?
- Who are the key decision makers?

Common Objections and Responses:
[See detailed objection handling guide]""",
                "metadata": {
                    "source": "Sales_Playbook_Enterprise.pdf",
                    "document_type": "Playbook",
                    "chunk_index": 0,
                    "total_chunks": 15
                },
                "relevance_score": 0.82
            },
            {
                "content": """Case Study: Financial Services Digital Transformation

Client: Major Regional Bank
Industry: Financial Services
Challenge: Legacy systems causing slow customer onboarding

Solution Implemented:
- Cloud-native application platform
- Digital customer onboarding portal
- AI-powered document processing
- Real-time analytics dashboard

Results:
- 70% reduction in customer onboarding time
- 45% improvement in customer satisfaction scores
- $2.5M annual cost savings
- 99.9% system availability

"This transformation has revolutionized how we serve our customers."
- CTO, Major Regional Bank""",
                "metadata": {
                    "source": "Case_Study_Financial_Services.pdf",
                    "document_type": "Case Study",
                    "chunk_index": 0,
                    "total_chunks": 6
                },
                "relevance_score": 0.78
            }
        ]

        # Filter based on query
        relevant_docs = []
        for doc in mock_documents:
            content_lower = doc["content"].lower()
            doc_type = doc["metadata"]["document_type"].lower()

            # Check relevance
            if any(term in content_lower or term in doc_type for term in query_lower.split()):
                relevant_docs.append(doc)
            elif "cloud" in query_lower and "cloud" in content_lower:
                relevant_docs.append(doc)
            elif "proposal" in query_lower and "proposal" in doc_type:
                relevant_docs.append(doc)
            elif "sow" in query_lower and "sow" in doc_type:
                relevant_docs.append(doc)

        # If no specific matches, return top 3 by default
        if not relevant_docs:
            relevant_docs = mock_documents[:3]

        return relevant_docs
