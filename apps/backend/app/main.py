"""FastAPI application entry point for AgentFlow AI."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.definitions import seed_default_agents
from app.core.config import settings
from app.core.logging import get_logger, setup_logging
from app.core.redis_client import redis_manager
from app.database.session import AsyncSessionLocal, init_db
from app.routes import agents, analytics, auth, chat, knowledge, tasks

setup_logging("DEBUG" if settings.DEBUG else "INFO")
logger = get_logger("agentflow.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s (%s)", settings.APP_NAME, settings.APP_ENV)
    await init_db()
    async with AsyncSessionLocal() as db:
        await seed_default_agents(db)
    yield
    await redis_manager.close()
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title="AgentFlow AI API",
    description="Autonomous AI Research & Productivity Platform API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(tasks.router)
app.include_router(agents.router)
app.include_router(knowledge.router)
app.include_router(analytics.router)


@app.get("/api/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "llm_provider": settings.DEFAULT_LLM_PROVIDER,
    }
