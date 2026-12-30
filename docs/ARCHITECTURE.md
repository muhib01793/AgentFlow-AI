# System Architecture

AgentFlow AI separates concerns across a React SPA frontend, a FastAPI async backend, a LangGraph multi-agent orchestration engine, and polyglot persistence (PostgreSQL, Redis, ChromaDB).

## High-Level Data Flow

```text
React Frontend (Vite + TanStack Query + Zustand)
   │
   ├── REST (/api/*) ──────────► FastAPI Application
   └── WebSocket (/ws/*) ──────► WebSocketManager
                                      │
          ┌───────────────────────────┼───────────────────────────┐
          ▼                           ▼                           ▼
   PostgreSQL (SQLAlchemy)     LangGraph Engine            ChromaDB (RAG/Memory)
   Users, Tasks, Reports       Planner -> Supervisor       User-isolated vectors
   Conversations, AuditLogs    Research/Doc/Analysis/Report
                                      │
                                      ▼
                            External Providers & Tools
                      Gemini LLM | Tavily Search | ReportLab PDF
```

## LLM Provider Abstraction

`apps/backend/app/services/llm_provider.py` defines `BaseLLMProvider` and `LLMProviderFactory`. `GeminiLLMProvider` is registered as the default provider, allowing OpenAI or Anthropic providers to be registered without modifying routes or agents.
