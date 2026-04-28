# TestGen AI — Multi-Agent API Test Case Generator

> A production-grade, LangGraph-powered multi-agent system that ingests Swagger/OpenAPI specs into a source-aware RAG pipeline and generates comprehensive, structured API test cases — all wrapped in a ChatGPT-style interface.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                   FRONTEND (React + Vite)                │
│  Login → Chat UI → Test Case Renderer → Agent Trace      │
└────────────────────────┬────────────────────────────────┘
                         │ REST API
┌────────────────────────▼────────────────────────────────┐
│                  BACKEND (FastAPI)                        │
│                                                          │
│  ┌─────────────────────────────────────────────────┐    │
│  │          LANGGRAPH MULTI-AGENT PIPELINE          │    │
│  │                                                  │    │
│  │  1. Query Checker    → Is query clear?           │    │
│  │  2. Semantic Analyzer→ Extract intent/keywords   │    │
│  │  3. RAG Retriever    → Vector search + rerank    │    │
│  │  4. Context Checker  → Is context sufficient?    │    │
│  │  5. Test Generator   → Generate structured TCs  │    │
│  │  6. Evaluator        → Quality check / halluc.   │    │
│  │  7. Self-Corrector   → Fix identified issues     │    │
│  │  8. Responder        → Format final response     │    │
│  └─────────────────────────────────────────────────┘    │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │           SWAGGER RAG PIPELINE                   │   │
│  │  Loader → Splitter → Embedder → Retriever        │   │
│  │  (each source has its own dedicated component)   │   │
│  └──────────────────────────────────────────────────┘   │
│                                                          │
│  ChromaDB (persistent vector store)                      │
└─────────────────────────────────────────────────────────┘
```

---

## Features

### Multi-Agent System (LangGraph)
- **Query Checker**: Detects ambiguous/unclear queries and asks for clarification before generating — never hallucinates on vague input
- **Semantic Analyzer**: Extracts intent, keywords, HTTP method hints, and test types
- **RAG Retriever**: Semantic search over Swagger endpoints with OpenAI embeddings
- **Context Checker**: Validates retrieved context sufficiency; retries with reformulated query if needed
- **Test Generator**: Generates structured, immediately-usable test cases grounded ONLY in ingested docs
- **Evaluator**: Checks for hallucination, completeness, and correctness
- **Self-Corrector**: Fixes evaluation issues (up to 2 correction rounds)
- **Responder**: Formats clean, user-friendly final response

### Source-Aware RAG (Swagger PoC — extensible to all sources)
Each source type has **dedicated components**:

| Component  | Swagger Implementation |
|------------|------------------------|
| **Loader** | Parses OpenAPI 2.x/3.x JSON/YAML, expands `$ref` schemas |
| **Splitter** | Endpoint-aware (1 chunk = 1 HTTP method on 1 path), with overflow chunking |
| **Embedder** | OpenAI `text-embedding-3-small`, metadata-tagged, ChromaDB `swagger_endpoints` collection |
| **Retriever** | Cosine similarity search + keyword-boosted reranking |

> **Extensible**: Confluence, Jira, PDF, DOCX, TXT loaders follow the same pattern — each gets its own collection in ChromaDB.

### Chat UI
- ChatGPT-style dark interface
- Per-message **agent trace** (collapsible)
- **Test case cards** with expand/collapse, type filtering, JSON export
- **Ingest modal** — upload file or provide URL
- 20-minute session timer with chat history persistence
- Login page with "Remember Me" (7-day token)

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- OpenAI API key

### 1. Backend
```bash
cd backend
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:3000
```

### 3. Docker (full stack)
```bash
# At project root
echo "OPENAI_API_KEY=sk-your-key" > .env
docker-compose up --build
# Frontend: http://localhost:3000
# Backend API docs: http://localhost:8000/docs
```

---

## Demo Credentials
| Username | Password | Role  |
|----------|----------|-------|
| admin    | admin123 | Admin |
| tester   | test123  | QA    |
| demo     | demo123  | Viewer|

---

## Usage Flow

### Step 1: Ingest a Swagger Spec
1. Click **"Ingest API Spec"** in the sidebar
2. Upload a `.json` or `.yaml` OpenAPI spec, or paste a URL
3. Name your source (e.g., `my-api-v2`)
4. Click **"Ingest & Index Endpoints"** — all endpoints are parsed, chunked, and embedded

Try the public Petstore: `https://petstore3.swagger.io/api/v3/openapi.json`

### Step 2: Generate Test Cases
Type a prompt like:
- `"Generate positive and negative test cases for POST /users"`
- `"Create security test cases for the authentication API"`
- `"Give me all test types for the order management endpoints"`

The system will:
1. Check if your query is clear (asks back if not)
2. Extract semantic intent and keywords
3. Search the knowledge base for relevant endpoints
4. Verify the retrieved context is sufficient
5. Generate structured test cases
6. Evaluate and self-correct any issues
7. Return formatted test cases with full request/response specs

---

## API Reference

### Auth
- `POST /api/v1/auth/login` — Get JWT token
- `POST /api/v1/auth/logout` — Invalidate token

### Chat
- `POST /api/v1/chat/session` — Create chat session
- `POST /api/v1/chat/message` — Send message, get test cases
- `GET /api/v1/chat/session/{id}` — Get session with history
- `DELETE /api/v1/chat/session/{id}` — Delete session

### Ingest
- `POST /api/v1/ingest/swagger` — Upload Swagger file (multipart)
- `POST /api/v1/ingest/swagger/url` — Ingest from URL
- `GET /api/v1/ingest/sources` — List all indexed sources
- `DELETE /api/v1/ingest/swagger/{name}` — Remove source

---

## Extending to Other Sources

The architecture is built to easily add new source types. To add Confluence:

```python
# backend/rag/confluence_pipeline.py

class ConfluenceLoader:
    def load(self, page_id: str) -> List[Document]: ...

class ConfluenceSplitter:
    def split(self, docs: List[Document]) -> List[Document]: ...

class ConfluenceEmbedder:
    COLLECTION = "confluence_pages"  # separate ChromaDB collection
    def embed_and_store(self, docs: List[Document]) -> int: ...

class ConfluenceRetriever:
    def retrieve(self, query: str) -> List[Dict]: ...
```

Then in `agents/graph.py`, add the retriever to `rag_retriever_node` and merge results before the Context Checker.

---

## Project Structure
```
test-generator/
├── backend/
│   ├── agents/
│   │   └── graph.py          # LangGraph 8-agent pipeline
│   ├── rag/
│   │   ├── swagger_pipeline.py  # Loader + Splitter + Embedder + Retriever
│   │   └── __init__.py          # Plug in future sources here
│   ├── api/
│   │   ├── auth.py           # JWT auth endpoints
│   │   ├── chat.py           # Chat session + message endpoints
│   │   └── ingest.py         # Swagger ingestion endpoints
│   ├── config/settings.py    # Pydantic settings
│   ├── models/schemas.py     # All Pydantic models
│   ├── utils/
│   │   ├── auth.py           # JWT utils + user store
│   │   └── session.py        # In-memory session + chat history
│   ├── main.py               # FastAPI app
│   └── requirements.txt
│
├── frontend/
│   └── src/
│       ├── pages/
│       │   ├── LoginPage.tsx     # Login with Remember Me
│       │   └── ChatPage.tsx      # Main chat interface
│       ├── components/
│       │   ├── MessageBubble.tsx # Message + markdown + test cases
│       │   ├── TestCasePanel.tsx # Expandable test case cards
│       │   ├── AgentTrace.tsx    # Agent pipeline trace viewer
│       │   ├── Sidebar.tsx       # Nav + sources + prompts
│       │   └── IngestModal.tsx   # Upload/URL ingest modal
│       ├── store/index.ts        # Zustand auth + chat state
│       └── utils/api.ts          # Axios API client
│
└── docker-compose.yml
```
