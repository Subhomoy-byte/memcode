"""Vercel Serverless FastAPI backend for RelayMemory (PS-05).

Provides real GitHub OAuth login, GitHub repository connection, and live
per-repo memory actions backed strictly by `memory.py` (never imports `geniffy`).

Environment variables (server-side ONLY — never exposed to the browser):
  GENIFFY_API_KEY       Required for live Geniffy calls via memory.py
  GITHUB_CLIENT_ID      Required for GitHub OAuth login
  GITHUB_CLIENT_SECRET  Required for GitHub OAuth login
  SESSION_SECRET        Required secret used to derive Fernet session encryption key
  PUBLIC_BASE_URL       Optional override (default inferred from request origin)
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
DASHBOARD_DIR = REPO_ROOT / "dashboard"
for _p in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import check_pr  # noqa: E402
import memory  # noqa: E402

app = FastAPI(title="RelayMemory Live API", version="1.0.0")

SESSION_COOKIE = "rm_session"
OAUTH_STATE_COOKIE = "rm_oauth_state"
SESSION_TTL_SECONDS = 60 * 60 * 12  # 12 hours
STATE_TTL_SECONDS = 60 * 10  # 10 minutes
MAX_DIFF_BYTES = 64 * 1024  # 64 KB cap per pasted/fetched diff

_REPO_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
_SAFE_SPACE_RE = re.compile(r"[^a-z0-9_-]+")
_GITHUB_API = "https://api.github.com"


# ---------------------------------------------------------------------------
# Helpers: config, encrypted cookie sessions & repo space isolation
# ---------------------------------------------------------------------------

def _missing_env() -> List[str]:
    required = ("GENIFFY_API_KEY", "GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET", "SESSION_SECRET")
    return [name for name in required if not os.environ.get(name, "").strip()]


def _auth_configured() -> bool:
    return all(
        bool(os.environ.get(k, "").strip())
        for k in ("GITHUB_CLIENT_ID", "GITHUB_CLIENT_SECRET", "SESSION_SECRET")
    )


def _geniffy_configured() -> bool:
    return bool(os.environ.get("GENIFFY_API_KEY", "").strip())


def _fernet() -> Fernet:
    raw = os.environ.get("SESSION_SECRET", "").strip()
    if not raw:
        raise HTTPException(status_code=503, detail="SESSION_SECRET is not configured on the server.")
    digest = hashlib.sha256(raw.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _is_secure_request(request: Request) -> bool:
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip().lower()
    return proto == "https"


def _base_url(request: Request) -> str:
    override = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if override:
        return override
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip()
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host}".rstrip("/")


def _seal_session(data: Dict[str, Any]) -> str:
    payload = {**data, "exp": int(time.time()) + SESSION_TTL_SECONDS}
    return _fernet().encrypt(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii")


def _read_session(request: Request) -> Optional[Dict[str, Any]]:
    token = request.cookies.get(SESSION_COOKIE)
    if not token or not os.environ.get("SESSION_SECRET", "").strip():
        return None
    try:
        # Reject any trailing characters after base64 padding (b64decode ignores them).
        raw_token = base64.urlsafe_b64decode(token.encode("ascii"))
        if base64.urlsafe_b64encode(raw_token).decode("ascii") != token:
            return None
        raw = _fernet().decrypt(token.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
    except (InvalidToken, ValueError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict) or int(data.get("exp") or 0) < int(time.time()):
        return None
    if not data.get("login") or not data.get("gh_token"):
        return None
    return data


def _require_session(request: Request) -> Dict[str, Any]:
    session = _read_session(request)
    if not session:
        raise HTTPException(status_code=401, detail="Please sign in with GitHub first.")
    return session


def _validate_repo(owner: str, repo: str) -> Tuple[str, str, str]:
    if not (_REPO_SEGMENT_RE.match(owner) and _REPO_SEGMENT_RE.match(repo)) or ".." in owner or ".." in repo:
        raise HTTPException(status_code=400, detail="Invalid repository name.")
    full_name = f"{owner}/{repo}".lower()
    digest = hashlib.sha256(full_name.encode("utf-8")).hexdigest()[:8]
    raw_slug = _SAFE_SPACE_RE.sub("_", f"repo_{owner}_{repo}".lower()).strip("_") or "repo"
    # Keep prefix readable while guaranteeing unique spaces even across punctuation/length collisions.
    space_slug = f"{raw_slug[:55].rstrip('_')}_{digest}"
    return owner, repo, space_slug


def _github_headers(token: str, accept: str = "application/vnd.github+json") -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": accept,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "RelayMemory-App/1.0",
    }


async def _verify_repo_access(token: str, owner: str, repo: str) -> Dict[str, Any]:
    """Ensure the signed-in user actually has access to owner/repo on GitHub (blocks IDOR)."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{_GITHUB_API}/repos/{owner}/{repo}", headers=_github_headers(token))
    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail=f"Repository '{owner}/{repo}' not found or not accessible.")
    if resp.status_code in (401, 403):
        raise HTTPException(status_code=403, detail=f"GitHub denied access to '{owner}/{repo}'.")
    if resp.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"GitHub API returned HTTP {resp.status_code}.")
    return resp.json()


async def _fetch_latest_commit_diff(token: str, owner: str, repo: str, default_branch: str) -> Tuple[str, str]:
    """Fetch unified diff of the latest commit on the repository's default branch."""
    async with httpx.AsyncClient(timeout=20.0) as client:
        c_resp = await client.get(
            f"{_GITHUB_API}/repos/{owner}/{repo}/commits",
            params={"sha": default_branch, "per_page": 1},
            headers=_github_headers(token),
        )
        if c_resp.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"Could not list commits (HTTP {c_resp.status_code}).")
        commits = c_resp.json()
        if not commits:
            return "", "empty repository"
        sha = str(commits[0].get("sha") or "")
        short_sha = sha[:7]
        diff_resp = await client.get(
            f"{_GITHUB_API}/repos/{owner}/{repo}/commits/{sha}",
            headers=_github_headers(token, accept="application/vnd.github.v3.diff"),
        )
        if diff_resp.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"Could not load diff for {short_sha} (HTTP {diff_resp.status_code}).")
        return diff_resp.text[:MAX_DIFF_BYTES], f"{owner}/{repo}@{short_sha}"


@app.middleware("http")
async def add_security_headers(request: Request, call_next: Any) -> Response:
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class CheckDiffRequest(BaseModel):
    patch: Optional[str] = Field(default=None, max_length=MAX_DIFF_BYTES)


class SaveNoteRequest(BaseModel):
    kind: str = Field(default="dead_end")
    text: str = Field(min_length=3, max_length=4000)
    task: Optional[str] = Field(default="general", max_length=80)


class InvalidateMemoryRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


# ---------------------------------------------------------------------------
# Static dashboard routes (served directly when Vercel runs FastAPI app)
# ---------------------------------------------------------------------------

@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
@app.api_route("/index.html", methods=["GET", "HEAD"], include_in_schema=False)
def serve_dashboard_index() -> FileResponse:
    index_path = DASHBOARD_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="Dashboard index not found.")
    return FileResponse(index_path, media_type="text/html; charset=utf-8")


@app.api_route("/data.json", methods=["GET", "HEAD"], include_in_schema=False)
def serve_dashboard_data() -> FileResponse:
    data_path = DASHBOARD_DIR / "data.json"
    if not data_path.is_file():
        raise HTTPException(status_code=404, detail="Dashboard data not found.")
    return FileResponse(data_path, media_type="application/json")


# ---------------------------------------------------------------------------
# Status & OAuth routes
# ---------------------------------------------------------------------------

@app.get("/api/status")
def api_status(request: Request) -> Dict[str, Any]:
    session = _read_session(request)
    user = None
    if session:
        user = {
            "login": session["login"],
            "avatar_url": session.get("avatar_url"),
            "html_url": session.get("html_url"),
        }
    return {
        "auth_configured": _auth_configured(),
        "geniffy_configured": _geniffy_configured(),
        "missing_env": _missing_env(),
        "callback_url": f"{_base_url(request)}/api/auth/callback",
        "authenticated": bool(user),
        "user": user,
        "sla": memory.get_health_summary(),
    }


@app.get("/api/auth/login")
def auth_login(request: Request) -> RedirectResponse:
    if not _auth_configured():
        return RedirectResponse(url="/?auth_error=not_configured#workspace", status_code=302)
    client_id = os.environ["GITHUB_CLIENT_ID"].strip()
    state = secrets.token_urlsafe(32)
    params = urlencode({
        "client_id": client_id,
        "redirect_uri": f"{_base_url(request)}/api/auth/callback",
        "scope": "read:user repo",
        "state": state,
    })
    resp = RedirectResponse(url=f"https://github.com/login/oauth/authorize?{params}", status_code=302)
    resp.set_cookie(
        key=OAUTH_STATE_COOKIE,
        value=state,
        max_age=STATE_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        secure=_is_secure_request(request),
        path="/",
    )
    return resp


@app.get("/api/auth/callback")
async def auth_callback(request: Request, code: str = "", state: str = "", error: str = "") -> RedirectResponse:
    if not _auth_configured():
        return RedirectResponse(url="/?auth_error=not_configured#workspace", status_code=302)
    if error:
        resp = RedirectResponse(url="/?auth_error=access_denied#workspace", status_code=302)
        resp.delete_cookie(OAUTH_STATE_COOKIE, path="/")
        return resp
    expected_state = request.cookies.get(OAUTH_STATE_COOKIE, "")
    if not code or not state or not expected_state or not hmac.compare_digest(state, expected_state):
        return RedirectResponse(url="/?auth_error=invalid_state#workspace", status_code=302)

    client_id = os.environ["GITHUB_CLIENT_ID"].strip()
    client_secret = os.environ["GITHUB_CLIENT_SECRET"].strip()
    async with httpx.AsyncClient(timeout=15.0) as client:
        tok_resp = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": f"{_base_url(request)}/api/auth/callback",
            },
        )
        if tok_resp.status_code >= 400:
            return RedirectResponse(url="/?auth_error=token_exchange_failed#workspace", status_code=302)
        tok_body = tok_resp.json()
        gh_token = str(tok_body.get("access_token") or "").strip()
        if not gh_token:
            return RedirectResponse(url="/?auth_error=missing_token#workspace", status_code=302)

        user_resp = await client.get(f"{_GITHUB_API}/user", headers=_github_headers(gh_token))
        if user_resp.status_code >= 400:
            return RedirectResponse(url="/?auth_error=user_lookup_failed#workspace", status_code=302)
        user_body = user_resp.json()

    sealed = _seal_session({
        "login": str(user_body.get("login") or ""),
        "avatar_url": str(user_body.get("avatar_url") or ""),
        "html_url": str(user_body.get("html_url") or ""),
        "gh_token": gh_token,
    })
    resp = RedirectResponse(url="/#workspace", status_code=302)
    resp.delete_cookie(OAUTH_STATE_COOKIE, path="/")
    resp.set_cookie(
        key=SESSION_COOKIE,
        value=sealed,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        secure=_is_secure_request(request),
        path="/",
    )
    return resp


@app.post("/api/auth/logout")
def auth_logout() -> JSONResponse:
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(SESSION_COOKIE, path="/")
    resp.delete_cookie(OAUTH_STATE_COOKIE, path="/")
    return resp


# ---------------------------------------------------------------------------
# Authenticated GitHub repo & live Geniffy memory routes
# ---------------------------------------------------------------------------

@app.get("/api/repos")
async def list_repos(request: Request) -> Dict[str, Any]:
    session = _require_session(request)
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{_GITHUB_API}/user/repos",
            params={"per_page": 50, "sort": "updated", "affiliation": "owner,collaborator,organization_member"},
            headers=_github_headers(session["gh_token"]),
        )
    if resp.status_code == 401:
        raise HTTPException(status_code=401, detail="GitHub session expired. Please sign in again.")
    if resp.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"GitHub API returned HTTP {resp.status_code}.")

    repos = []
    for item in resp.json():
        full_name = str(item.get("full_name") or "")
        if "/" not in full_name:
            continue
        owner, name = full_name.split("/", 1)
        _, _, space_id = _validate_repo(owner, name)
        repos.append({
            "full_name": full_name,
            "owner": owner,
            "name": name,
            "private": bool(item.get("private")),
            "default_branch": str(item.get("default_branch") or "main"),
            "updated_at": str(item.get("updated_at") or ""),
            "html_url": str(item.get("html_url") or ""),
            "space_id": space_id,
        })
    return {"repos": repos}


@app.get("/api/repos/{owner}/{repo}/memories")
async def repo_memories(owner: str, repo: str, request: Request) -> Dict[str, Any]:
    session = _require_session(request)
    owner, repo, space_id = _validate_repo(owner, repo)
    await _verify_repo_access(session["gh_token"], owner, repo)
    if not _geniffy_configured():
        raise HTTPException(status_code=503, detail="GENIFFY_API_KEY is not configured on the server.")

    before = len(memory.get_audit_log())
    try:
        items = memory.list_memories(space_id, limit=30)
    except memory.RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Memory server error: {type(exc).__name__}") from exc

    new_audit = memory.get_audit_log()[before:]
    return {
        "repo": f"{owner}/{repo}",
        "space_id": space_id,
        "memories": items,
        "x_request_ids": [a.x_request_id for a in new_audit if a.x_request_id],
        "sla": memory.get_health_summary(),
    }


@app.post("/api/repos/{owner}/{repo}/check")
async def check_repo_diff(owner: str, repo: str, body: CheckDiffRequest, request: Request) -> Dict[str, Any]:
    session = _require_session(request)
    owner, repo, space_id = _validate_repo(owner, repo)
    repo_meta = await _verify_repo_access(session["gh_token"], owner, repo)
    if not _geniffy_configured():
        raise HTTPException(status_code=503, detail="GENIFFY_API_KEY is not configured on the server.")

    if body.patch and body.patch.strip():
        diff_text = body.patch
        source_label = "pasted patch"
    else:
        branch = str(repo_meta.get("default_branch") or "main")
        diff_text, source_label = await _fetch_latest_commit_diff(session["gh_token"], owner, repo, branch)

    if not diff_text.strip():
        return {
            "repo": f"{owner}/{repo}",
            "space_id": space_id,
            "source": source_label,
            "status": "clean",
            "touched_files": [],
            "findings": [],
            "markdown": "### ✅ RelayMemory PR Guardrail: Clean\n\nNo code changes were found in this diff.",
            "x_request_ids": [],
        }

    touched, changed, tokens = check_pr.parse_diff(diff_text)
    cue = check_pr.build_recall_cue(touched, changed, tokens)

    before = len(memory.get_audit_log())
    try:
        wrapped = memory.recall(space_id, cue, project=repo)
    except memory.RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Memory recall failed: {type(exc).__name__}") from exc

    findings = check_pr.scan_recalled_memory(wrapped, tokens, touched)
    markdown = check_pr.render_markdown_report(
        source_label=source_label,
        team_id=space_id,
        touched_files=touched,
        cue_summary=cue,
        wrapped_briefing=wrapped,
        findings=findings,
    )
    new_audit = memory.get_audit_log()[before:]
    return {
        "repo": f"{owner}/{repo}",
        "space_id": space_id,
        "source": source_label,
        "status": "warning" if findings else "clean",
        "touched_files": touched[:20],
        "findings": findings,
        "wrapped_memory": wrapped,
        "markdown": markdown,
        "x_request_ids": [a.x_request_id for a in new_audit if a.x_request_id],
        "sla": memory.get_health_summary(),
    }


@app.post("/api/repos/{owner}/{repo}/notes")
async def save_repo_note(owner: str, repo: str, body: SaveNoteRequest, request: Request) -> Dict[str, Any]:
    session = _require_session(request)
    owner, repo, space_id = _validate_repo(owner, repo)
    await _verify_repo_access(session["gh_token"], owner, repo)
    if not _geniffy_configured():
        raise HTTPException(status_code=503, detail="GENIFFY_API_KEY is not configured on the server.")

    kind = body.kind.strip().lower()
    if kind == "working_fix":
        raise HTTPException(
            status_code=400,
            detail="Verified working fixes cannot be saved from the browser. Use memory.remember_verified_fix() locally with passing tests (exit code 0).",
        )
    if kind not in ("dead_end", "note", "handoff"):
        raise HTTPException(status_code=400, detail="Allowed kinds from browser: dead_end, note, handoff.")

    note_text = body.text.strip()
    if kind == "dead_end" and not note_text.upper().startswith("[DEAD END]"):
        note_text = f"[DEAD END] {note_text}"

    before = len(memory.get_audit_log())
    try:
        saved = memory.remember(
            space_id,
            note_text,
            meta={
                "kind": kind,
                "project": repo,
                "task": (body.task or "general").strip()[:80],
                "author": session["login"],
            },
            wait=False,
        )
    except memory.RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except memory.SecretDetectedError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Memory write failed: {type(exc).__name__}") from exc

    new_audit = memory.get_audit_log()[before:]
    return {
        "repo": f"{owner}/{repo}",
        "space_id": space_id,
        "saved": saved,
        "x_request_ids": [a.x_request_id for a in new_audit if a.x_request_id],
    }


@app.post("/api/repos/{owner}/{repo}/memories/{memory_id}/invalidate")
async def invalidate_repo_memory(
    owner: str,
    repo: str,
    memory_id: int,
    body: InvalidateMemoryRequest,
    request: Request,
) -> Dict[str, Any]:
    session = _require_session(request)
    owner, repo, space_id = _validate_repo(owner, repo)
    await _verify_repo_access(session["gh_token"], owner, repo)
    if not _geniffy_configured():
        raise HTTPException(status_code=503, detail="GENIFFY_API_KEY is not configured on the server.")

    text = body.reason.strip()
    if not text.upper().startswith("STALE:"):
        text = f"STALE: {text}"

    before = len(memory.get_audit_log())
    try:
        res = memory.correct(space_id, memory_id, text)
    except memory.RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Invalidation failed: {type(exc).__name__}") from exc

    new_audit = memory.get_audit_log()[before:]
    return {
        "repo": f"{owner}/{repo}",
        "space_id": space_id,
        "memory_id": memory_id,
        "redacted_secrets": res.get("redacted_secrets", []),
        "x_request_ids": [a.x_request_id for a in new_audit if a.x_request_id],
    }
