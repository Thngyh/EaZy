"""Permanent Staging security regressions; no cloud identity or data operations."""

import asyncio
import http.client
import io
import json
import logging
import threading
import time
from unittest.mock import Mock

import httpx
import pytest
import uvicorn
from cloud_support import clean_cloud_environment, staging
from fastapi.testclient import TestClient
from management_support import FixtureIdentity, MemoryRepository
from telemetry_support import MemoryProjection

from eazy.config import Settings
from eazy.domain import AppError
from eazy.logging import JsonFormatter
from eazy.main import create_app
from eazy.staging_security import MAX_BODY_BYTES, StagingRequestLimits, StagingRequestLog


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    clean_cloud_environment(monkeypatch)


def application(staging_mode=True):
    identity = FixtureIdentity()
    return create_app(
        staging() if staging_mode else Settings(_env_file=None, EAZY_ENV="test"),
        verifier=identity,
        identities=identity,
        management_repository=MemoryRepository(),
        telemetry_projection=MemoryProjection(),
    )


@pytest.fixture
def client():
    with TestClient(application()) as api:
        yield api


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"])
@pytest.mark.parametrize("authenticated", [False, True])
def test_staging_docs_are_not_public_or_enabled_by_identity(client, path, authenticated):
    headers = {"Authorization": "Bearer owner-a"} if authenticated else {}
    response = client.get(path, headers=headers)
    assert response.status_code == 404
    assert response.headers["cache-control"] == "private, no-store"


def test_local_documentation_contract_is_unchanged():
    with TestClient(application(False)) as api:
        assert api.get("/docs").status_code == 200
        assert api.get("/redoc").status_code == 200
        assert api.get("/openapi.json").status_code == 200
        assert "cache-control" not in api.get("/api/v1/health").headers


@pytest.mark.parametrize(
    "method,path,body,authenticated,status",
    [
        ("GET", "/api/v1/me", None, True, 200),
        ("GET", "/api/v1/me", None, False, 401),
        ("GET", "/api/v1/wallets/personal", None, True, 403),
        ("GET", "/not-a-route", None, False, 404),
        ("POST", "/api/v1/me", {}, True, 405),
        ("POST", "/api/v1/auth/verify", {}, True, 422),
    ],
)
def test_private_cache_and_minimal_headers_cover_success_and_errors(
    client, method, path, body, authenticated, status
):
    headers = {"Authorization": "Bearer owner-a"} if authenticated else {}
    r = client.request(method, path, json=body, headers=headers)
    assert r.status_code == status
    assert r.headers["cache-control"] == "private, no-store"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert "strict-transport-security" not in r.headers
    assert "content-security-policy" not in r.headers
    assert r.headers["x-request-id"]


@pytest.mark.parametrize("status", [409, 429, 500, 503])
def test_domain_failures_keep_status_code_and_no_store(client, status):
    @client.app.get("/api/v1/failure")
    def failure():
        raise AppError("EXPECTED_DOMAIN", "Expected.", status, status == 503)

    r = client.get("/api/v1/failure")
    assert r.status_code == status
    assert r.json()["error"]["code"] == "EXPECTED_DOMAIN"
    assert r.json()["error"]["retryable"] == (status == 503)
    assert r.headers["cache-control"] == "private, no-store"


def test_unhandled_failure_is_sanitized_and_uncacheable(client):
    @client.app.get("/api/v1/failure")
    def failure():
        raise RuntimeError("private-upstream-value")

    r = client.get("/api/v1/failure")
    assert r.status_code == 500 and "private-upstream-value" not in r.text
    assert r.json()["error"]["code"] == "INTERNAL_ERROR"
    assert r.headers["cache-control"] == "private, no-store"


def test_anonymous_health_has_separate_no_store_policy_and_same_contract(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert r.json() == {
        "status": "ok",
        "environment": "staging",
        "firebase_mode": "cloud",
        "project_id": staging().project_id,
    }


@pytest.mark.parametrize(
    "method,path", [("POST", "/api/v1/auth/verify"), ("OPTIONS", "/api/v1/me")]
)
@pytest.mark.parametrize(
    "origin", ["https://staging.example.test", "https://unlisted.example.test"]
)
def test_oversize_is_rejected_before_identity_and_preserves_exact_cors(
    client, monkeypatch, method, path, origin
):
    auth = Mock(side_effect=AssertionError("Identity must not run"))
    monkeypatch.setattr(client.app.state.authentication, "authenticate", auth)
    r = client.request(
        method,
        path,
        content=b"x" * (MAX_BODY_BYTES + 1),
        headers={"Origin": origin, "Authorization": "Bearer synthetic-sensitive"},
    )
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "REQUEST_TOO_LARGE"
    assert r.headers["cache-control"] == "private, no-store"
    assert r.json()["error"]["request_id"] == r.headers["x-request-id"]
    assert r.headers.get("access-control-allow-origin") == (
        origin if origin == staging().origins[0] else None
    )
    assert "synthetic-sensitive" not in r.text
    auth.assert_not_called()


def test_valid_web_and_native_requests_and_preflight_still_work(client):
    for origin in [None, "https://staging.example.test"]:
        headers = {"Authorization": "Bearer owner-a"}
        if origin:
            headers["Origin"] = origin
        r = client.post("/api/v1/auth/verify", json={"platform": "OWNER_ANDROID"}, headers=headers)
        assert r.status_code == 200 and r.json()["role"] == "OWNER"
    r = client.options(
        "/api/v1/auth/verify",
        headers={
            "Origin": "https://staging.example.test",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == staging().origins[0]
    assert r.headers["cache-control"] == "private, no-store"


def scope(headers=()):
    return {
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "path": "/probe",
        "headers": list(headers),
        "state": {},
    }


async def exchange(guard, headers=(), chunks=None, receiver=None):
    events = list(chunks or [{"type": "http.request", "body": b"", "more_body": False}])
    sent, reads = [], []

    async def receive():
        reads.append(True)
        if receiver:
            return await receiver()
        return events.pop(0)

    async def send(message):
        sent.append(message)

    await guard(scope(headers), receive, send)
    return sent, reads


async def echo(scope, receive, send):
    message = await receive()
    body = message["body"]
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": body})


@pytest.mark.parametrize("length", [0, 1, MAX_BODY_BYTES])
def test_exact_byte_boundaries_are_accepted_and_replayed_once(length):
    guard = StagingRequestLimits(echo, [])
    body = b"a" * length
    sent, _ = asyncio.run(
        exchange(
            guard,
            [(b"content-length", str(length).encode())],
            [{"type": "http.request", "body": body}],
        )
    )
    assert sent[0]["status"] == 200 and sent[1]["body"] == body
    assert guard.active == 0


@pytest.mark.parametrize(
    "headers",
    [
        [(b"content-length", b"-1")],
        [(b"content-length", b"")],
        [(b"content-length", b"1,1")],
        [(b"content-length", b"1"), (b"content-length", b"1")],
        [(b"content-length", b"1"), (b"transfer-encoding", b"chunked")],
        [(b"transfer-encoding", b"gzip")],
        [(b"content-length", b"9" * 10000)],
    ],
)
def test_malicious_framing_rejected_without_body_read(headers):
    guard = StagingRequestLimits(echo, [])
    sent, reads = asyncio.run(exchange(guard, headers))
    assert sent[0]["status"] == 400 and not reads and guard.active == 0


def test_declared_oversize_rejected_without_consuming_stream():
    guard = StagingRequestLimits(echo, [])
    sent, reads = asyncio.run(exchange(guard, [(b"content-length", b"65537")]))
    assert sent[0]["status"] == 413 and not reads


@pytest.mark.parametrize("headers", [[], [(b"transfer-encoding", b"chunked")]])
def test_chunked_or_unknown_length_overflow_never_enters_downstream(headers):
    downstream = Mock(side_effect=AssertionError("No downstream processing"))
    guard = StagingRequestLimits(downstream, [])
    events = [
        {"type": "http.request", "body": b"x" * MAX_BODY_BYTES, "more_body": True},
        {"type": "http.request", "body": b"x", "more_body": True},
    ]
    sent, reads = asyncio.run(exchange(guard, headers, events))
    assert sent[0]["status"] == 413 and len(reads) == 2
    assert b"connection" not in dict(sent[0]["headers"])
    downstream.assert_not_called()
    assert guard.active == 0


def test_utf8_byte_count_and_fragment_replay():
    guard = StagingRequestLimits(echo, [])
    body = "测量".encode()
    events = [
        {"type": "http.request", "body": body[:2], "more_body": True},
        {"type": "http.request", "body": body[2:], "more_body": False},
    ]
    sent, reads = asyncio.run(
        exchange(guard, [(b"content-length", str(len(body)).encode())], events)
    )
    assert sent[1]["body"] == body and len(reads) == 2


@pytest.mark.parametrize(
    "event", [{"type": "http.request", "body": b"x"}, {"type": "http.disconnect"}]
)
def test_mismatched_length_or_disconnect_cannot_start_handler(event):
    downstream = Mock(side_effect=AssertionError("Must not process incomplete body"))
    sent, _ = asyncio.run(
        exchange(StagingRequestLimits(downstream, []), [(b"content-length", b"2")], [event])
    )
    assert sent[0]["status"] == 400
    downstream.assert_not_called()


def test_body_timeout_is_total_and_releases_capacity(monkeypatch):
    real_timeout = asyncio.timeout
    deadlines = []

    def total_timeout(value):
        deadlines.append(value)
        return real_timeout(value)

    monkeypatch.setattr(asyncio, "timeout", total_timeout)

    async def scenario():
        reads = 0

        async def slow():
            nonlocal reads
            reads += 1
            if reads < 3:
                return {"type": "http.request", "body": b"x", "more_body": True}
            await asyncio.Event().wait()

        # Leave time for the two queued frames on a busy Windows build host.
        # The test still checks that one timeout governs the entire body.
        guard = StagingRequestLimits(echo, [], body_read_seconds=1.0)
        sent, _ = await exchange(guard, receiver=slow)
        assert sent[0]["status"] == 408 and reads == 3 and guard.active == 0
        assert deadlines == [1.0]

    asyncio.run(scenario())


def test_body_deadline_does_not_cancel_started_handler():
    async def scenario():
        async def handler(scope, receive, send):
            await receive()
            await asyncio.sleep(0.03)
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"committed"})

        guard = StagingRequestLimits(handler, [], body_read_seconds=0.01)
        sent, _ = await exchange(guard)
        assert sent[1]["body"] == b"committed" and guard.active == 0

    asyncio.run(scenario())


def test_capacity_rejection_has_no_body_or_business_work_and_recovers():
    async def scenario():
        entered, release = asyncio.Event(), asyncio.Event()

        async def handler(scope, receive, send):
            entered.set()
            await release.wait()
            await echo(scope, receive, send)

        guard = StagingRequestLimits(handler, [], max_in_flight=1)
        first = asyncio.create_task(exchange(guard))
        await entered.wait()
        sent, reads = await exchange(guard)
        assert sent[0]["status"] == 503 and not reads
        assert dict(sent[0]["headers"])[b"retry-after"] == b"1"
        release.set()
        await first
        sent, _ = await exchange(guard)
        assert sent[0]["status"] == 200 and guard.active == 0

    asyncio.run(scenario())


def test_handler_failure_releases_capacity():
    async def broken(*args):
        raise RuntimeError("synthetic")

    guard = StagingRequestLimits(broken, [])
    with pytest.raises(RuntimeError):
        asyncio.run(exchange(guard))
    assert guard.active == 0


def test_request_log_bounds_samples_preserves_aggregate_counts_and_redacts():
    buffer = io.StringIO()
    handler = logging.StreamHandler(buffer)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("eazy-security-contract")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    now = [0.0]
    audit = StagingRequestLog(lambda: now[0])
    try:
        for status in [200] * 100 + [401] * 100 + [500] * 100:
            audit.record(logger, "synthetic-request", "GET", "/api/v1/me", status)
        assert len(buffer.getvalue().splitlines()) == 10
        now[0] = 60
        audit.record(logger, "new-request", "GET", "/api/v1/health", 200)
        audit.flush(logger)
        rows = [json.loads(line) for line in buffer.getvalue().splitlines()]
        summary = next(r for r in rows if r["event"] == "request_summary")
        assert summary["status_counts"] == {"200": 100, "401": 100, "500": 100}
        assert summary["sampled"] == 10 and summary["suppressed"] == 290
        assert summary["level"] == "ERROR"
        assert rows[-1]["status_counts"] == {"200": 1}
    finally:
        logger.removeHandler(handler)


@pytest.mark.parametrize("body_kind", ["chunked", "content-length"])
@pytest.mark.parametrize("trial", range(3))
def test_real_http_chunked_requests_respect_same_limits(body_kind, trial):
    import socket

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(16)
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(application(), log_config=None, access_log=False))
    thread = threading.Thread(target=lambda: server.run(sockets=[listener]), daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while not server.started:
            assert thread.is_alive() and time.monotonic() < deadline
            time.sleep(0.01)
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=5) as api:
            r = api.post(
                "/api/v1/auth/verify",
                content=iter([b'{"platform":', b'"OWNER_WEB"}']),
                headers={"Authorization": "Bearer owner-a", "Content-Type": "application/json"},
            )
            assert r.status_code == 200
            r = api.post(
                "/api/v1/auth/verify",
                content=(
                    iter([b"x" * MAX_BODY_BYTES, b"x"])
                    if body_kind == "chunked"
                    else b"x" * (MAX_BODY_BYTES + 1)
                ),
                headers={
                    "Authorization": "Bearer owner-a",
                    "Content-Type": "application/json",
                    "Origin": staging().origins[0],
                },
            )
            assert r.status_code == 413 and r.headers["cache-control"] == "private, no-store"
            assert r.headers["access-control-allow-origin"] == staging().origins[0]
            assert api.get("/api/v1/health").status_code == 200
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            connection.putrequest("POST", "/api/v1/auth/verify")
            connection.putheader("Content-Length", str(MAX_BODY_BYTES + 1))
            connection.putheader("Expect", "100-continue")
            connection.endheaders()
            response = connection.getresponse()
            assert response.status == 413
            assert response.getheader("Connection") != "close"
            response.read()
        finally:
            connection.close()
    finally:
        server.should_exit = True
        thread.join(10)
        listener.close()
        assert not thread.is_alive()


@pytest.mark.parametrize("coding", [b"chunked", b"Chunked", b" CHUNKED "])
def test_valid_chunked_coding_is_case_insensitive(coding):
    sent, _ = asyncio.run(
        exchange(
            StagingRequestLimits(echo, []),
            [(b"transfer-encoding", coding)],
            [{"type": "http.request", "body": b"valid"}],
        )
    )
    assert sent[0]["status"] == 200 and sent[1]["body"] == b"valid"


def test_staging_logs_do_not_include_request_secrets_and_flush_on_shutdown():
    buffer = io.StringIO()
    handler = logging.StreamHandler(buffer)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("eazy")
    logger.addHandler(handler)
    try:
        with TestClient(application()) as api:
            api.post(
                "/api/v1/auth/verify?token=secret-query-value",
                json={"platform": "secret-body-value"},
                headers={"Authorization": "Bearer secret-header-value"},
            )
            api.get("/secret-route-value")
            api.get("/api/v1/health")
        text = buffer.getvalue()
        assert all(
            secret not in text
            for secret in [
                "secret-query-value",
                "secret-body-value",
                "secret-header-value",
                "secret-route-value",
            ]
        )
        rows = [json.loads(line) for line in text.splitlines()]
        assert rows[-1]["event"] == "request_summary"
        assert rows[-1]["status_counts"] == {"401": 1, "404": 1, "200": 1}
    finally:
        logger.removeHandler(handler)


def test_largest_permitted_valid_json_reaches_existing_api(client):
    body = b'{"platform":"OWNER_WEB"}'
    body += b" " * (MAX_BODY_BYTES - len(body))
    r = client.post(
        "/api/v1/auth/verify",
        content=body,
        headers={"Authorization": "Bearer owner-a", "Content-Type": "application/json"},
    )
    assert r.status_code == 200 and r.json() == {"uid": "owner-a", "role": "OWNER"}


def test_disabling_docs_preserves_all_programmatic_business_api_contracts():
    stage = application().openapi()
    local = application(False).openapi()
    assert stage["paths"] == local["paths"]
    assert stage["components"] == local["components"]
