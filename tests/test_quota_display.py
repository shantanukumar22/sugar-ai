# Copyright (C) 2026 Sugar Labs, Inc.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.

"""Tests for the remaining-quota figure returned by the API endpoints."""

from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings
from app.routes import api


class FakeAgent:
    """Stands in for RAGAgent so no model is needed."""

    @asynccontextmanager
    async def use_provider(self):
        yield object()

    async def generate(self, question, params=None, provider=None):
        return "ok"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api, "agent", FakeAgent())
    monkeypatch.setattr(api, "user_quotas", {})
    monkeypatch.setattr(settings, "API_KEYS", {
        "key-1": {"name": "Rahul", "can_change_model": False},
        "key-2": {"name": "Rahul", "can_change_model": False},
    })
    app = FastAPI()
    app.include_router(api.router)
    return TestClient(app)


def ask(client, key):
    response = client.post(
        "/ask-llm",
        params={"question": "hello"},
        headers={"X-API-Key": key},
    )
    assert response.status_code == 200
    return response.json()


def test_remaining_quota_belongs_to_the_key_when_two_keys_share_a_name(client):
    for _ in range(5):
        ask(client, "key-1")

    body = ask(client, "key-2")

    used_by_key_2 = api.user_quotas["key-2"]["count"]
    assert body["quota"]["remaining"] == settings.MAX_DAILY_REQUESTS - used_by_key_2
