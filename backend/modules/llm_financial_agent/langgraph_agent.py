"""
LangGraph Agent for Financial Assistant
Feature: F015 - AI Financial Assistant

Simple graph with session memory using existing MongoDB collections.
"""
import logging
from typing import Dict, List, Optional, Any, Annotated
import operator

from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from .nodes import chat_node, tool_node, should_continue
from .checkpointer import get_checkpointer

logger = logging.getLogger(__name__)


# Define state schema
class AgentState(dict):
    """State for the financial assistant graph."""
    messages: Annotated[List[BaseMessage], operator.add]
    session_id: Optional[str]


def build_graph() -> StateGraph:
    """Build the LangGraph for the financial assistant."""
    graph = StateGraph(AgentState)
    
    graph.add_node("chat_node", chat_node)
    graph.add_node("tool_node", tool_node)
    graph.set_entry_point("chat_node")
    
    graph.add_conditional_edges(
        "chat_node",
        should_continue,
        {"tool_node": "tool_node", "end": END}
    )
    
    graph.add_edge("tool_node", "chat_node")
    
    return graph


# Build and compile
graph = build_graph()
compiled_graph = graph.compile(checkpointer=get_checkpointer())


async def get_session_history(session_id: str) -> List[BaseMessage]:
    """Load conversation history from ai_assistant_sessions."""
    from .storage import storage
    
    try:
        messages_data = await storage.get_session_messages(session_id, limit=20)
        
        messages = []
        for msg in messages_data:
            content = msg.get("content", "")
            if msg.get("role") == "human":
                messages.append(HumanMessage(content=content))
            else:
                messages.append(AIMessage(content=content))
        
        return messages
    except Exception as e:
        logger.error(f"Error loading history: {e}")
        return []


async def chat(
    message: str,
    session_id: str,
    user_id: str = "demo-user-1",
    history: Optional[List[BaseMessage]] = None
) -> Dict[str, Any]:
    """Process a chat message with memory."""
    from .storage import storage
    
    # Load history if not provided
    if history is None:
        history = await get_session_history(session_id)
    
    history.append(HumanMessage(content=message))
    
    config = {"configurable": {"thread_id": session_id}}
    
    try:
        result = await compiled_graph.ainvoke(
            {"messages": history, "session_id": session_id},
            config=config
        )
        
        response_messages = result.get("messages", [])
        ai_response = response_messages[-1].content if response_messages else "No response."
        
        # Save to MongoDB
        await storage.add_message(session_id, "human", message, user_id)
        await storage.add_message(session_id, "ai", ai_response, user_id)
        
        return {"session_id": session_id, "response": ai_response}
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return {"session_id": session_id, "response": "Error. Please try again."}


async def stream_chat(
    message: str,
    session_id: str,
    user_id: str = "demo-user-1",
    history: Optional[List[BaseMessage]] = None
):
    """Stream chat with session memory."""
    from langchain_core.messages import SystemMessage
    from .nodes import SYSTEM_PROMPT, llm
    from .storage import storage
    
    # Load history if not provided
    if history is None:
        history = await get_session_history(session_id)
    
    history.append(HumanMessage(content=message))
    
    # Build messages
    system_message = SystemMessage(content=SYSTEM_PROMPT)
    all_messages = [system_message] + history
    
    try:
        # Save user message
        await storage.add_message(session_id, "human", message, user_id)
        
        # Stream response
        full_response = ""
        async for chunk in llm.astream(all_messages):
            if hasattr(chunk, 'content') and chunk.content:
                full_response += chunk.content
                yield {"type": "token", "content": chunk.content, "session_id": session_id}
        
        # Save AI response
        await storage.add_message(session_id, "ai", full_response, user_id)
        
        yield {"type": "end", "session_id": session_id}
        
    except Exception as e:
        logger.error(f"Streaming error: {e}")
        yield {"type": "error", "content": str(e), "session_id": session_id}
