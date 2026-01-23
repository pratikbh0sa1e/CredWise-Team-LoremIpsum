"""
Simplified Storage for AI Assistant
Feature: F015 - AI Financial Assistant

Uses EXISTING MongoDB collections: ai_assistant_sessions, ai_assistant_documents, vector_embeddings
"""
import os
import logging
from typing import Dict, List, Optional
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class AIStorage:
    """MongoDB storage using existing collections."""
    
    def __init__(self):
        self.client = None
        self.db = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize MongoDB connection."""
        if self._initialized:
            return
        
        mongo_url = os.environ.get('MONGODB_URL') or os.environ.get('MONGO_URL')
        if not mongo_url:
            raise ValueError("MongoDB URL not configured")
        
        self.client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
        self.db = self.client[os.environ.get('DB_NAME', 'CredWise')]
        self._initialized = True
        logger.info("AI Storage initialized (using existing collections)")
    
    # ==================== SESSION MANAGEMENT ====================
    
    async def save_session(self, session_id: str, user_id: str = None) -> str:
        """Create or update a session in ai_assistant_sessions."""
        await self.initialize()
        
        await self.db.ai_assistant_sessions.update_one(
            {"session_id": session_id},
            {
                "$set": {
                    "session_id": session_id,
                    "user_id": user_id,
                    "updated_at": datetime.now(timezone.utc)
                },
                "$setOnInsert": {
                    "created_at": datetime.now(timezone.utc),
                    "messages": []
                }
            },
            upsert=True
        )
        return session_id
    
    async def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session from ai_assistant_sessions."""
        await self.initialize()
        return await self.db.ai_assistant_sessions.find_one(
            {"session_id": session_id},
            {"_id": 0}
        )
    
    async def add_message(self, session_id: str, role: str, content: str) -> bool:
        """Add a message to session history."""
        await self.initialize()
        
        # Ensure session exists first
        await self.save_session(session_id)
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        result = await self.db.ai_assistant_sessions.update_one(
            {"session_id": session_id},
            {
                "$push": {"messages": message},
                "$set": {"updated_at": datetime.now(timezone.utc)}
            }
        )
        return result.modified_count > 0
    
    async def get_session_messages(self, session_id: str, limit: int = 20) -> List[Dict]:
        """Get recent messages from session."""
        await self.initialize()
        
        session = await self.get_session(session_id)
        if session and "messages" in session:
            return session["messages"][-limit:]
        return []
    
    # ==================== DOCUMENT MANAGEMENT ====================
    
    async def save_document(self, user_id: str, filename: str, chunk_count: int) -> str:
        """Save document metadata to ai_assistant_documents."""
        await self.initialize()
        
        doc_id = f"{user_id}_{filename}_{datetime.now().timestamp()}"
        await self.db.ai_assistant_documents.insert_one({
            "doc_id": doc_id,
            "user_id": user_id,
            "filename": filename,
            "chunk_count": chunk_count,
            "upload_date": datetime.now(timezone.utc),
            "processed": True
        })
        logger.info(f"Saved document: {filename} ({chunk_count} chunks)")
        return doc_id
    
    async def get_user_documents(self, user_id: str) -> List[Dict]:
        """Get documents from ai_assistant_documents."""
        await self.initialize()
        
        cursor = self.db.ai_assistant_documents.find(
            {"user_id": user_id},
            {"_id": 0}
        ).sort("upload_date", -1).limit(20)
        
        return await cursor.to_list(length=20)
    
    # ==================== VECTOR STORAGE ====================
    
    async def store_embeddings(self, embeddings: List[Dict]) -> int:
        """Store embeddings in vector_embeddings collection."""
        await self.initialize()
        
        if not embeddings:
            return 0
        
        result = await self.db.vector_embeddings.insert_many(embeddings)
        return len(result.inserted_ids)
    
    async def vector_search(
        self,
        query_embedding: List[float],
        user_id: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict]:
        """Vector search in vector_embeddings collection."""
        await self.initialize()
        
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "vector_index_credwise",
                    "path": "embedding",
                    "queryVector": query_embedding,
                    "numCandidates": limit * 10,
                    "limit": limit
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "content": 1,
                    "metadata": 1,
                    "user_id": 1,
                    "score": {"$meta": "vectorSearchScore"}
                }
            },
            {"$match": {"score": {"$gte": 0.4}}}
        ]
        
        # Add user filter after vectorSearch
        if user_id:
            pipeline.insert(1, {"$match": {"user_id": user_id}})
        
        try:
            cursor = self.db.vector_embeddings.aggregate(pipeline)
            return await cursor.to_list(length=limit)
        except Exception as e:
            logger.error(f"Vector search error: {e}")
            return []


# Global instance
storage = AIStorage()
