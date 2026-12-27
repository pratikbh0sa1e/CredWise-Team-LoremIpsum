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

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v2/ai-assistant", tags=["AI Assistant"])
_security = HTTPBearer()
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


async def _require_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_security),
) -> dict:
    """Authenticate caller using server.py's get_current_user."""
    import sys
    backend_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if backend_root not in sys.path:
        sys.path.insert(0, backend_root)
    from server import get_current_user  # type: ignore
    return await get_current_user(credentials)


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
    current_user: dict = Depends(_require_current_user),
):
    """
    Send a message and get AI response.
    """
    from .langgraph_agent import chat as agent_chat
    from .rag_pipeline import rag_pipeline

    user_id = str(current_user["id"])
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
        raise HTTPException(status_code=500, detail="Failed to generate AI response")


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: dict = Depends(_require_current_user),
):
    """
    Send a message and get streaming AI response.
    """
    from .langgraph_agent import stream_chat
    from .rag_pipeline import rag_pipeline

    user_id = str(current_user["id"])
    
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
                    yield f"data: {json.dumps({'type': 'error', 'content': 'An error occurred while generating the response.'})}\n\n"
                    
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'content': 'An error occurred while generating the response.'})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive"
        }
    )


@router.get("/session/{session_id}")
async def get_session_history(
    session_id: str,
    current_user: dict = Depends(_require_current_user),
):
    """
    Get session history for a given session ID.
    Used for persisting chat across page refresh.
    """
    from .storage import storage

    user_id = str(current_user["id"])
    
    try:
        session = await storage.get_session(session_id)
        
        if not session:
            return {
                "success": True,
                "session_id": session_id,
                "messages": [],
                "found": False
            }

        if session.get("user_id") and str(session.get("user_id")) != user_id:
            raise HTTPException(status_code=403, detail="Not authorized to access this session")
        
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
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get session error: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve session history")


@router.get("/sessions")
async def list_user_sessions(
    current_user: dict = Depends(_require_current_user),
):
    """
    Get all chat sessions for the authenticated user.
    Returns sessions sorted by most recent.
    """
    from .storage import storage

    user_id = str(current_user["id"])
    
    try:
        sessions = await storage.get_user_sessions(user_id)
        return {
            "success": True,
            "sessions": sessions,
            "count": len(sessions)
        }
    except Exception as e:
        logger.error(f"List sessions error: {e}")
        raise HTTPException(status_code=500, detail="Failed to list sessions")


@router.delete("/session/{session_id}")
async def delete_session(
    session_id: str,
    current_user: dict = Depends(_require_current_user),
):
    """
    Delete a chat session owned by the authenticated user.
    """
    from .storage import storage

    user_id = str(current_user["id"])
    
    try:
        deleted = await storage.delete_session(session_id, user_id)
        return {
            "success": deleted,
            "message": "Session deleted" if deleted else "Session not found"
        }
    except Exception as e:
        logger.error(f"Delete session error: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete session")


class UpdateTitleRequest(BaseModel):
    """Request model for updating session title."""
    title: str = Field(..., min_length=1, max_length=200)


@router.patch("/session/{session_id}/title")
async def update_session_title(
    session_id: str,
    request: UpdateTitleRequest,
    current_user: dict = Depends(_require_current_user),
):
    """
    Update a session's title if owned by the authenticated user.
    """
    from .storage import storage

    user_id = str(current_user["id"])
    
    try:
        session = await storage.get_session(session_id)
        if not session:
            return {
                "success": False,
                "message": "Session not found",
                "title": None
            }
        if session.get("user_id") and str(session.get("user_id")) != user_id:
            raise HTTPException(status_code=403, detail="Not authorized to modify this session")

        updated = await storage.update_session_title(session_id, request.title)
        return {
            "success": updated,
            "message": "Title updated" if updated else "Session not found",
            "title": request.title if updated else None
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update session title error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update session title")


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(_require_current_user),
):
    """
    Upload a PDF document for RAG (max 10 MB).
    """
    from .rag_pipeline import rag_pipeline

    user_id = str(current_user["id"])
    
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files supported")

    temp_path = None
    try:
        content = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File too large (max 10 MB)")

        # Save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            temp_file.write(content)
            temp_path = temp_file.name
        
        # Process PDF
        result = await rag_pipeline.process_pdf(
            file_path=temp_path,
            user_id=user_id,
            metadata={"original_filename": file.filename}
        )
        
        if result.get("success"):
            return {
                "success": True,
                "filename": file.filename,
                "chunk_count": result.get("chunk_count", 0),
                "message": f"Document processed: {result.get('chunk_count')} chunks"
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to process document")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload document")
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except OSError:
                pass


@router.get("/documents")
async def list_documents(
    current_user: dict = Depends(_require_current_user),
):
    """
    List uploaded documents for the authenticated user.
    """
    from .storage import storage

    user_id = str(current_user["id"])
    
    try:
        documents = await storage.get_user_documents(user_id)
        return {
            "success": True,
            "documents": documents,
            "count": len(documents)
        }
    except Exception as e:
        logger.error(f"List documents error: {e}")
        raise HTTPException(status_code=500, detail="Failed to list documents")
