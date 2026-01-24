"""
Checkpointer for LangGraph
Feature: F015 - AI Financial Assistant
"""
from langgraph.checkpoint.memory import MemorySaver

def get_checkpointer():
    """
    Get the checkpointer for the graph.
    Using MemorySaver for simplicity and speed.
    """
    return MemorySaver()
