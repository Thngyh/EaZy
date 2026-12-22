"""Staging ingress bounds and sampled request logs; not distributed abuse prevention."""

import asyncio
import logging
import time
from collections.abc import Callable
from threading import Lock
from uuid import uuid4

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

MAX_BODY_BYTES = 65_536
BODY_READ_SECONDS = 5.0
MAX_IN_FLIGHT = 16


class StagingRequestLimits:
    """Bound buffered ingress and active requests per application process.

    No handler deadline: cancelling a running transaction cannot undo its writes.
    """

    def __init__(
        self,
        app: ASGIApp,
        allowed_origins: list[str],
        max_body_bytes: int = MAX_BODY_BYTES,
        body_read_seconds: float = BODY_READ_SECONDS,
        max_in_flight: int = MAX_IN_FLIGHT,
    ) -> None:
        self.app = app
        self.allowed_origins = frozenset(allowed_origins)
        self.max_body_bytes = max_body_bytes
        self.body_read_seconds = body_read_seconds
        self.max_in_flight = max_in_flight
        self.active = 0
        self.lock = Lock()

    async def reject(
        self, scope: Scope, receive: Receive, send: Send, status: int, code: str, message: str
    ) -> None:
        state = scope.setdefault("state", {})
        request_id = state.setdefault("request_id", uuid4().hex)
        headers = {"X-Request-ID": request_id}
        if status == 503:
            headers["Retry-After"] = "1"
        if status in {400, 408} and scope.get("http_version") in {"1.0", "1.1"}:
            # Invalid/incomplete framing is not safe to reuse. For valid-framed
            # 413/503, let the HTTP server discard the remaining upload; forcing
            # an early close can reset TCP before the client reads the error.
            headers["Connection"] = "close"
        origin = Headers(scope=scope).get("origin")
        if origin is not None:
            # Early ingress rejections precede CORSMiddleware. Retain its exact
            # configured-origin, no-credentials simple-response policy.
            headers["Access-Control-Expose-Headers"] = "X-Request-ID"
            headers["Vary"] = "Origin"
            if origin in self.allowed_origins:
                headers["Access-Control-Allow-Origin"] = origin
        response = JSONResponse(
            {
                "error": {
                    "code": code,
                    "message": message,
                    "request_id": request_id,
                    "retryable": status == 503,
                    "details": {},
                }
            },
            status_code=status,
            headers=headers,
        )
        await response(scope, receive, send)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        lengths = [v for k, v in scope["headers"] if k.lower() == b"content-length"]
        encodings = [v for k, v in scope["headers"] if k.lower() == b"transfer-encoding"]
        if (
            len(lengths) > 1
            or (lengths and encodings)
            or (encodings and (len(encodings) != 1 or encodings[0].strip().lower() != b"chunked"))
            or (
                lengths
                and (
                    not lengths[0]
                    or len(lengths[0]) > 20
                    or any(c < 48 or c > 57 for c in lengths[0])
                )
            )
        ):
            await self.reject(scope, receive, send, 400, "INVALID_REQUEST", "Invalid framing.")
            return
        declared = int(lengths[0]) if lengths else None
        if declared is not None and declared > self.max_body_bytes:
            await self.reject(
                scope, receive, send, 413, "REQUEST_TOO_LARGE", "Request body exceeds the limit."
            )
            return
        with self.lock:
            admitted = self.active < self.max_in_flight
            if admitted:
                self.active += 1
        if not admitted:
            await self.reject(
                scope, receive, send, 503, "REQUEST_CAPACITY", "Service is busy. Try later."
            )
            return
        try:
            body = bytearray()
            violation: tuple[int, str, str] | None = None
            try:
                async with asyncio.timeout(self.body_read_seconds):
                    while True:
                        event = await receive()
                        if event["type"] == "http.disconnect":
                            violation = (400, "INVALID_REQUEST", "Incomplete body.")
                            break
                        chunk = event.get("body", b"")
                        if len(body) + len(chunk) > self.max_body_bytes:
                            violation = (
                                413,
                                "REQUEST_TOO_LARGE",
                                "Request body exceeds the limit.",
                            )
                            break
                        body.extend(chunk)
                        if not event.get("more_body", False):
                            break
                        # Permit the total deadline to fire even with queued frames.
                        await asyncio.sleep(0)
            except TimeoutError:
                violation = (408, "REQUEST_TIMEOUT", "Request body was not received.")
            if violation is not None:
                await self.reject(scope, receive, send, *violation)
                return
            if declared is not None and declared != len(body):
                await self.reject(scope, receive, send, 400, "INVALID_REQUEST", "Invalid framing.")
                return
            delivered = False

            async def replay() -> Message:
                nonlocal delivered
                if delivered:
                    return await receive()
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            await self.app(scope, replay, send)
        finally:
            with self.lock:
                self.active -= 1


class StagingRequestLog:
    """At most 2 routine + 8 error samples and one summary per 60s window.

    Per-process operational samples/counts, not durable security audit evidence.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self.started = clock()
        self.counts: dict[str, int] = {}
        self.routine = 0
        self.errors = 0
        self.lock = Lock()

    def _flush(self, logger: logging.Logger) -> None:
        if self.counts:
            sampled = self.routine + self.errors
            logger.log(
                logging.ERROR if any(int(k) >= 500 for k in self.counts) else logging.INFO,
                "request_summary",
                extra={
                    "status_counts": dict(self.counts),
                    "sampled": sampled,
                    "suppressed": sum(self.counts.values()) - sampled,
                },
            )
        self.counts.clear()
        self.routine = self.errors = 0
        self.started = self.clock()

    def flush(self, logger: logging.Logger) -> None:
        with self.lock:
            self._flush(logger)

    def record(
        self, logger: logging.Logger, request_id: str, method: str, route: str, status: int
    ) -> None:
        with self.lock:
            if self.clock() - self.started >= 60:
                self._flush(logger)
            key = str(status)
            self.counts[key] = self.counts.get(key, 0) + 1
            if status >= 400:
                emit = self.errors < 8
                if emit:
                    self.errors += 1
            else:
                emit = self.routine < 2
                if emit:
                    self.routine += 1
            if emit:
                logger.log(
                    logging.ERROR if status >= 500 else logging.INFO,
                    "request_completed",
                    extra={
                        "request_id": request_id,
                        "method": method,
                        "route": route,
                        "status": status,
                    },
                )
