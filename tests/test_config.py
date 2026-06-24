"""Tests for configuration loading."""

from __future__ import annotations

import pytest

from postmark_mcp.config import Settings, get_settings


def test_missing_token_exits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("POSTMARK_SERVER_TOKEN", raising=False)
    get_settings.cache_clear()
    with pytest.raises(SystemExit):
        get_settings()


def test_reads_token_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTMARK_SERVER_TOKEN", "abc123")
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.server_token == "abc123"
    assert settings.read_only is False
    assert settings.base_url == "https://api.postmarkapp.com"


@pytest.mark.parametrize(
    ("value", "expected"),
    [("true", True), ("1", True), ("yes", True), ("false", False), ("0", False)],
)
def test_read_only_bool_coercion(
    monkeypatch: pytest.MonkeyPatch, value: str, expected: bool
) -> None:
    monkeypatch.setenv("POSTMARK_SERVER_TOKEN", "x")
    monkeypatch.setenv("POSTMARK_READ_ONLY", value)
    get_settings.cache_clear()
    assert get_settings().read_only is expected


def test_settings_caches_single_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTMARK_SERVER_TOKEN", "x")
    get_settings.cache_clear()
    assert get_settings() is get_settings()


def test_explicit_settings_override_env() -> None:
    assert Settings(server_token="explicit").server_token == "explicit"
