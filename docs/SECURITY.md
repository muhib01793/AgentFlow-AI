# Security Architecture

- **Secrets**: All API keys (`GEMINI_API_KEY`, `TAVILY_API_KEY`, `JWT_SECRET`) are loaded from backend environment variables and never exposed to the frontend.
- **Authentication**: Passwords are hashed with `bcrypt` via `passlib`. Access tokens are short-lived JWTs; refresh tokens are stored as SHA-256 hashes in PostgreSQL and rotated on use.
- **Data Isolation**: Every query to conversations, tasks, documents, ChromaDB vectors, memories, and reports enforces `user_id == current_user.id`.
- **Safe Tool Execution**:
  - Calculator uses `asteval` with character allowlisting and time limits (never `eval`/`exec`).
  - File reader restricts paths to `UPLOAD_DIR` and validates extensions (`.pdf`, `.txt`, `.docx`) and file sizes.
  - All tools run under `asyncio.wait_for` timeouts.
  - MCP layer enforces server allowlists, role checks, and human-approval flags.
- **Rate Limiting**: Redis-backed (with in-memory fallback) rate limiting protects registration, login, chat, and task creation endpoints.
