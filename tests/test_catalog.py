import importlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def completion(text):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


@pytest.mark.parametrize("verdict,status", [
    ("PASS", "ready_for_human_review"),
    ("FAIL", "needs_revision"),
    ("unclear", "needs_revision"),
])
def test_catalog_draft_runs_two_steps(verdict, status):
    main = importlib.import_module("App.main")
    with patch.dict("os.environ", {"OPENAI_API_KEY": "fixture"}), patch("openai.OpenAI") as factory:
        create = factory.return_value.__enter__.return_value.chat.completions.create
        create.side_effect = [completion("A blue notebook."), completion(verdict)]
        response = TestClient(main.app).post("/catalog/draft", json={"name": "Notebook", "notes": "Blue"})
        assert response.json() == {"draft": "A blue notebook.", "status": status}
        assert create.call_count == 2
        review = json.loads(create.call_args.kwargs["messages"][1]["content"])
        assert review == {"facts": {"name": "Notebook", "notes": "Blue"}, "draft": "A blue notebook."}


def test_empty_draft_skips_review_and_returns_gateway_error():
    main = importlib.import_module("App.main")
    with patch.dict("os.environ", {"OPENAI_API_KEY": "fixture"}), patch("openai.OpenAI") as factory:
        create = factory.return_value.__enter__.return_value.chat.completions.create
        create.return_value = completion(" ")
        response = TestClient(main.app).post("/catalog/draft", json={"name": "Notebook", "notes": ""})
        assert response.status_code == 502
        create.assert_called_once()
