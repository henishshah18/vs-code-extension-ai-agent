# python_backend/main.py
import sys
print("PYTHON SANITY CHECK: main.py has started.", file=sys.stderr)
sys.stderr.flush() # Ensure this message is sent immediately
import json
import logging
from .agent import VSAgent # Correct relative import

# Configure logging for the main script
# Log messages will be sent to sys.stderr, which VS Code captures in its Output channel
logging.basicConfig(
    level=logging.DEBUG, # Set to logging.DEBUG for more verbose output
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr # Direct logs to stderr
)
logger = logging.getLogger(__name__)

def main():
    """
    Main entry point for the Python backend process.
    Handles communication with the VS Code extension via stdin/stdout.
    """
    logger.info("MAIN: Python backend started. Waiting for messages from VS Code extension...")

    try:
        agent = VSAgent()
        logger.info("MAIN: VSAgent instance created successfully.")
    except Exception as e:
        logger.critical("MAIN: Failed to initialize VSAgent. Exiting. Error: %s", e, exc_info=True)
        # Send error message back to the extension
        send_to_vscode({"command": "receiveMessage", "text": f"Agent startup failed: {e}", "sender": "error"})
        sys.exit(1) # Exit with an error code

    # Simple in-memory conversation history for Day 1
    # This will be lost if the Python process restarts.
    # For persistence, you'd need to load/save this history.
    conversation_history = []
    logger.info("MAIN: Conversation history initialized (in-memory).")

    while True:
        try:
            logger.debug("MAIN: Waiting for next line from stdin...")
            line = sys.stdin.readline() # Read a line from stdin (sent by VS Code extension)
            if not line:
                # If readline returns empty string, stdin might be closed or EOF.
                # For a persistent process, this usually means the pipe broke.
                logger.warning("MAIN: Received empty line from stdin. Assuming stdin closed or EOF. Breaking loop.")
                break # Exit the loop and terminate the process
            
            message_json = line.strip() # Remove newline character
            logger.info("MAIN: Received raw message from stdin: '%s'", message_json)

            if not message_json:
                logger.debug("MAIN: Received empty stripped message. Skipping.")
                continue # Skip empty messages

            try:
                # Parse the incoming JSON message from the VS Code extension
                parsed_message = json.loads(message_json)
                logger.debug("MAIN: Parsed message from stdin: %s", parsed_message)

                command = parsed_message.get('command')
                text = parsed_message.get('text')

                if command == 'process_message':
                    if not text:
                        logger.warning("MAIN: 'process_message' command received but 'text' field is empty. Skipping.")
                        send_to_vscode({"command": "receiveMessage", "text": "Received empty message.", "sender": "error"})
                        continue

                    logger.info("MAIN: Processing user message: '%s'", text)
                    
                    # Send typing indicator BEFORE calling the LLM
                    send_to_vscode({"command": "showTyping"})
                    logger.debug("MAIN: Sent 'showTyping' command to VS Code.")

                    # Invoke the LangGraph agent
                    response = agent.invoke_agent(text, conversation_history)
                    logger.info("MAIN: Agent responded. Response length: %d", len(response))

                    # Update in-memory history
                    conversation_history.append({'role': 'user', 'content': text})
                    conversation_history.append({'role': 'assistant', 'content': response})
                    logger.debug("MAIN: Conversation history updated.")

                    # Send the agent's response back to the VS Code extension
                    send_to_vscode({
                        "command": "receiveMessage",
                        "text": response,
                        "sender": "bot"
                    })
                    logger.debug("MAIN: Sent 'receiveMessage' with bot response to VS Code.")

                    # Send hide typing indicator AFTER receiving LLM response and sending it
                    send_to_vscode({"command": "hideTyping"})
                    logger.debug("MAIN: Sent 'hideTyping' command to VS Code.")
                    
                else:
                    logger.warning("MAIN: Unknown command received: '%s'", command)
                    send_to_vscode({"command": "receiveMessage", "text": f"Unknown command: {command}", "sender": "error"})

            except json.JSONDecodeError as e:
                logger.error("MAIN: JSON decoding error on stdin input: %s. Raw input: '%s'", e, message_json, exc_info=True)
                send_to_vscode({"command": "receiveMessage", "text": f"Backend Error: Invalid JSON input: {e}", "sender": "error"})
            except Exception as e:
                logger.critical("MAIN: Unhandled error during message processing: %s", e, exc_info=True)
                send_to_vscode({"command": "receiveMessage", "text": f"Internal Agent Error: {e}", "sender": "error"})

        except Exception as e:
            logger.critical("MAIN: Fatal error in main loop (outside specific message handling): %s", e, exc_info=True)
            # This is a broader catch, might indicate issues with stdin/stdout itself
            send_to_vscode({"command": "receiveMessage", "text": f"Critical Backend Failure: {e}", "sender": "error"})
            break # Exit loop on critical failure

    logger.info("MAIN: Python backend shutting down.")
    sys.exit(0) # Exit cleanly

def send_to_vscode(message: dict):
    """
    Sends a JSON message to the VS Code extension via stdout.
    """
    try:
        json_message = json.dumps(message)
        sys.stdout.write(json_message + '\n')
        sys.stdout.flush() # Crucial to send the message immediately
        logger.debug("MAIN: Sent message to stdout: %s", json_message)
    except Exception as e:
        logger.error("MAIN: Failed to send message to VS Code via stdout: %s. Message: %s", e, message, exc_info=True)

if __name__ == "__main__":
    main()