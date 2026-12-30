# AgentFlow AI — Autonomous AI Research & Productivity Platform

AgentFlow AI is a full-stack, production-oriented Agentic AI SaaS platform built with **FastAPI**, **LangGraph**, **Google Gemini**, **Tavily Search**, **PostgreSQL**, **Redis**, **ChromaDB**, and **React + TypeScript**.

## Features

- **Multi-Agent LangGraph Orchestration**: Planner, Supervisor, Research, Analysis, Document (RAG), and Report agents with conditional routing, step limits, and checkpointing.
- **Human-in-the-Loop Approvals**: Pause workflows before sensitive actions (such as final report generation) and approve/reject from the UI.
- **AI Chat Assistant**: Persistent conversations, Markdown rendering, tool execution indicators, RAG document grounding, and optional live Tavily web search.
- **RAG Document Intelligence**: Upload PDF, TXT, or DOCX files; extract, chunk, embed, and query with strict per-user ChromaDB isolation.
- **Long-Term & Semantic Memory**: User-isolated memory management (create, search, edit, delete).
- **Executive PDF Reports**: ReportLab-generated PDF reports with Executive Summary, Methodology, Key Findings, Analysis, Recommendations, and preserved Source URLs.
- **Real-Time Monitoring & Analytics**: Live WebSocket execution stream (`/ws/executions`) and Recharts analytics dashboards.
- **Enterprise Security**: JWT access + rotating refresh tokens, bcrypt password hashing, rate limiting, safe `asteval` math (no `eval`/`exec`), and MCP allowlisting.

## Tech Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons, React Router, TanStack Query, Zustand, Recharts, React Markdown.
- **Backend**: Python 3.12, FastAPI, Pydantic, SQLAlchemy (async), Alembic, WebSockets, ReportLab.
- **AI & Memory**: Google Gemini (`langchain-google-genai`), LangGraph, Tavily (`tavily-python`), ChromaDB, Redis, PostgreSQL.

## Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose (for containerized PostgreSQL, Redis, ChromaDB, or full-stack deployment)
- Google Gemini API Key (`GEMINI_API_KEY`)
- Tavily API Key (`TAVILY_API_KEY`)

## Environment Setup

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Fill in `GEMINI_API_KEY`, `TAVILY_API_KEY`, and a strong `JWT_SECRET`.

## Running Locally (Development)

### Backend
```bash
cd apps/backend
python -m venv .venv
.venv\Scripts\activate   # Windows (or source .venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/api/docs`.

### Frontend
```bash
cd apps/frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Running with Docker Compose

```bash
docker compose up --build -d
```

Services started:
- `frontend` (Nginx + React build on port `5173`)
- `backend` (FastAPI + Alembic migrations on port `8000`)
- `postgres` (PostgreSQL 16)
- `redis` (Redis 7)
- `chromadb` (ChromaDB vector store on port `8001`)

## Automated Testing

### Backend (`pytest`)
```bash
cd apps/backend
pytest -v
```

### Frontend (`vitest`)
```bash
cd apps/frontend
npm test
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Agent Workflows](docs/AGENT_WORKFLOWS.md)
- [Database Schema](docs/DATABASE.md)
- [API Reference](docs/API.md)
- [Security](docs/SECURITY.md)
- [Deployment](docs/DEPLOYMENT.md)
