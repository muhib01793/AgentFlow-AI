"""Authentication, JWT refresh, and user permission tests."""

import pytest


@pytest.mark.asyncio
async def test_register_login_refresh_and_me(client):
    # Register
    reg = await client.post(
        "/api/auth/register",
        json={
            "email": "alice@agentflow.ai",
            "full_name": "Alice Tester",
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "alice@agentflow.ai"

    # Unauthenticated /me should fail
    unauth = await client.get("/api/auth/me")
    assert unauth.status_code == 401

    # Authenticated /me
    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Alice Tester"

    # Refresh token rotation
    ref = await client.post("/api/auth/refresh", json={"refresh_token": data["refresh_token"]})
    assert ref.status_code == 200
    new_tokens = ref.json()
    assert new_tokens["refresh_token"] != data["refresh_token"]

    # Reusing old refresh token must fail
    reuse = await client.post("/api/auth/refresh", json={"refresh_token": data["refresh_token"]})
    assert reuse.status_code == 401

    # Login
    login = await client.post(
        "/api/auth/login",
        json={"email": "alice@agentflow.ai", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200


@pytest.mark.asyncio
async def test_chat_and_analytics_endpoints(client):
    reg = await client.post(
        "/api/auth/register",
        json={
            "email": "chatuser@agentflow.ai",
            "full_name": "Chat User",
            "password": "StrongPassword123!",
        },
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    chat_res = await client.post(
        "/api/chat",
        json={"message": "Hello, please calculate 12 * 12", "use_rag": False, "use_web_search": False},
        headers=headers,
    )
    assert chat_res.status_code == 200
    body = chat_res.json()
    assert body["conversation_id"]
    assert body["message"]["role"] == "assistant"
    assert any(tc["tool"] == "calculator" for tc in (body["message"]["tool_calls"] or []))

    ov = await client.get("/api/analytics/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["conversations"] >= 1
