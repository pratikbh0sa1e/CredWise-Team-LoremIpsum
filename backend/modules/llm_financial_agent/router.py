"""
Simplified API Router for AI Assistant
Feature: F015 - AI Financial Assistant

Clean, simple FastAPI router following reference patterns.
"""
import os
import uuid
import json
import logging
import tempfile
from typing import Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v2/ai-assistant", tags=["AI Assistant"])


# ==================== MODELS ====================

class ChatRequest(BaseModel):
    """Chat request model."""
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    """Chat response model."""
    success: bool
    session_id: str
    response: str


# ==================== ENDPOINTS ====================

@router.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy", "feature": "AI Financial Assistant v2"}


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user_id: str = Query("demo-user-1")
):
    """
    Send a message and get AI response.
    """
    from .langgraph_agent import chat as agent_chat
    from .rag_pipeline import rag_pipeline
    
    session_id = request.session_id or str(uuid.uuid4())
    
    try:
        # Check for RAG context
        rag_result = await rag_pipeline.query(request.message, user_id=user_id)
        
        # Prepare message with context if available
        full_message = request.message
        if rag_result.get("found"):
            context = rag_result.get("context")
            full_message = f"Context from documents:\n{context}\n\nUser question: {request.message}"
            logger.info(f"Added RAG context for {user_id}")
        
        # Get response from agent
        result = await agent_chat(full_message, session_id, user_id=user_id)
        
        return ChatResponse(
            success=True,
            session_id=session_id,
            response=result.get("response", "")
        )
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    user_id: str = Query("demo-user-1")
):
    """
    Send a message and get streaming AI response.
    """
    from .langgraph_agent import stream_chat
    from .rag_pipeline import rag_pipeline
    
    async def generate():
        try:
            session_id = request.session_id or str(uuid.uuid4())
            
            # Check for RAG context
            rag_result = await rag_pipeline.query(request.message, user_id=user_id)
            
            full_message = request.message
            if rag_result.get("found"):
                context = rag_result.get("context")
                full_message = f"Context from documents:\n{context}\n\nUser question: {request.message}"
                logger.info(f"Streaming: Added RAG context for {user_id}")
            
            # Send session info first
            yield f"data: {json.dumps({'type': 'session', 'session_id': session_id})}\n\n"
            
            # Stream response
            async for chunk in stream_chat(full_message, session_id, user_id=user_id):
                if chunk.get("type") == "token":
                    yield f"data: {json.dumps({'type': 'token', 'content': chunk.get('content')})}\n\n"
                elif chunk.get("type") == "end":
                    yield f"data: {json.dumps({'type': 'end', 'session_id': session_id})}\n\n"
                elif chunk.get("type") == "error":
                    yield f"data: {json.dumps({'type': 'error', 'content': chunk.get('content')})}\n\n"
                    
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive"
        }
    )


@router.get("/session/{session_id}")
async def get_session_history(session_id: str):
    """
    Get session history for a given session ID.
    Used for persisting chat across page refresh.
    """
    from .storage import storage
    
    try:
        session = await storage.get_session(session_id)
        
        if not session:
            return {
                "success": True,
                "session_id": session_id,
                "messages": [],
                "found": False
            }
        
        # Convert messages to frontend format
        messages = []
        for msg in session.get("messages", []):
            messages.append({
                "role": msg.get("role"),
                "content": msg.get("content"),
                "timestamp": msg.get("timestamp", "").isoformat() if hasattr(msg.get("timestamp", ""), "isoformat") else msg.get("timestamp", "")
            })
        
        return {
            "success": True,
            "session_id": session_id,
            "messages": messages,
            "found": True
        }
        
    except Exception as e:
        logger.error(f"Get session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions")
async def list_user_sessions(user_id: Optional[str] = Query("demo-user-1")):
    """
    Get all chat sessions for a user.
    Returns sessions sorted by most recent.
    """
    from .storage import storage
    
    try:
        sessions = await storage.get_user_sessions(user_id)
        return {
            "success": True,
            "sessions": sessions,
            "count": len(sessions)
        }
    except Exception as e:
        logger.error(f"List sessions error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/session/{session_id}")
async def delete_session(
    session_id: str,
    user_id: Optional[str] = Query("demo-user-1")
):
    """
    Delete a chat session.
    """
    from .storage import storage
    
    try:
        deleted = await storage.delete_session(session_id, user_id)
        return {
            "success": deleted,
            "message": "Session deleted" if deleted else "Session not found"
        }
    except Exception as e:
        logger.error(f"Delete session error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class UpdateTitleRequest(BaseModel):
    """Request model for updating session title."""
    title: str = Field(..., min_length=1, max_length=200)


@router.patch("/session/{session_id}/title")
async def update_session_title(
    session_id: str,
    request: UpdateTitleRequest
):
    """
    Update a session's title.
    """
    from .storage import storage
    
    try:
        updated = await storage.update_session_title(session_id, request.title)
        return {
            "success": updated,
            "message": "Title updated" if updated else "Session not found",
            "title": request.title if updated else None
        }
    except Exception as e:
        logger.error(f"Update session title error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    user_id: Optional[str] = Query("demo-user-1")
):
    """
    Upload a PDF document for RAG.
    """
    from .rag_pipeline import rag_pipeline
    
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files supported")
    
    try:
        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name
        
        # Process PDF
        result = await rag_pipeline.process_pdf(
            file_path=temp_path,
            user_id=user_id,
            metadata={"original_filename": file.filename}
        )
        
        # Clean up
        os.unlink(temp_path)
        
        if result.get("success"):
            return {
                "success": True,
                "filename": file.filename,
                "chunk_count": result.get("chunk_count", 0),
                "message": f"Document processed: {result.get('chunk_count')} chunks"
            }
        else:
            raise HTTPException(status_code=500, detail=result.get("error"))
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents")
async def list_documents(user_id: Optional[str] = Query("demo-user-1")):
    """
    List uploaded documents.
    """
    from .storage import storage
    
    try:
        documents = await storage.get_user_documents(user_id)
        return {
            "success": True,
            "documents": documents,
            "count": len(documents)
        }
    except Exception as e:
        logger.error(f"List documents error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
