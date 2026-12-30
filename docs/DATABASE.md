# Database Design

AgentFlow AI uses SQLAlchemy 2.0 (async) + Alembic migrations (`apps/backend/alembic/`).

## Core Entities

- `users`, `refresh_tokens`, `user_settings`, `audit_logs`
- `conversations`, `messages`
- `tasks`, `task_executions`
- `agents`, `agent_executions`
- `workflows`, `workflow_runs`
- `tool_executions`
- `documents`, `memories`, `generated_reports`

All user-owned entities carry a `user_id` foreign key with `ON DELETE CASCADE` and are strictly filtered by `current_user.id` in API routes.
