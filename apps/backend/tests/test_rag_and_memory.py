"""RAG document intelligence and user-isolated memory tests."""

import pytest


@pytest.mark.asyncio
async def test_rag_and_memory_user_isolation(client):
    # User A
    reg_a = await client.post(
        "/api/auth/register",
        json={"email": "usera@agentflow.ai", "full_name": "User A", "password": "StrongPassword123!"},
    )
    headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}

    # User B
    reg_b = await client.post(
        "/api/auth/register",
        json={"email": "userb@agentflow.ai", "full_name": "User B", "password": "StrongPassword123!"},
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    # User A uploads a document
    upload = await client.post(
        "/api/documents/upload",
        files={"file": ("secret_a.txt", b"Project Alpha launch code is 9942.", "text/plain")},
        headers=headers_a,
    )
    assert upload.status_code == 201
    doc_a = upload.json()
    assert doc_a["status"] == "ready"
    assert doc_a["chunk_count"] >= 1

    # User A can query it
    q_a = await client.post("/api/documents/query", json={"query": "Project Alpha launch code"}, headers=headers_a)
    assert q_a.status_code == 200
    assert len(q_a.json()["results"]) >= 1

    # User B must NOT retrieve User A's document
    q_b = await client.post("/api/documents/query", json={"query": "Project Alpha launch code"}, headers=headers_b)
    assert q_b.status_code == 200
    assert len(q_b.json()["results"]) == 0

    # User B cannot access User A's document by ID
    get_b = await client.get(f"/api/documents/{doc_a['id']}", headers=headers_b)
    assert get_b.status_code == 404

    # Memory CRUD & isolation
    mem_a = await client.post(
        "/api/memory",
        json={"content": "User A prefers dark mode and concise bullets", "category": "preference"},
        headers=headers_a,
    )
    assert mem_a.status_code == 201
    mem_list_b = await client.get("/api/memory", headers=headers_b)
    assert mem_list_b.status_code == 200
    assert len(mem_list_b.json()) == 0
