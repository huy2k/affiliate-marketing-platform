from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_register_login_me_flow(client):
    payload = {"email": "pub1@example.com", "password": "Strongpass123!"}

    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["success"] is True
    assert body["data"]["email"] == "pub1@example.com"

    # duplicate registration -> 409
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 409

    # login
    r = await client.post("/api/v1/auth/login", json=payload)
    assert r.status_code == 200, r.text
    tokens = r.json()["data"]
    assert tokens["access_token"]
    assert tokens["refresh_token"]

    # /me with bearer
    r = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert r.status_code == 200
    assert r.json()["data"]["email"] == "pub1@example.com"

    # refresh
    r = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert r.status_code == 200
    new_tokens = r.json()["data"]
    assert new_tokens["access_token"]

    # rotated -> old refresh no longer works
    r = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_login_invalid_credentials(client):
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "whatever1234"},
    )
    assert r.status_code == 401
