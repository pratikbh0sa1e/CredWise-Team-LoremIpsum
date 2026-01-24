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

logger = logging.getLogger(__name__)


# Define state schema
class AgentState(dict):
    """State for the financial assistant graph."""
    messages: Annotated[List[BaseMessage], operator.add]
    session_id: Optional[str]
    user_id: Optional[str]


def build_graph() -> StateGraph:
# ... (omitted)
# ... lines 26-40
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
# Compile without checkpointer to ensure state is fully derived from input history (MongoDB)
# This prevents conflicts between in-memory state and persistent DB state
compiled_graph = graph.compile()


async def get_session_history(session_id: str) -> List[BaseMessage]:
# ... (omitted)
# ... lines 62-80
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
        # Use graph to handle tools and standard flow
        result = await compiled_graph.ainvoke(
            {"messages": history, "session_id": session_id, "user_id": user_id},
            config=config
        )
        
        response_messages = result.get("messages", [])
        ai_response = "No response."
        
        # Find the last AI message
        for msg in reversed(response_messages):
            if isinstance(msg, AIMessage) and msg.content:
                ai_response = msg.content
                break
        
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
    """Stream chat with session memory using the compiled graph."""
    from langchain_core.messages import HumanMessage
    from .storage import storage
    
    # Load history if not provided
    if history is None:
        history = await get_session_history(session_id)
    
    # Save user message first
    await storage.add_message(session_id, "human", message, user_id)
    
    # Prepare inputs for the graph
    inputs = {
        "messages": history + [HumanMessage(content=message)],
        "session_id": session_id,
        "user_id": user_id
    }
    
    config = {"configurable": {"thread_id": session_id}}
    
    full_response = ""
    
    try:
        # Stream events from the graph
        async for event in compiled_graph.astream_events(inputs, config=config, version="v1"):
            kind = event["event"]
            
            # Look for chat model stream events (filtering out tool outputs from streaming to user)
            if kind == "on_chat_model_stream":
                # Get chunk content
                chunk = event["data"]["chunk"]
                if hasattr(chunk, 'content') and chunk.content:
                    full_response += chunk.content
                    yield {"type": "token", "content": chunk.content, "session_id": session_id}
        
        # Save AI response after full generation
        if full_response:
             await storage.add_message(session_id, "ai", full_response, user_id)
             
        yield {"type": "end", "session_id": session_id}
        
    except Exception as e:
        logger.error(f"Streaming error: {e}")
        yield {"type": "error", "content": str(e), "session_id": session_id}
