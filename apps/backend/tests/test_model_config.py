"""Tests for centralized Gemini model configuration, normalization, and DB/RAG/Chat integration."""

import pytest
from app.core.config import DEFAULT_GEMINI_MODEL, normalize_gemini_model, settings
from app.services.llm_provider import GeminiLLMProvider


def test_default_gemini_model_is_3_5_flash_lite():
    assert DEFAULT_GEMINI_MODEL == "gemini-3.5-flash-lite"
    assert settings.GEMINI_MODEL == "gemini-3.5-flash-lite"


def test_normalize_gemini_model():
    assert normalize_gemini_model(None) == "gemini-3.5-flash-lite"
    assert normalize_gemini_model("") == "gemini-3.5-flash-lite"
    assert normalize_gemini_model("gemini-2.5-flash") == "gemini-3.5-flash-lite"
    assert normalize_gemini_model("gemini-3.5-flash-lite# Optional future providers") == "gemini-3.5-flash-lite"
    assert normalize_gemini_model("gemini-3.5-pro") == "gemini-3.5-pro"
    with pytest.raises(ValueError):
        normalize_gemini_model("invalid model with spaces!")


def test_gemini_provider_normalizes_obsolete_model(monkeypatch):
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key-123456")
    monkeypatch.setattr(settings, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    provider = GeminiLLMProvider()
    chat_model = provider.get_chat_model(model_name="gemini-2.5-flash")
    assert chat_model.model == "gemini-3.5-flash-lite"


@pytest.mark.asyncio
async def test_user_settings_normalizes_obsolete_model(client):
    reg = await client.post(
        "/api/auth/register",
        json={
            "email": "modeltest@agentflow.ai",
            "full_name": "Model Tester",
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Attempting to save obsolete model is normalized to gemini-3.5-flash-lite
    patch_res = await client.patch(
        "/api/auth/settings",
        json={"preferred_model": "gemini-2.5-flash"},
        headers=headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["preferred_model"] == "gemini-3.5-flash-lite"

    # Valid custom model is preserved
    custom_res = await client.patch(
        "/api/auth/settings",
        json={"preferred_model": "gemini-3.5-pro"},
        headers=headers,
    )
    assert custom_res.status_code == 200
    assert custom_res.json()["preferred_model"] == "gemini-3.5-pro"


@pytest.mark.asyncio
async def test_rag_upload_and_chat_use_current_model(client):
    reg = await client.post(
        "/api/auth/register",
        json={
            "email": "ragmodel@agentflow.ai",
            "full_name": "RAG Model Tester",
            "password": "StrongPassword123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    upload = await client.post(
        "/api/documents/upload",
        files={"file": ("notes.txt", b"AgentFlow AI uses gemini-3.5-flash-lite.", "text/plain")},
        headers=headers,
    )
    assert upload.status_code == 201
    assert upload.json()["status"] == "ready"

    chat_res = await client.post(
        "/api/chat",
        json={"message": "What model does AgentFlow use?", "use_rag": True, "use_web_search": False},
        headers=headers,
    )
    assert chat_res.status_code == 200
    conv_id = chat_res.json()["conversation_id"]

    conv = await client.get(f"/api/conversations/{conv_id}", headers=headers)
    assert conv.status_code == 200
    assert conv.json()["model"] == "gemini-3.5-flash-lite"
