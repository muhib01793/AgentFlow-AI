# Deployment Guide

## Docker Compose (Recommended)

1. Configure `.env` from `.env.example` with production secrets (`JWT_SECRET`, `GEMINI_API_KEY`, `TAVILY_API_KEY`, `CORS_ORIGINS`, `FRONTEND_URL`, `BACKEND_URL`).
2. Start all services:
   ```bash
   docker compose up --build -d
   ```
3. Verify health:
   ```bash
   curl http://localhost:8000/api/health
   ```

## Cloud Deployment Notes

- Set `VITE_API_BASE_URL` and `VITE_WS_BASE_URL` at frontend build time (or use Nginx reverse-proxy paths `/api` and `/ws` as configured in `apps/frontend/nginx.conf`).
- Never use default `JWT_SECRET` or `APP_ENV=development` in production.
- Run behind HTTPS/TLS termination (e.g., Cloudflare, AWS ALB, or Caddy/Nginx).
