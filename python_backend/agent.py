# python_backend/agent.py
import sys
print("PYTHON SANITY CHECK: agent.py is being imported.", file=sys.stderr)
sys.stderr.flush()
import logging
from typing import List
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI # or ChatAnthropic
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages # This is important for Annotated type in State
from .state import AgentState # Relative import
from dotenv import load_dotenv
import os
load_dotenv() # Load environment variables from .env file if needed

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# from .llm_service import get_llm_client, get_llm_model # Relative import

# Configure logging for this module
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class VSAgent:
    """
    Implements the LangGraph agent for the VS Code AI Assistant.
    """
    def __init__(self):
        logger.info("AGENT: Initializing VSAgent.")
        try:
            self.llm_model = 'gpt-4o-mini'
            self.llm = ChatOpenAI(model=self.llm_model, api_key=OPENAI_API_KEY, temperature=0.7)
            logger.info("AGENT: LLM (OpenAI) initialized with model: %s", self.llm_model)
            # For Anthropic:
            # self.llm = ChatAnthropic(model=self.llm_model, anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"))

            self.graph = self._build_graph()
            logger.info("AGENT: LangGraph workflow compiled successfully.")
        except Exception as e:
            logger.critical("AGENT: Failed to initialize VSAgent: %s", e, exc_info=True)
            raise

    def _build_graph(self):
        """
        Builds the LangGraph StateGraph for the agent.
        Current structure: Input -> LLM -> Response (END)
        """
        logger.info("AGENT: Building LangGraph workflow.")
        workflow = StateGraph(AgentState)

        # Define nodes
        # Each node is a function that takes the current state and returns updates to the state.
        workflow.add_node("llm_node", self.call_llm)
        logger.debug("AGENT: Added 'llm_node' to workflow.")

        workflow.add_node("response_formatter", self.format_response) # Node to extract final response
        logger.debug("AGENT: Added 'response_formatter' to workflow.")

        # Set entry point
        workflow.set_entry_point("llm_node")
        logger.debug("AGENT: Entry point set to 'llm_node'.")

        # Define edges (transitions between nodes)
        workflow.add_edge("llm_node", "response_formatter") # After LLM call, go to response formatter
        logger.debug("AGENT: Edge defined: llm_node -> response_formatter.")

        workflow.add_edge("response_formatter", END) # After formatting, the graph ends
        logger.debug("AGENT: Edge defined: response_formatter -> END.")

        logger.info("AGENT: LangGraph workflow definition complete. Compiling graph.")
        return workflow.compile()

    def call_llm(self, state: AgentState):
        """
        LangGraph node: Calls the LLM with the current conversation history from the state.
        """
        logger.info("AGENT: Entering 'call_llm' node.")
        messages = state["messages"]
        logger.debug("AGENT: Messages sent to LLM: %s", messages)

        # Define the system prompt and combine with conversation history
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a helpful AI assistant specialized in VS Code and programming. Provide concise and relevant answers, especially about code, debugging, and VS Code features. Keep responses clear and actionable."),
            *messages # Unpack existing messages (HumanMessage, AIMessage instances)
        ])
        logger.debug("AGENT: ChatPromptTemplate created with %d messages.", len(messages))

        chain = prompt | self.llm
        logger.debug("AGENT: LLM chain created.")

        try:
            print("AGENT_DEBUG: About to invoke LLM chain...", file=sys.stderr)
            sys.stderr.flush() # Ensure it prints immediately
            response = chain.invoke({"messages": messages}) # Pass messages again for chain context
            logger.info("AGENT: LLM invoked successfully. Raw response received.")
            logger.debug("AGENT: LLM Raw Response content: %s", response.content)
            print("AGENT_DEBUG: LLM chain invocation complete.", file=sys.stderr)
            sys.stderr.flush()
            logger.info("AGENT: LLM invoked successfully. Raw response received.")
            logger.debug("AGENT: LLM Raw Response content: %s", response.content)
            # LangGraph expects updates to the state. Add the AI's response to messages.
            return {"messages": [response]}
        except Exception as e:
            logger.error("AGENT: Error during LLM invocation in 'call_llm' node: %s", e, exc_info=True)
            # Propagate error or return an error message to the state
            return {"messages": [AIMessage(content=f"An error occurred while communicating with the AI: {e}")]}


    def format_response(self, state: AgentState):
        """
        LangGraph node: Extracts the last AI message from the state for final output.
        """
        logger.info("AGENT: Entering 'response_formatter' node.")
        messages = state["messages"]
        if not messages:
            logger.warning("AGENT: No messages found in state during response formatting.")
            return {"response_text": "No response generated."}

        last_message = messages[-1]
        logger.debug("AGENT: Last message in state: %s (Type: %s)", last_message, type(last_message))

        if isinstance(last_message, AIMessage):
            response_text = last_message.content
            logger.info("AGENT: Formatted response text: %s", response_text)
            return {"response_text": response_text}
        else:
            error_msg = f"Last message is not an AIMessage. Type: {type(last_message)}. Content: {last_message.content}"
            logger.error("AGENT: %s", error_msg)
            return {"response_text": f"Error: Agent did not produce a valid AI response. {error_msg}"}


    def invoke_agent(self, user_message: str, history: List[dict] = None):
        """
        Invokes the LangGraph agent with a new user message and optional conversation history.

        Args:
            user_message (str): The new message from the user.
            history (List[dict], optional): Previous conversation history.
                                            Each dict should be {'role': 'user'/'assistant', 'content': 'text'}.
                                            Defaults to None.

        Returns:
            str: The AI's response message.
        """
        logger.info("AGENT: Invoking agent with new user message.")
        logger.debug("AGENT: User message: '%s', Initial history length: %d", user_message, len(history) if history else 0)

        initial_messages: List[BaseMessage] = []
        if history:
            for i, msg in enumerate(history):
                try:
                    if msg['role'] == 'user':
                        initial_messages.append(HumanMessage(content=msg['content']))
                    elif msg['role'] == 'assistant':
                        initial_messages.append(AIMessage(content=msg['content']))
                    else:
                        logger.warning("AGENT: Unknown role in history: %s. Skipping message.", msg.get('role', 'N/A'))
                except KeyError as e:
                    logger.error("AGENT: Malformed history message (missing key '%s'): %s", e, msg, exc_info=True)
            logger.debug("AGENT: %d messages converted from history.", len(initial_messages))

        # Add the current user message to the initial messages
        initial_messages.append(HumanMessage(content=user_message))
        logger.debug("AGENT: Current user message added to initial_messages.")

        # The initial state for LangGraph invocation
        inputs = {"messages": initial_messages}
        logger.debug("AGENT: Initial LangGraph inputs: %s", inputs)

        try:
            # Invoke the graph. This will run through the defined nodes.
            # The result will be the final state of the graph.
            result = self.graph.invoke(inputs)
            logger.info("AGENT: LangGraph invocation complete.")
            logger.debug("AGENT: Final graph state result: %s", result)

            # Extract the final response text from the result
            if "response_text" in result:
                final_response = result["response_text"]
                logger.info("AGENT: Extracted final response: '%s'", final_response)
                return final_response
            else:
                logger.error("AGENT: 'response_text' not found in final graph state result.")
                return "I couldn't generate a response. No final response text found."

        except Exception as e:
            logger.critical("AGENT: Fatal error during LangGraph invocation: %s", e, exc_info=True)
            return f"An unrecoverable error occurred in the AI agent: {e}"