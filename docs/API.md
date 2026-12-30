# API Reference

Interactive Swagger/OpenAPI docs are served at `/api/docs` and ReDoc at `/api/redoc`.

## Endpoints Summary

- **Health**: `GET /api/health`
- **Auth**: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh`, `POST /api/auth/logout`, `GET /api/auth/me`, `PATCH /api/auth/me`, `GET/PATCH /api/auth/settings`
- **Chat**: `POST /api/chat`, `GET /api/conversations`, `GET/PATCH/DELETE /api/conversations/{id}`
- **Tasks**: `POST /api/tasks`, `GET /api/tasks`, `GET /api/tasks/{id}`, `POST /api/tasks/{id}/approve`, `POST /api/tasks/{id}/cancel`
- **Agents & Workflows**: `GET /api/agents`, `GET /api/agents/{id}`, `GET /api/agents/executions`, `GET/POST /api/workflows`, `GET /api/workflows/{id}`, `GET /api/workflows/{id}/runs`
- **Documents (RAG)**: `POST /api/documents/upload`, `GET /api/documents`, `GET/DELETE /api/documents/{id}`, `POST /api/documents/query`
- **Memory**: `GET/POST /api/memory`, `PATCH/DELETE /api/memory/{id}`
- **Reports**: `GET /api/reports`, `GET /api/reports/{id}`, `GET /api/reports/{id}/download`
- **Analytics & Live Monitoring**: `GET /api/analytics/overview`, `GET /api/analytics/agents`, `GET /api/analytics/tasks`, `WS /ws/executions?token=...`
