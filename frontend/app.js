const API_BASE_URL = 'http://localhost:8001';
const API_KEY = 'qYObGxD3MpggZZGNcsy59IH1JU2Amc7K'; // Replace with actual API key

let sessionId = null;
let isProcessing = false;
let currentLanguage = 'nl'; // Default to Dutch

// DOM elements
const messagesDiv = document.getElementById('messages');
const queryInput = document.getElementById('queryInput');
const queryForm = document.getElementById('queryForm');
const submitBtn = document.getElementById('submitBtn');
const statusDiv = document.getElementById('status');
const sessionInfo = document.getElementById('sessionInfo');
const languageSwitch = document.getElementById('languageSwitch');

// Initialize session on page load
async function initializeSession() {
    try {
        const response = await fetch(`${API_BASE_URL}/session`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-API-Key': API_KEY
            },
            body: JSON.stringify({})
        });

        if (!response.ok) {
            throw new Error('Failed to create session');
        }

        const data = await response.json();
        sessionId = data.session_id;
        sessionInfo.innerHTML = `<i data-lucide="circle" style="width: 8px; height: 8px;"></i><span>Session ${sessionId.substring(0, 8)}</span>`;
        lucide.createIcons();
        console.log('Session created:', sessionId);
        
        // Update welcome message based on default language
        updateWelcomeMessage();
    } catch (error) {
        console.error('Error creating session:', error);
        addSystemMessage('Error: Could not initialize session. Please refresh the page.');
    }
}

// Update welcome message based on language
function updateWelcomeMessage() {
    const welcomeMessages = {
        en: `Welcome! I'm your Zendesk AI assistant. I can help you with:
            <ul style="margin-top: 0.5rem; margin-left: 1.5rem;">
                <li>Searching and retrieving tickets</li>
                <li>Adding internal comments</li>
                <li>Searching knowledge base articles</li>
                <li>General Zendesk queries</li>
            </ul>`,
        nl: `Welkom! Ik ben je Zendesk AI-assistent. Ik kan je helpen met:
            <ul style="margin-top: 0.5rem; margin-left: 1.5rem;">
                <li>Tickets zoeken en ophalen</li>
                <li>Interne opmerkingen toevoegen</li>
                <li>Kennisbank artikelen zoeken</li>
                <li>Algemene Zendesk vragen</li>
            </ul>`
    };
    
    const firstMessage = messagesDiv.querySelector('.message.system');
    if (firstMessage) {
        firstMessage.innerHTML = welcomeMessages[currentLanguage];
    }
}

// Handle language switch
languageSwitch.addEventListener('change', (e) => {
    currentLanguage = e.target.value;
    updateWelcomeMessage();
    console.log('Language changed to:', currentLanguage);
});

// Add message to chat
function addMessage(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    messageDiv.textContent = content;
    messagesDiv.appendChild(messageDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function addSystemMessage(content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message system';
    messageDiv.innerHTML = content;
    messagesDiv.appendChild(messageDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function addToolCall(tool, input) {
    const toolDiv = document.createElement('div');
    toolDiv.className = 'tool-call';
    toolDiv.textContent = `Calling ${tool}: ${input}`;
    messagesDiv.appendChild(toolDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

// Handle form submission
queryForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    if (isProcessing || !sessionId) return;
    
    const query = queryInput.value.trim();
    if (!query) return;

    // Add user message
    addMessage('user', query);
    queryInput.value = '';
    
    isProcessing = true;
    submitBtn.disabled = true;
    statusDiv.innerHTML = '<span class="loading"></span> Processing...';

    try {
        // Submit query
        const response = await fetch(`${API_BASE_URL}/ask`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-API-Key': API_KEY
            },
            body: JSON.stringify({
                session_id: sessionId,
                query: query,
                language: currentLanguage
            })
        });

        if (!response.ok) {
            throw new Error('Failed to submit query');
        }

        const data = await response.json();
        const runId = data.run_id;

        // Start streaming response
        streamResponse(runId);

    } catch (error) {
        console.error('Error:', error);
        addSystemMessage('Error: Could not process your request.');
        isProcessing = false;
        submitBtn.disabled = false;
        statusDiv.textContent = '';
    }
});

// Stream response using Server-Sent Events
function streamResponse(runId) {
    const eventSource = new EventSource(`${API_BASE_URL}/stream?run_id=${runId}`);
    
    let currentMessage = '';
    let messageDiv = null;
    let streamEnded = false;
    let hasReceivedData = false;

    eventSource.addEventListener('token', (event) => {
        hasReceivedData = true;
        if (!messageDiv) {
            messageDiv = document.createElement('div');
            messageDiv.className = 'message assistant';
            messagesDiv.appendChild(messageDiv);
        }
        
        // Don't trim - we need to preserve spaces!
        const data = event.data;
        currentMessage += data;
        
        // Format the message with proper HTML rendering
        let formattedMessage = currentMessage
            // Add line breaks before **bold** labels
            .replace(/([^\n])\*\*([^\*]+)\*\*:/g, '$1\n**$2:**')
            // Convert markdown bold to HTML
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            // Convert markdown italic to HTML
            .replace(/\*(.*?)\*/g, '<em>$1</em>');
        
        messageDiv.innerHTML = formattedMessage;
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    });

    eventSource.addEventListener('tool_call', (event) => {
        hasReceivedData = true;
        try {
            const data = JSON.parse(event.data);
            addToolCall(data.tool, data.input);
        } catch (e) {
            console.error('Error parsing tool_call:', e);
        }
    });

    eventSource.addEventListener('tool_result', (event) => {
        hasReceivedData = true;
        console.log('Tool result:', event.data);
    });

    eventSource.addEventListener('status', (event) => {
        hasReceivedData = true;
        statusDiv.textContent = event.data;
    });

    eventSource.addEventListener('end', (event) => {
        console.log('Stream ended normally');
        streamEnded = true;
        eventSource.close();
        isProcessing = false;
        submitBtn.disabled = false;
        statusDiv.textContent = '';
    });

    eventSource.onerror = (error) => {
        console.log('EventSource onerror fired. streamEnded:', streamEnded, 'hasReceivedData:', hasReceivedData);
        
        // Only show error if:
        // 1. Stream didn't end normally AND
        // 2. We haven't received any data (indicating a real connection error)
        if (!streamEnded && !hasReceivedData) {
            addSystemMessage('Error: Connection lost or request failed.');
        }
        
        eventSource.close();
        isProcessing = false;
        submitBtn.disabled = false;
        statusDiv.textContent = '';
    };
}

// Auto-resize textarea
queryInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 150) + 'px';
});

// Handle Enter key to send message (Ctrl+Enter for new line)
queryInput.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' && !e.shiftKey && !e.ctrlKey) {
        e.preventDefault();
        queryForm.dispatchEvent(new Event('submit'));
    }
});

// Initialize on page load
initializeSession();