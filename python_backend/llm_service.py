# python_backend/llm_service.py
import os
import logging
from dotenv import load_dotenv
from openai import OpenAI
# from anthropic import Anthropic # Uncomment if using Anthropic

# Configure logging for this module
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_llm_client():
    """
    Initializes and returns an OpenAI or Anthropic client.
    Retrieves API key from environment variables (expected to be set by VS Code extension).
    """
    logger.info("LLM_SERVICE: Attempting to get LLM client.")
    
    # Load .env file for local development/testing without VS Code extension
    # In production/deployment via VS Code, the key will be passed as an env var by the extension.
    # It's good practice to call load_dotenv() defensively.
    load_dotenv() 

    # Retrieve API key securely from environment variables
    # The VS Code extension sets OPENAI_API_KEY as an environment variable for the Python process.
    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        logger.error("LLM_SERVICE: OPENAI_API_KEY environment variable not found.")
        raise ValueError("OPENAI_API_KEY not found. Please set it as an environment variable or via VS Code secrets (from extension).")
    
    logger.info("LLM_SERVICE: OpenAI API key retrieved (first 5 chars): %s*****", api_key[:5])
    try:
        client = OpenAI(api_key=api_key)
        logger.info("LLM_SERVICE: OpenAI client initialized successfully.")
        return client
    except Exception as e:
        logger.error("LLM_SERVICE: Error initializing OpenAI client: %s", e, exc_info=True)
        raise

def get_llm_model():
    """
    Returns the chosen LLM model name.
    """
    model_name = "gpt-4o-mini" # You can make this configurable via env var if needed
    logger.info("LLM_SERVICE: Using LLM model: %s", model_name)
    return model_name

# Example for Anthropic (if you decide to use it)
# def get_anthropic_llm_client():
#     logger.info("LLM_SERVICE: Attempting to get Anthropic LLM client.")
#     load_dotenv()
#     api_key = os.getenv("ANTHROPIC_API_KEY")
#     if not api_key:
#         logger.error("LLM_SERVICE: ANTHROPIC_API_KEY environment variable not found.")
#         raise ValueError("ANTHROPIC_API_KEY not found. Please set it as an environment variable.")
#     logger.info("LLM_SERVICE: Anthropic API key retrieved (first 5 chars): %s*****", api_key[:5])
#     try:
#         client = Anthropic(api_key=api_key)
#         logger.info("LLM_SERVICE: Anthropic client initialized successfully.")
#         return client
#     except Exception as e:
#         logger.error("LLM_SERVICE: Error initializing Anthropic client: %s", e, exc_info=True)
#         raise
#
# def get_anthropic_llm_model():
#     model_name = "claude-3-haiku-20240307"
#     logger.info("LLM_SERVICE: Using Anthropic LLM model: %s", model_name)
#     return model_name