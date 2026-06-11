document.addEventListener('DOMContentLoaded', () => {
    const indexBtn = document.getElementById('index-btn');
    const topicInput = document.getElementById('topic-input');
    const indexStatus = document.getElementById('index-status');
    
    const chatForm = document.getElementById('chat-form');
    const chatInput = document.getElementById('chat-input');
    const chatHistory = document.getElementById('chat-history');
    const sendBtn = document.getElementById('send-btn');

    // Create Typing Indicator Element
    const typingIndicator = document.createElement('div');
    typingIndicator.className = 'typing-indicator';
    typingIndicator.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;

    function scrollToBottom() {
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    function appendMessage(content, sender) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${sender}`;
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        contentDiv.textContent = content;
        
        msgDiv.appendChild(contentDiv);
        chatHistory.appendChild(msgDiv);
        scrollToBottom();
    }

    function showTyping() {
        chatHistory.appendChild(typingIndicator);
        typingIndicator.classList.add('active');
        scrollToBottom();
    }

    function hideTyping() {
        if (typingIndicator.parentNode === chatHistory) {
            chatHistory.removeChild(typingIndicator);
        }
        typingIndicator.classList.remove('active');
    }

    // Handle Indexing
    indexBtn.addEventListener('click', async () => {
        const topic = topicInput.value.trim();
        if (!topic) return;

        indexBtn.disabled = true;
        indexBtn.textContent = 'Indexing...';
        indexStatus.className = 'status-message';
        indexStatus.style.display = 'none';

        try {
            const response = await fetch('/api/index', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ topic })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                indexStatus.textContent = data.message;
                indexStatus.className = 'status-message success';
                topicInput.value = '';
            } else {
                indexStatus.textContent = data.detail || 'Failed to index topic';
                indexStatus.className = 'status-message error';
            }
        } catch (error) {
            indexStatus.textContent = 'Network error occurred';
            indexStatus.className = 'status-message error';
        } finally {
            indexStatus.style.display = 'block';
            indexBtn.disabled = false;
            indexBtn.textContent = 'Index';
            
            // Hide status after 5 seconds
            setTimeout(() => {
                indexStatus.style.display = 'none';
            }, 5000);
        }
    });

    // Handle Chat Submission
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const message = chatInput.value.trim();
        if (!message) return;

        // Add user message
        appendMessage(message, 'user');
        chatInput.value = '';
        chatInput.disabled = true;
        sendBtn.disabled = true;

        showTyping();

        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message })
            });

            const data = await response.json();
            hideTyping();
            
            if (response.ok) {
                appendMessage(data.response, 'ai');
            } else {
                appendMessage('Sorry, an error occurred: ' + (data.detail || 'Unknown error'), 'ai');
            }
        } catch (error) {
            hideTyping();
            appendMessage('Sorry, I am having trouble connecting to the server.', 'ai');
        } finally {
            chatInput.disabled = false;
            sendBtn.disabled = false;
            chatInput.focus();
        }
    });
});
