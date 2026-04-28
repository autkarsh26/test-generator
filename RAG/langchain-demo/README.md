# API QA Copilot POC

Proof of Concept for an AI-powered API documentation Q&A system using RAG (Retrieval Augmented Generation).

## Project Structure

```
api-qa-copilot-poc/
├── design/           # Design assets and documentation
├── backend/          # FastAPI backend application
├── data/             # Input data sources
├── vectorstore/      # ChromaDB vector storage
├── exports/          # Exported files
├── prompts/          # LLM prompts
└── scripts/          # Utility scripts
```

## Getting Started

1. Install dependencies: `pip install -r backend/requirements.txt`
2. Run the backend: `uvicorn backend.app.main:app --reload`