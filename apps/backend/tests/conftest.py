"""Pytest fixtures with isolated test database and mock LLM provider."""

import os
import shutil
from pathlib import Path
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

# Configure isolated test environment inside workspace before importing app
_TMP_PATH = (Path(__file__).resolve().parent.parent / "data" / "test_run").resolve()
if _TMP_PATH.exists():
    shutil.rmtree(_TMP_PATH, ignore_errors=True)
_TMP_PATH.mkdir(parents=True, exist_ok=True)
_TMP_DIR = _TMP_PATH.as_posix()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TMP_DIR}/test.db"
os.environ["DATABASE_URL_SYNC"] = f"sqlite:///{_TMP_DIR}/test.db"
os.environ["CHROMA_PERSIST_DIR"] = f"{_TMP_DIR}/chroma"
os.environ["UPLOAD_DIR"] = f"{_TMP_DIR}/uploads"
os.environ["REPORTS_DIR"] = f"{_TMP_DIR}/reports"
os.environ["JWT_SECRET"] = "test-secret-key-for-automated-tests-only"

from app.agents.definitions import seed_default_agents  # noqa: E402
from app.database.session import AsyncSessionLocal, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.services.llm_provider import BaseLLMProvider, LLMProviderFactory  # noqa: E402


class MockLLMProvider(BaseLLMProvider):
    name = "gemini"

    def is_configured(self) -> bool:
        return True

    def get_chat_model(self, model_name=None, temperature=0.3, streaming=False):
        return GenericFakeChatModel(
            messages=iter(
                [
                    AIMessage(
                        content='[{"step_index": 0, "title": "Analyze goal", "agent": "analysis", "depends_on": []}]'
                    ),
                    AIMessage(content="Mocked AI analysis response with grounded insights."),
                ]
                * 10
            )
        )

    def get_embeddings(self):
        return None


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_db():
    LLMProviderFactory.register("gemini", MockLLMProvider())
    await init_db()
    async with AsyncSessionLocal() as db:
        await seed_default_agents(db)
    yield


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
