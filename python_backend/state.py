# python_backend/state.py
from typing import List, Annotated
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    """
    Defines the state for the LangGraph agent.

    Attributes:
        messages: The list of messages in the conversation.
                  The `add_messages` function ensures new messages are appended correctly.
        response_text: A string to hold the final, formatted response from the LLM.
    """
    messages: Annotated[List[BaseMessage], add_messages]
    
    # --- ADD THIS LINE ---
    response_text: str