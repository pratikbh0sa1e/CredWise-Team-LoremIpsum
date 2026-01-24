"""
Simplified RAG Pipeline
Feature: F015 - AI Financial Assistant

Clean, simple RAG implementation.
"""
import os
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class RAGPipeline:
    """Simple RAG pipeline for document processing and querying."""
    
    def __init__(self):
        self.embeddings = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=150,
            separators=["\n\n", "\n", ".", " ", ""]
        )
        self._initialized = False
    
    def initialize(self):
        """Initialize embeddings model."""
        if self._initialized:
            return
        
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        self._initialized = True
        logger.info("RAG Pipeline initialized")
    
    async def process_pdf(
        self,
        file_path: str,
        user_id: str,
        metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Process a PDF file and store embeddings.
        
        Args:
            file_path: Path to PDF file
            user_id: Owner of the document
            metadata: Optional additional metadata
            
        Returns:
            Processing result with chunk count
        """
        self.initialize()
        
        try:
            from pypdf import PdfReader
            from .storage import storage
            
            # Read PDF
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
            
            if not text.strip():
                logger.warning(f"⚠️ No text found in PDF: {file_path}")
                return {"success": False, "error": "No text found in PDF"}
            
            logger.info(f"📄 Extracted {len(text)} characters from {file_path}")
            
            # Determine dynamic chunking strategy based on page count
            page_count = len(reader.pages)
            
            # Dynamic strategy: Larger documents get larger chunks to maintain context
            if page_count > 50:
                dynamic_chunk_size = 2000
                dynamic_overlap = 200
                strategy = "large_document"
            elif page_count > 20:
                dynamic_chunk_size = 1200
                dynamic_overlap = 150
                strategy = "medium_document"
            else:
                dynamic_chunk_size = 800  # Default
                dynamic_overlap = 100
                strategy = "standard"
                
            logger.info(f"Using {strategy} chunking strategy for {page_count} pages (size: {dynamic_chunk_size})")
            
            # Create dynamic splitter
            dynamic_splitter = RecursiveCharacterTextSplitter(
                chunk_size=dynamic_chunk_size,
                chunk_overlap=dynamic_overlap,
                separators=["\n\n", "\n", ".", " ", ""]
            )
            
            # Split into chunks
            chunks = dynamic_splitter.split_text(text)
            logger.info(f"✂️ Split into {len(chunks)} chunks")
            
            # Create embeddings and store
            filename = metadata.get("original_filename", os.path.basename(file_path))
            embeddings_to_store = []
            
            for idx, chunk_text in enumerate(chunks):
                # logger.info(f"Embedding chunk {idx}...")
                embedding = self.embeddings.embed_query(chunk_text)
                embeddings_to_store.append({
                    "user_id": user_id,
                    "content": chunk_text,
                    "embedding": embedding,
                    "metadata": {
                        "filename": filename,
                        "chunk_index": idx,
                        "strategy": strategy,
                        "total_pages": page_count
                    },
                    "created_at": datetime.now(timezone.utc)
                })
            
            # Store in MongoDB
            stored_count = await storage.store_embeddings(embeddings_to_store)
            
            # Save document metadata including strategy info
            doc_metadata = {
                "page_count": page_count,
                "strategy": strategy,
                "chunk_size": dynamic_chunk_size,
                "file_size_bytes": len(text)
            }
            if metadata:
                doc_metadata.update(metadata)
                
            await storage.save_document(user_id, filename, len(chunks), metadata=doc_metadata)
            
            logger.info(f"✅ Processed PDF: {filename}, {len(chunks)} chunks stored.")
            
            return {
                "success": True,
                "chunk_count": len(chunks),
                "embeddings_stored": stored_count,
                "strategy": strategy
            }
            
        except Exception as e:
            logger.error(f"❌ PDF processing error: {e}")
            return {"success": False, "error": str(e)}
    
    async def query(
        self,
        question: str,
        user_id: Optional[str] = None,
        limit: int = 5
    ) -> Dict[str, Any]:
        """
        Query documents using semantic search.
        
        Args:
            question: User's question
            user_id: Optional user filter
            limit: Max results
            
        Returns:
            Context from relevant documents
        """
        self.initialize()
        
        try:
            from .storage import storage
            
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(question)
            
            # Search MongoDB
            results = await storage.vector_search(
                query_embedding=query_embedding,
                user_id=user_id,
                limit=limit
            )
            
            if not results:
                return {
                    "success": True,
                    "found": False,
                    "context": None
                }
            
            # Combine chunks into context
            context = "\n\n---\n\n".join([r.get("content", "") for r in results])
            
            return {
                "success": True,
                "found": True,
                "context": context,
                "chunk_count": len(results)
            }
            
        except Exception as e:
            logger.error(f"Query error: {e}")
            return {"success": False, "error": str(e)}


# Global instance
rag_pipeline = RAGPipeline()
