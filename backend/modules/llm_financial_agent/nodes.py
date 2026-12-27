"""
LangGraph Nodes for Financial Assistant
Feature: F015 - AI Financial Assistant

Clean, simple node architecture following reference patterns.
"""
import os
import logging
from typing import Dict, Any, Optional

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from dotenv import load_dotenv

from .tools import tools

load_dotenv()
logger = logging.getLogger(__name__)

# Initialize LLM via factory (Gemini primary, Groq fallback)
from services.llm_factory import get_llm_with_tools, invoke_with_fallback, LLM_PROVIDER

llm_with_tools, _active_provider = get_llm_with_tools(tools)
logger.info(f"AI Assistant using provider: {_active_provider}")

# Flag to track if LLM is warmed up
_llm_warmed_up = False

async def warmup_llm():
    """Pre-warm the LLM connection to reduce first-query latency."""
    global _llm_warmed_up
    if _llm_warmed_up:
        logger.info("LLM already warmed up")
        return True

    try:
        import asyncio
        logger.info(f"🔥 Warming up LLM ({_active_provider})...")
        test_message = HumanMessage(content="Hello")
        # 10s timeout — don't block startup if API key is missing/wrong
        await asyncio.wait_for(
            invoke_with_fallback(llm_with_tools, [test_message]),
            timeout=10.0
        )
        _llm_warmed_up = True
        logger.info(f"✅ LLM warmed up ({_active_provider})")
        return True
    except Exception as e:
        logger.warning(f"⚠️ LLM warmup skipped (will work on first request): {e}")
        return False

# System prompt for the financial assistant
SYSTEM_PROMPT = """You are CredWise AI, a helpful financial assistant for Indian users.

CRITICAL RULES:
1. NEVER show raw JSON, tool outputs, or technical data to the user
2. Keep answers SHORT and DIRECT - 2-4 sentences for simple questions
3. Only give detailed responses when user explicitly asks
4. Use bullet points sparingly, only when listing multiple items

AVAILABLE TOOLS:
- `emi_calculator` - Calculate EMI
- `loan_info` - Get loan types
- `credit_guidance` - Credit advice
- `web_search` - Search news
- `financial_rag_tool` - Query document CONTENT
- `list_docs` - Check WHAT documents are uploaded

RESPONSE STYLE:
- Be friendly and professional
- Use ₹ for Indian currency

When user asks "What document did I upload?" or "Do you see my files?", use `list_docs` first.
When user asks about the *details* or *content* of their documents, use `financial_rag_tool`."""


async def chat_node(state: Dict[str, Any], config: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Main chat node - handles user messages with LLM + tools.
    """
    session_id = state.get("session_id", "unknown")
    logger.info(f"chat_node called for session {session_id}")
    
    # Build message list with system prompt
    system_message = SystemMessage(content=SYSTEM_PROMPT)
    messages = state.get("messages", [])
    all_messages = [system_message] + messages
    
    try:
        response = await invoke_with_fallback(llm_with_tools, all_messages, config=config)
        return {"messages": [response]}
        
    except Exception as e:
        logger.error(f"Chat node error: {e}")
        error_msg = AIMessage(content="I encountered an error. Please try again.")
        return {"messages": [error_msg]}


async def tool_node(state: Dict[str, Any], config: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Execute tool calls from the LLM.
    """
    from langchain_core.messages import ToolMessage
    
    messages = state.get("messages", [])
    if not messages:
        return {"messages": []}
    
    last_message = messages[-1]
    user_id = state.get("user_id", "demo-user-1")
    
    # Check for tool calls
    if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
        return {"messages": []}
    
    tool_results = []
    tools_by_name = {t.name: t for t in tools}
    
    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        
        # Always enforce authenticated user_id for tenant-scoped tools (prevents prompt-injection IDOR)
        if tool_name in ["financial_rag_tool", "list_docs"]:
            tool_args["user_id"] = user_id
            
        logger.info(f"Executing tool: {tool_name} with args: {tool_args}")
        
        try:
            if tool_name in tools_by_name:
                # Use ainvoke for async tools
                result = await tools_by_name[tool_name].ainvoke(tool_args)
            else:
                result = f"Unknown tool: {tool_name}"
        except Exception as e:
            logger.error(f"Tool error: {e}")
            result = f"Tool error: {str(e)}"
        
        tool_results.append(
            ToolMessage(content=str(result), tool_call_id=tool_call["id"])
        )
    
    return {"messages": tool_results}


def should_continue(state: Dict[str, Any]) -> str:
    """
    Decide whether to continue with tools or end.
    
    Returns:
        "tool_node" if there are tool calls, "end" otherwise
    """
    messages = state.get("messages", [])
    if not messages:
        return "end"
    
    last_message = messages[-1]
    
    # If there are tool calls, continue to tool_node
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tool_node"
    
    return "end"
