# ZAS Agent Framework

A production-ready AI assistant framework for Zendesk Support & Guide automation.

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Zendesk account with API access
- OpenAI API key

### Installation

1. Clone the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create `.env` file from example:
```bash
copy .env.example .env
```

4. Configure your `.env` file with:
   - Zendesk credentials
   - OpenAI API key
   - ZAS Agent API key (generate a secure random string)

### Running the Application

**Local Development:**
```bash
python main.py
```

**With Docker:**
```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`

### Using the Web UI

1. Open `frontend/index.html` in your browser
2. Update the `API_KEY` in `frontend/app.js` with your ZAS Agent API key
3. Start chatting with the agent!

## 📁 Project Structure

```
zas_agent/
├── orchestrator/           # Main orchestrator agent
│   └── orchestrator_agent.py
├── agents/                 # Specialized agents
│   ├── base_agent.py
│   ├── ticket_agent.py
│   └── kb_search_agent.py
├── api/                    # FastAPI server
│   ├── server.py
│   └── auth.py
├── core/                   # Core utilities
│   ├── config.py
│   ├── session_store.py
│   └── run_manager.py
├── frontend/               # Web UI
│   ├── index.html
│   └── app.js
├── main.py                 # Application entry point
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## 🔧 API Endpoints

### Create Session
```
POST /session
Headers: X-API-Key: your-api-key
Body: { "ticket_id": "optional", "user_id": "optional" }
```

### Ask Question
```
POST /ask
Headers: X-API-Key: your-api-key
Body: { "session_id": "xxx", "query": "your question" }
```

### Stream Response
```
GET /stream?run_id=xxx
```

## 🎯 Features

- ✅ Async ticket management
- ✅ Knowledge base search
- ✅ Internal comment creation
- ✅ Streaming responses (SSE)
- ✅ Multi-session support
- ✅ Tool calling with LangChain
- ✅ API key authentication
- ✅ Docker support

## 🔐 Security

- All Zendesk comments are internal (`public: false`)
- API key authentication required
- Environment-based secrets management
- No sensitive data in logs

## 📝 License

Commercial use - Contact for licensing information.