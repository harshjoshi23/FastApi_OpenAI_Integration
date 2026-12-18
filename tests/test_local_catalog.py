"""Verify explicit local model configuration at the HTTP route."""
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from App.main import app


def test_catalog_runs_both_steps_on_loopback(monkeypatch):
    monkeypatch.setenv("CATALOG_LOCAL_MODEL", "fixture-model")
    replies = [
        httpx.Response(200, json={"message": {"content": text}},
                       request=httpx.Request("POST", "http://127.0.0.1:11434/api/chat"))
        for text in ("Blue notebook.", "PASS")
    ]
    with patch("App.utils.httpx.post", side_effect=replies) as post, patch("openai.OpenAI") as cloud:
        response = TestClient(app).post("/catalog/draft", json={"name": "Notebook", "notes": "Blue"})
    assert response.json() == {"draft": "Blue notebook.", "status": "ready_for_human_review"}
    assert post.call_count == 2
    for call in post.call_args_list:
        assert call.args == ("http://127.0.0.1:11434/api/chat",)
        assert call.kwargs["trust_env"] is False
        assert call.kwargs["json"]["model"] == "fixture-model"
        assert call.kwargs["json"]["think"] is False
    cloud.assert_not_called()


def test_local_provider_timeout_returns_gateway_timeout(monkeypatch):
    monkeypatch.setenv("CATALOG_LOCAL_MODEL", "fixture-model")
    with patch("App.utils.httpx.post", side_effect=httpx.ReadTimeout("fixture timeout")):
        response = TestClient(app).post("/catalog/draft", json={"name": "Notebook", "notes": "Blue"})
    assert response.status_code == 504
    assert response.json() == {"detail": "Description provider timed out."}


def test_stopped_local_provider_returns_service_unavailable(monkeypatch):
    monkeypatch.setenv("CATALOG_LOCAL_MODEL", "fixture-model")
    with patch("App.utils.httpx.post", side_effect=httpx.ConnectError("fixture connection refused")):
        response = TestClient(app).post("/catalog/draft", json={"name": "Notebook", "notes": "Blue"})
    assert response.status_code == 503
    assert response.json() == {"detail": "Description provider is unavailable."}
