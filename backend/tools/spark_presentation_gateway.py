"""Loopback gateway for a temporary, account-scoped Spark presentation."""

import argparse
import hashlib
import json
import re
import ssl
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
from uuid import uuid4

import anyio
import httpx
import requests
import uvicorn
from cachecontrol import CacheControl
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.id_token import verify_firebase_token

PROJECT = "eazy-staging-4aca4"
UPSTREAM = "https://127.0.0.1:18443/api/v1/"
ORIGIN = re.compile(r"https://[a-z0-9]+(?:-[a-z0-9]+)*\.trycloudflare\.com")
API_GROUPS = {
    "me",
    "auth",
    "account",
    "properties",
    "join-requests",
    "tenancies",
    "monitoring-points",
    "wallets",
    "financial",
    "notifications",
    "analysis",
    "demonstrations",
    "devices",
    "units",
}
BODY_LIMIT = 512 * 1024


def error(status, code, message):
    return JSONResponse(
        {"error": {"code": code, "message": message, "request_id": uuid4().hex}},
        status_code=status,
        headers={"Cache-Control": "no-store"},
    )


def allowed_path(path):
    if not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*", path):
        return False
    if path.split("/", 1)[0] not in API_GROUPS:
        return False
    return path not in {
        "account/registration-draft",
        "account/onboarding",
        "notifications/push-device",
    } and not path.endswith("/deliver-mock")


def create_gateway(web_dir, origin, accounts, ca, *, verifier=None, transport=None):
    if not ORIGIN.fullmatch(origin):
        raise ValueError("Use the exact temporary HTTPS presentation hostname")
    if set(accounts.values()) != {"OWNER", "TENANT"} or len(accounts) != 2:
        raise ValueError("Use two explicitly authorized presentation identities")
    if not (Path(web_dir) / "index.html").is_file():
        raise ValueError("Build the presentation Web application first")
    host = origin.removeprefix("https://")
    invite_hashes = set()
    certificate_session = CacheControl(requests.Session())
    certificate_request = GoogleRequest(session=certificate_session)
    certificate_lock = Lock()

    def verify(token):
        if verifier is not None:
            return verifier(token)
        with certificate_lock:
            return verify_firebase_token(token, certificate_request, audience=PROJECT)

    @asynccontextmanager
    async def lifespan(app):
        async with httpx.AsyncClient(
            verify=ssl.create_default_context(cafile=ca) if isinstance(ca, str) else ca,
            trust_env=False,
            follow_redirects=False,
            timeout=httpx.Timeout(45, connect=5),
            transport=transport,
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=4),
        ) as upstream:
            app.state.upstream = upstream
            yield
        certificate_session.close()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def origin_boundary(request, call_next):
        if request.headers.get("host") != host:
            return error(421, "WRONG_HOST", "Use the presentation link.")
        if request.headers.get("origin", origin) != origin:
            return error(403, "WRONG_ORIGIN", "Presentation requests require their own origin.")
        response = await call_next(request)
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.api_route("/api/v1/{path:path}", methods=["GET", "POST", "PATCH"])
    async def proxy(path: str, request: Request):
        health = path == "health" and request.method == "GET"
        if not health and not allowed_path(path):
            return error(404, "NOT_FOUND", "This route is unavailable in the presentation.")
        headers = {}
        if not health:
            authorization = request.headers.get("authorization", "")
            if not authorization.startswith("Bearer ") or len(authorization) > 8192:
                return error(401, "AUTH_REQUIRED", "Sign in to a presentation account.")
            try:
                claims = await anyio.to_thread.run_sync(verify, authorization[7:])
                uid = claims.get("sub")
                if (
                    claims.get("iss") != f"https://securetoken.google.com/{PROJECT}"
                    or claims.get("aud") != PROJECT
                    or claims.get("email_verified") is not True
                    or uid not in accounts
                    or claims.get("eazy_role") != accounts[uid]
                ):
                    return error(
                        403,
                        "PRESENTATION_ACCOUNT_REQUIRED",
                        "Use an authorized presentation account.",
                    )
            except Exception:
                return error(401, "INVALID_IDENTITY", "Sign in again to a presentation account.")
            headers["Authorization"] = authorization
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > BODY_LIMIT:
                return error(413, "REQUEST_TOO_LARGE", "The request is too large.")
            body.extend(chunk)
        if request.method != "GET":
            if not request.headers.get("content-type", "").startswith("application/json"):
                return error(415, "INVALID_REQUEST", "Use a JSON request.")
            headers["Content-Type"] = "application/json"
        if "origin" in request.headers:
            headers["Origin"] = origin
        if path == "join-requests" and request.method == "POST":
            try:
                code = json.loads(body)["code"]
                digest = hashlib.sha256(code.encode()).hexdigest()
            except (ValueError, TypeError, KeyError, AttributeError):
                return error(422, "INVALID_REQUEST", "Enter a presentation join code.")
            if digest not in invite_hashes:
                return error(
                    403,
                    "PRESENTATION_INVITE_REQUIRED",
                    "Use a join code created in this presentation.",
                )

        try:
            upstream = await request.app.state.upstream.request(
                request.method,
                UPSTREAM + path,
                headers=headers,
                params=request.query_params.multi_items(),
                content=bytes(body),
            )
        except httpx.RequestError:
            return error(503, "STAGING_UNAVAILABLE", "The Staging API is temporarily unavailable.")
        if not 200 <= upstream.status_code < 300 and not 400 <= upstream.status_code < 600:
            return error(
                502, "INVALID_UPSTREAM", "The Staging API returned an unexpected response."
            )
        if (
            upstream.status_code == 201
            and request.method == "POST"
            and re.fullmatch(r"properties/[A-Za-z0-9_-]+/join-codes", path)
        ):
            code = upstream.json().get("code")
            if isinstance(code, str):
                invite_hashes.add(hashlib.sha256(code.encode()).hexdigest())
        return Response(
            upstream.content,
            status_code=upstream.status_code,
            media_type="application/json",
            headers={"X-Request-ID": upstream.headers.get("X-Request-ID", uuid4().hex)},
        )

    app.mount("/", StaticFiles(directory=web_dir, html=True))
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--web-dir", type=Path, required=True)
    parser.add_argument("--allowlist", type=Path, required=True)
    parser.add_argument("--ca", type=Path, required=True)
    args = parser.parse_args()
    accounts = json.loads(args.allowlist.read_text(encoding="utf-8"))
    app = create_gateway(args.web_dir, args.origin, accounts, str(args.ca))
    uvicorn.run(app, host="127.0.0.1", port=18445, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
