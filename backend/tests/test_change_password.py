"""Authenticated password changes must not weaken existing session controls."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_change_password(client: AsyncClient, auth_headers, test_clinic):
    url = "/api/v1/auth/change-password"
    wrong = await client.post(url, headers=auth_headers, json={
        "current_password": "WrongPass123!", "new_password": "Abcd123!",
    })
    assert wrong.status_code == 400, wrong.text
    weak = await client.post(url, headers=auth_headers, json={
        "current_password": "TestPass1234", "new_password": "Abcd1234",
    })
    assert weak.status_code == 422, weak.text
    changed = await client.post(url, headers=auth_headers, json={
        "current_password": "TestPass1234", "new_password": "Abcd123!",
    })
    assert changed.status_code == 204, changed.text
    assert (await client.get("/api/v1/auth/me", headers=auth_headers)).status_code == 401
    old = await client.post("/api/v1/auth/login", data={
        "username": "test@example.com", "password": "TestPass1234",
    })
    assert old.status_code == 401, old.text
    new = await client.post("/api/v1/auth/login", data={
        "username": "test@example.com", "password": "Abcd123!",
    })
    assert new.status_code == 200, new.text


@pytest.mark.asyncio
async def test_change_password_requires_authentication(client: AsyncClient):
    result = await client.post("/api/v1/auth/change-password", json={
        "current_password": "TestPass1234", "new_password": "Abcd123!",
    })
    assert result.status_code == 401
