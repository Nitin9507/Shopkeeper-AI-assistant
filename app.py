from flask import Flask, request, jsonify, render_template_string
from retail_agent import RetailAgent
import os

app = Flask(__name__)
agent = RetailAgent()

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Retail AI Assistant</title>
    <style>
        body { font-family: Arial; max-width: 800px; margin: auto; padding: 20px; }
        #chat { border: 1px solid #ccc; height: 400px; overflow-y: scroll; padding: 10px; margin-bottom: 10px; }
        .message { margin: 10px 0; padding: 10px; border-radius: 10px; }
        .user { background: #007bff; color: white; text-align: right; }
        .agent { background: #f1f1f1; }
        .role { font-weight: bold; }
        #input { width: 70%; padding: 10px; }
        button { padding: 10px 20px; background: #007bff; color: white; border: none; }
    </style>
</head>
<body>
    <h1>Retail AI Assistant</h1>
    <p>Chat with Personal Shopper or Support Agent!</p>
    <div id="chat"></div>
    <input type="text" id="input" placeholder="e.g. recommend modest under 200 or return order O0001" onkeypress="if(event.key==='Enter') sendMessage()">
    <button onclick="sendMessage()">Send</button>
    <script>
        const chat = document.getElementById('chat');
        function addMessage(role, text, isUser=false) {
            const div = document.createElement('div');
            div.className = `message ${isUser ? 'user' : 'agent'}`;
            div.innerHTML = `<span class="role">${role}:</span> ${text.replace(/\\n/g, '<br>')}`;
            chat.appendChild(div);
            chat.scrollTop = chat.scrollHeight;
        }
        async function sendMessage() {
            const input = document.getElementById('input');
            const query = input.value.trim();
            if (!query) return;
            addMessage('You', query, true);
            input.value = '';
            try {
                const res = await fetch('/chat', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({query})});
                const data = await res.json();
                addMessage(data.role, data.response);
            } catch(e) { addMessage('Error', 'Connection issue'); }
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    query = data.get('query', '')
    intent, action, params = agent.classify_intent(query)
    response = agent.respond(intent, action, params, query)
    role_name = agent.roles[intent.split('_')[0] if '_' in intent else intent]
    return jsonify({'response': response, 'role': role_name})

if __name__ == '__main__':
    print("Starting Flask server...")
    app.run(debug=True, host='0.0.0.0', port=5000)
