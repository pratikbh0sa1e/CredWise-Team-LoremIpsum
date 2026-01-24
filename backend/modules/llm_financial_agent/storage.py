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
    
    async def save_session(self, session_id: str, user_id: str = None, title: str = None) -> str:
        """Create or update a session in ai_assistant_sessions."""
        await self.initialize()
        
        update_doc = {
            "$set": {
                "session_id": session_id,
                "user_id": user_id,
                "updated_at": datetime.now(timezone.utc)
            },
            "$setOnInsert": {
                "created_at": datetime.now(timezone.utc),
                "messages": [],
                "title": title or "New Conversation"
            }
        }
        
        # Update title if provided (for existing sessions)
        if title:
            update_doc["$set"]["title"] = title
        
        await self.db.ai_assistant_sessions.update_one(
            {"session_id": session_id},
            update_doc,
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
    
    async def get_user_sessions(self, user_id: str, limit: int = 50) -> List[Dict]:
        """Get all sessions for a user, sorted by most recent."""
        await self.initialize()
        
        cursor = self.db.ai_assistant_sessions.find(
            {"user_id": user_id},
            {
                "_id": 0,
                "session_id": 1,
                "title": 1,
                "created_at": 1,
                "updated_at": 1,
                "messages": {"$slice": -1}  # Only last message for preview
            }
        ).sort("updated_at", -1).limit(limit)
        
        sessions = await cursor.to_list(length=limit)
        
        # Format for frontend
        result = []
        for s in sessions:
            result.append({
                "session_id": s.get("session_id"),
                "title": s.get("title", "Untitled"),
                "created_at": s.get("created_at").isoformat() if s.get("created_at") else None,
                "updated_at": s.get("updated_at").isoformat() if s.get("updated_at") else None,
                "preview": s.get("messages", [{}])[0].get("content", "")[:50] if s.get("messages") else ""
            })
        return result
    
    async def delete_session(self, session_id: str, user_id: str = None) -> bool:
        """Delete a session."""
        await self.initialize()
        
        query = {"session_id": session_id}
        if user_id:
            query["user_id"] = user_id  # Ensure user owns the session
        
        result = await self.db.ai_assistant_sessions.delete_one(query)
        return result.deleted_count > 0
    
    async def update_session_title(self, session_id: str, title: str) -> bool:
        """Update session title."""
        await self.initialize()
        
        result = await self.db.ai_assistant_sessions.update_one(
            {"session_id": session_id},
            {"$set": {"title": title}}
        )
        return result.modified_count > 0
    
    async def add_message(self, session_id: str, role: str, content: str, user_id: str = None) -> bool:
        """Add a message to session history."""
        await self.initialize()
        
        # Ensure session exists first with user_id
        await self.save_session(session_id, user_id)
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Get current session to check if this is the first message
        session = await self.get_session(session_id)
        is_first_message = not session or len(session.get("messages", [])) == 0
        
        update_doc = {
            "$push": {"messages": message},
            "$set": {"updated_at": datetime.now(timezone.utc)}
        }
        
        # Auto-generate title from first user message
        if is_first_message and role == "human":
            title = content[:50] + ("..." if len(content) > 50 else "")
            update_doc["$set"]["title"] = title
        
        result = await self.db.ai_assistant_sessions.update_one(
            {"session_id": session_id},
            update_doc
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
    
    async def save_document(self, user_id: str, filename: str, chunk_count: int, metadata: Optional[Dict] = None) -> str:
        """Save document metadata to ai_assistant_documents."""
        await self.initialize()
        
        doc_id = f"{user_id}_{filename}_{datetime.now().timestamp()}"
        document = {
            "doc_id": doc_id,
            "user_id": user_id,
            "filename": filename,
            "chunk_count": chunk_count,
            "upload_date": datetime.now(timezone.utc),
            "processed": True
        }
        
        if metadata:
            document["metadata"] = metadata
            
        await self.db.ai_assistant_documents.insert_one(document)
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
        """
        Vector search in vector_embeddings collection.
        Uses Atlas Vector Search Pre-Filtering for high efficiency.
        """
        await self.initialize()
        
        # Base vector search operator
        vector_search_op = {
            "index": "vector_index", # Default Atlas Vector Index name
            "path": "embedding",
            "queryVector": query_embedding,
            "numCandidates": limit * 20,
            "limit": limit
        }
        
        # Apply pre-filtering if user_id is provided
        if user_id:
            vector_search_op["filter"] = {"user_id": {"$eq": user_id}}
        
        pipeline = [
            {"$vectorSearch": vector_search_op},
            {
                "$project": {
                    "_id": 0,
                    "content": 1,
                    "metadata": 1,
                    "user_id": 1,
                    "score": {"$meta": "vectorSearchScore"}
                }
            }
        ]
        
        try:
            logger.info(f"🔍 Executing Vector Search (User: {user_id}, limit: {limit})")
            cursor = self.db.vector_embeddings.aggregate(pipeline)
            results = await cursor.to_list(length=limit)
            
            logger.info(f"✅ Vector search returned {len(results)} results")
            for i, r in enumerate(results):
                logger.debug(f"Result {i} score: {r.get('score')}")
            
            return results
        except Exception as e:
            logger.error(f"❌ Vector search error: {e}")
            if "index not found" in str(e).lower():
                logger.error("TIP: Ensure your Atlas Vector Search index is named 'vector_index'")
            return []


# Global instance
storage = AIStorage()
