import pytest


@pytest.fixture(autouse=True)
def isolate_provider_configuration(monkeypatch):
    """Make tests opt in to provider configuration using fixtures."""
    monkeypatch.setenv("CATALOG_LOCAL_MODEL", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")
