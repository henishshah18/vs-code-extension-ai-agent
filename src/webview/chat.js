// src/webview/chat.js
// This should be the full content of your file.

// Acquire the VS Code API for webview communication. This must be called exactly once.
const vscode = acquireVsCodeApi();

// Get references to DOM elements
const chatInput = document.getElementById('chat-input');
const sendButton = document.getElementById('send-button');
const messagesDiv = document.getElementById('messages');

let typingIndicator = null; // Variable to hold the typing indicator element

/**
 * Adds a message bubble to the chat interface.
 * @param {string} text The text content of the message.
 * @param {'user' | 'bot' | 'error'} sender The sender of the message.
 */
function addMessage(text, sender) {
    // Remove typing indicator if present before adding a new message
    if (typingIndicator) {
        messagesDiv.removeChild(typingIndicator);
        typingIndicator = null;
    }

    const messageContainer = document.createElement('div');
    messageContainer.classList.add('message', sender);

    const messageBubble = document.createElement('div');
    messageBubble.classList.add('message-bubble');
    messageBubble.textContent = text;

    messageContainer.appendChild(messageBubble);
    messagesDiv.appendChild(messageContainer);
    messagesDiv.scrollTop = messagesDiv.scrollHeight; // Auto-scroll to bottom
}

/**
 * Displays a typing indicator message.
 */
function showTypingIndicator() {
    if (!typingIndicator) {
        typingIndicator = document.createElement('div');
        typingIndicator.classList.add('message', 'bot', 'typing');
        const messageBubble = document.createElement('div');
        messageBubble.classList.add('message-bubble');
        messageBubble.textContent = "AI is typing...";
        typingIndicator.appendChild(messageBubble);
        messagesDiv.appendChild(typingIndicator);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }
}

/**
 * Hides the typing indicator message.
 */
function hideTypingIndicator() {
    if (typingIndicator) {
        messagesDiv.removeChild(typingIndicator);
        typingIndicator = null;
    }
}

// --- THIS IS THE CRITICAL FUNCTION ---
function handleSendMessage() {
    const text = chatInput.value.trim();
    if (text) {
        // ** THIS LINE IS THE FIX: Add the user's message to the UI immediately **
        addMessage(text, 'user');
        
        // Post the message to the VS Code extension backend
        vscode.postMessage({
            command: 'sendMessage',
            text: text
        });

        chatInput.value = ''; // Clear the input field
        adjustInputHeight(); // Reset input height
    }
}

// Event listener for the send button click
sendButton.addEventListener('click', handleSendMessage);

// Event listener for keyboard input on the chat input field
chatInput.addEventListener('keydown', (e) => {
    // If Enter is pressed and Shift key is NOT pressed, send the message
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault(); // Prevent new line in textarea
        handleSendMessage(); // Call the same handler function
    }
});

// Function to auto-adjust textarea height based on content
function adjustInputHeight() {
    chatInput.style.height = 'auto';
    const newHeight = chatInput.scrollHeight;
    const maxHeight = 120;

    if (newHeight > maxHeight) {
        chatInput.style.height = maxHeight + 'px';
        chatInput.style.overflowY = 'auto';
    } else {
        chatInput.style.height = newHeight + 'px';
        chatInput.style.overflowY = 'hidden';
    }
}

chatInput.addEventListener('input', adjustInputHeight);
adjustInputHeight();

// Listen for messages from the VS Code extension
window.addEventListener('message', event => {
    const message = event.data;
    switch (message.command) {
        case 'receiveMessage':
            hideTypingIndicator();
            addMessage(message.text, message.sender);
            break;
        case 'showTyping':
            showTypingIndicator();
            break;
        case 'hideTyping':
            hideTypingIndicator();
            break;
    }
});