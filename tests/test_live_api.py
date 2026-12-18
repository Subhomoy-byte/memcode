"""Offline security & functional tests for api/index.py (Vercel Serverless FastAPI)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

fastapi = pytest.importorskip("fastapi")
pytest.importorskip("cryptography")
from fastapi.testclient import TestClient  # noqa: E402

import api.index as live_api  # noqa: E402
import memory  # noqa: E402


def _set_server_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GENIFFY_API_KEY", "gnf_test_server_secret_123456")
    monkeypatch.setenv("GITHUB_CLIENT_ID", "gh_client_id_test")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "gh_client_secret_test")
    monkeypatch.setenv("SESSION_SECRET", "super_test_session_secret_for_fernet_001")


def test_dashboard_static_routes_served() -> None:
    client = TestClient(live_api.app)
    root = client.get("/")
    assert root.status_code == 200
    assert "text/html" in root.headers["content-type"]
    assert "RelayMemory" in root.text

    index = client.get("/index.html")
    assert index.status_code == 200
    assert "text/html" in index.headers["content-type"]

    data = client.get("/data.json")
    assert data.status_code == 200
    assert "application/json" in data.headers["content-type"]
    assert isinstance(data.json(), dict)

    assert client.head("/").status_code == 200
    assert client.head("/data.json").status_code == 200
    assert client.post("/api/nonexistent").status_code == 404


def test_status_reports_missing_env_without_values(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in ("GENIFFY_API_KEY", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET", "SESSION_SECRET"):
        monkeypatch.delenv(k, raising=False)
    client = TestClient(live_api.app)
    r = client.get("/api/status")
    assert r.status_code == 200
    body = r.json()
    assert body["auth_configured"] is False
    assert body["geniffy_configured"] is False
    assert set(body["missing_env"]) == {
        "GENIFFY_API_KEY",
        "GITHUB_CLIENT_ID",
        "GITHUB_CLIENT_SECRET",
        "SESSION_SECRET",
    }
    assert body["authenticated"] is False


def test_unauthenticated_endpoints_return_401(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_server_env(monkeypatch)
    client = TestClient(live_api.app)
    assert client.get("/api/repos").status_code == 401
    assert client.get("/api/repos/octocat/hello-world/memories").status_code == 401
    assert client.post("/api/repos/octocat/hello-world/check", json={}).status_code == 401
    assert client.post("/api/repos/octocat/hello-world/notes", json={"kind": "note", "text": "hello"}).status_code == 401


def test_signed_session_cookie_tamper_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_server_env(monkeypatch)
    cookie = live_api._seal_session({"login": "alice", "gh_token": "tok_123"})  # noqa: SLF001
    client = TestClient(live_api.app)
    client.cookies.set(live_api.SESSION_COOKIE, cookie + "tamper")
    assert client.get("/api/status").json()["authenticated"] is False
    assert client.get("/api/repos").status_code == 401

    flipped = ("A" if cookie[10] != "A" else "B")
    client.cookies.set(live_api.SESSION_COOKIE, cookie[:10] + flipped + cookie[11:])
    assert client.get("/api/status").json()["authenticated"] is False
    assert client.get("/api/repos").status_code == 401


def test_notes_endpoint_blocks_unverified_working_fix(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_server_env(monkeypatch)
    cookie = live_api._seal_session({"login": "alice", "gh_token": "tok_123"})  # noqa: SLF001
    client = TestClient(live_api.app)
    client.cookies.set(live_api.SESSION_COOKIE, cookie)
    with patch.object(live_api, "_verify_repo_access", new=AsyncMock(return_value={"default_branch": "main"})):
        resp = client.post(
            "/api/repos/alice/demo/notes",
            json={"kind": "working_fix", "text": "unverified guess"},
        )
    assert resp.status_code == 400
    assert "Verified working fixes cannot be saved from the browser" in resp.json()["detail"]


def test_validate_repo_prevents_space_collisions() -> None:
    _, _, s1 = live_api._validate_repo("a-b", "c")  # noqa: SLF001
    _, _, s2 = live_api._validate_repo("a_b", "c")  # noqa: SLF001
    _, _, s3 = live_api._validate_repo("foo.bar", "baz")  # noqa: SLF001
    _, _, s4 = live_api._validate_repo("foo-bar", "baz")  # noqa: SLF001
    assert s1 != s2
    assert s3 != s4
    assert len(s1) <= 64
    assert s1 == live_api._validate_repo("A-B", "C")[2]  # noqa: SLF001


def test_auth_login_and_callback_redirects(monkeypatch: pytest.MonkeyPatch) -> None:
    for k in ("GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET", "SESSION_SECRET"):
        monkeypatch.delenv(k, raising=False)
    client = TestClient(live_api.app)
    r_unconf = client.get("/api/auth/login", follow_redirects=False)
    assert r_unconf.status_code == 302
    assert r_unconf.headers["location"] == "/?auth_error=not_configured#workspace"

    _set_server_env(monkeypatch)
    r_login = client.get("/api/auth/login", follow_redirects=False)
    assert r_login.status_code == 302
    loc = r_login.headers["location"]
    assert loc.startswith("https://github.com/login/oauth/authorize?")
    assert "client_id=gh_client_id_test" in loc
    assert live_api.OAUTH_STATE_COOKIE in r_login.cookies

    r_denied = client.get("/api/auth/callback?error=access_denied", follow_redirects=False)
    assert r_denied.status_code == 302
    assert r_denied.headers["location"] == "/?auth_error=access_denied#workspace"


def test_check_endpoint_calls_real_memory_recall_and_flags_dead_end(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_server_env(monkeypatch)
    cookie = live_api._seal_session({"login": "alice", "gh_token": "tok_123"})  # noqa: SLF001

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/briefing":
            return httpx.Response(
                200,
                headers={"X-Request-ID": "req_live_check_1"},
                json={"briefing": "- [DEAD END] config.py sorting lists breaks tag priority order"},
            )
        return httpx.Response(404, headers={"X-Request-ID": "req_404"}, json={"error": {"message": "not found"}})

    mock_http = httpx.Client(
        transport=httpx.MockTransport(handler),
        event_hooks={"request": [memory._record_request_start], "response": [memory._record_response_audit]},  # noqa: SLF001
    )
    memory.clear_audit_log()
    memory.set_test_http_client(mock_http)
    try:
        client = TestClient(live_api.app)
        client.cookies.set(live_api.SESSION_COOKIE, cookie)
        patch_text = (
            "diff --git a/demo-app/config.py b/demo-app/config.py\n"
            "+++ b/demo-app/config.py\n"
            "+sorted_tags = sorted(tags)\n"
        )
        with patch.object(live_api, "_verify_repo_access", new=AsyncMock(return_value={"default_branch": "main"})):
            resp = client.post("/api/repos/alice/demo/check", json={"patch": patch_text})
        assert resp.status_code == 200
        body = resp.json()
        assert body["space_id"] == live_api._validate_repo("alice", "demo")[2]  # noqa: SLF001
        assert body["space_id"].startswith("repo_alice_demo_")
        assert body["status"] == "warning"
        assert len(body["findings"]) == 1
        assert "req_live_check_1" in body["x_request_ids"]
        assert body["wrapped_memory"].startswith("<memory>")
        assert "gh_client_secret_test" not in json.dumps(body)
        assert "gnf_test_server_secret_123456" not in json.dumps(body)
    finally:
        memory.set_test_http_client(None)
        memory.clear_audit_log()
