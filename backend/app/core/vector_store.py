"""
Vector Store Manager for document indexing and retrieval.
Uses ChromaDB for vector storage and sentence-transformers for embeddings.
"""
import os
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """
    Manages document indexing and retrieval using ChromaDB.
    """

    def __init__(self):
        self.persist_dir = settings.chroma_persist_dir
        self.collection_name = settings.chroma_collection_name
        self.client: Optional[chromadb.Client] = None
        self.collection = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the vector store and create collection."""
        try:
            # Create persist directory if it doesn't exist
            os.makedirs(self.persist_dir, exist_ok=True)

            # Initialize ChromaDB client
            self.client = chromadb.PersistentClient(
                path=self.persist_dir,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )

            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "Sales enablement documents"}
            )

            self._initialized = True
            logger.info(f"Vector store initialized with collection: {self.collection_name}")
            logger.info(f"Current document count: {self.collection.count()}")

        except Exception as e:
            logger.error(f"Failed to initialize vector store: {e}")
            raise

    async def index_documents(self, documents_dir: str) -> int:
        """
        Index all PDF documents in the specified directory.

        Args:
            documents_dir: Path to directory containing PDFs

        Returns:
            Number of documents indexed
        """
        if not self._initialized:
            await self.initialize()

        documents_path = Path(documents_dir)
        if not documents_path.exists():
            logger.warning(f"Documents directory does not exist: {documents_dir}")
            return 0

        indexed_count = 0
        pdf_files = list(documents_path.glob("*.pdf")) + list(documents_path.glob("*.txt"))

        for file_path in pdf_files:
            try:
                # Extract text from document
                text_content = await self._extract_text(file_path)
                if not text_content:
                    continue

                # Chunk the text
                chunks = self._chunk_text(text_content, chunk_size=1000, overlap=200)

                # Add to collection
                for i, chunk in enumerate(chunks):
                    doc_id = f"{file_path.stem}_{i}"

                    # Check if already exists
                    existing = self.collection.get(ids=[doc_id])
                    if existing and existing['ids']:
                        continue

                    self.collection.add(
                        documents=[chunk],
                        ids=[doc_id],
                        metadatas=[{
                            "source": file_path.name,
                            "document_type": self._detect_document_type(file_path.name),
                            "chunk_index": i,
                            "total_chunks": len(chunks)
                        }]
                    )

                indexed_count += 1
                logger.info(f"Indexed document: {file_path.name} ({len(chunks)} chunks)")

            except Exception as e:
                logger.error(f"Failed to index {file_path.name}: {e}")
                continue

        logger.info(f"Indexing complete. Total documents indexed: {indexed_count}")
        return indexed_count

    async def search(
        self,
        query: str,
        n_results: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant documents.

        Args:
            query: Search query
            n_results: Maximum number of results
            filter_dict: Optional metadata filters

        Returns:
            List of search results with content and metadata
        """
        if not self._initialized:
            await self.initialize()

        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=filter_dict
            )

            formatted_results = []
            if results and results['documents']:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        "content": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "distance": results['distances'][0][i] if results['distances'] else None,
                        "relevance_score": 1 - (results['distances'][0][i] if results['distances'] else 0)
                    })

            return formatted_results

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

    async def list_documents(self) -> List[Dict[str, Any]]:
        """List all indexed documents."""
        if not self._initialized:
            await self.initialize()

        try:
            # Get all documents from collection
            all_docs = self.collection.get()

            # Group by source document
            documents = {}
            for i, doc_id in enumerate(all_docs['ids']):
                metadata = all_docs['metadatas'][i]
                source = metadata.get('source', 'unknown')

                if source not in documents:
                    documents[source] = {
                        "name": source,
                        "type": metadata.get('document_type', 'unknown'),
                        "chunks": 0
                    }
                documents[source]["chunks"] += 1

            return list(documents.values())

        except Exception as e:
            logger.error(f"Failed to list documents: {e}")
            return []

    async def _extract_text(self, file_path: Path) -> str:
        """Extract text content from a file."""
        try:
            if file_path.suffix.lower() == '.pdf':
                # Try to use PyPDF2 for PDF extraction
                try:
                    import PyPDF2
                    text = ""
                    with open(file_path, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        for page in reader.pages:
                            text += page.extract_text() or ""
                    return text
                except ImportError:
                    logger.warning("PyPDF2 not installed, using fallback for PDFs")
                    return ""
            else:
                # Plain text file
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()

        except Exception as e:
            logger.error(f"Failed to extract text from {file_path}: {e}")
            return ""

    def _chunk_text(
        self,
        text: str,
        chunk_size: int = 1000,
        overlap: int = 200
    ) -> List[str]:
        """Split text into overlapping chunks."""
        if not text:
            return []

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + chunk_size

            # Try to break at sentence boundary
            if end < text_length:
                last_period = text.rfind('.', start, end)
                if last_period > start + chunk_size // 2:
                    end = last_period + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - overlap

        return chunks

    def _detect_document_type(self, filename: str) -> str:
        """Detect document type from filename."""
        filename_lower = filename.lower()

        if 'sow' in filename_lower or 'statement_of_work' in filename_lower:
            return 'SOW'
        elif 'proposal' in filename_lower:
            return 'Proposal'
        elif 'service' in filename_lower and 'offering' in filename_lower:
            return 'Service Offering'
        elif 'solution' in filename_lower and 'accelerator' in filename_lower:
            return 'Solution Accelerator'
        elif 'case_study' in filename_lower or 'casestudy' in filename_lower:
            return 'Case Study'
        elif 'playbook' in filename_lower:
            return 'Playbook'
        else:
            return 'General'

    async def delete_collection(self) -> None:
        """Delete the entire collection."""
        if self.client and self.collection:
            self.client.delete_collection(self.collection_name)
            logger.info(f"Deleted collection: {self.collection_name}")

    def reset(self) -> None:
        """Reset the vector store."""
        if self.client:
            self.client.reset()
            self._initialized = False
            logger.info("Vector store reset")
