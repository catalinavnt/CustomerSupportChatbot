import logging
import math
import os
import time
from collections import deque
from threading import Lock
from uuid import uuid4

from starlette.responses import JSONResponse

from app.observability import log_event, request_id


class SlidingWindowLimiter:
    def __init__(self, window=60, max_keys=10000):
        self.window = window
        self.max_keys = max_keys
        self.buckets = {}
        self.lock = Lock()

    def check(self, key, limit):
        with self.lock:
            now = time.monotonic()
            cutoff = now - self.window

            # Remove expired requests and inactive clients.
            for bucket_key in list(self.buckets):
                bucket = self.buckets[bucket_key]

                while bucket and bucket[0] <= cutoff:
                    bucket.popleft()

                if not bucket:
                    del self.buckets[bucket_key]

            bucket = self.buckets.get(key)

            if bucket is None:
                # Keep memory usage bounded.
                if len(self.buckets) >= self.max_keys:
                    return self.window

                bucket = self.buckets[key] = deque()

            if len(bucket) >= limit:
                return max(
                    1,
                    math.ceil(bucket[0] + self.window - now),
                )

            bucket.append(now)
            return 0


class RateLimitMiddleware:
    def __init__(self, app):
        self.app = app
        self.limiter = SlidingWindowLimiter()

        self.limits = {
            "/auth/login": int(
                os.getenv("LOGIN_RATE_LIMIT_PER_MINUTE", "5")
            ),
            "/auth/register": int(
                os.getenv("REGISTER_RATE_LIMIT_PER_MINUTE", "3")
            ),
            "/chat": int(
                os.getenv("CHAT_RATE_LIMIT_PER_MINUTE", "10")
            ),
        }

        if any(limit < 1 for limit in self.limits.values()):
            raise ValueError("Rate limits must be positive integers.")

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"].rstrip("/") or "/"

        if scope["method"] == "POST" and path in self.limits:
            scope["rate_limit_route"] = path

            client = scope.get("client")
            address = client[0] if client else "unknown"

            retry_after = self.limiter.check(
                (path, address),
                self.limits[path],
            )

            if retry_after:
                log_event(
                    "rate_limit_exceeded",
                    level=logging.WARNING,
                    route=path,
                )

                response = JSONResponse(
                    {
                        "detail": (
                            "Too many requests. "
                            "Please try again later."
                        )
                    },
                    status_code=429,
                    headers={"Retry-After": str(retry_after)},
                )

                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)


class RequestLoggingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        token = request_id.set(uuid4().hex)
        start = time.perf_counter()
        status = 500
        response_started = False

        async def send_with_request_id(message):
            nonlocal status, response_started

            if message["type"] == "http.response.start":
                status = message["status"]
                response_started = True

                message = dict(message)
                message["headers"] = list(
                    message.get("headers", [])
                ) + [
                    (
                        b"x-request-id",
                        request_id.get().encode("ascii"),
                    )
                ]

            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)

        except Exception as exc:
            log_event(
                "request_failed",
                level=logging.ERROR,
                error_type=type(exc).__name__,
            )

            if response_started:
                raise

            response = JSONResponse(
                {"detail": "Internal server error."},
                status_code=500,
            )

            await response(
                scope,
                receive,
                send_with_request_id,
            )

        finally:
            route = scope.get("route")
            route_name = getattr(
                route,
                "path",
                scope.get("rate_limit_route", "unmatched"),
            )

            log_event(
                "request_completed",
                level=(
                    logging.ERROR
                    if status >= 500
                    else logging.INFO
                ),
                method=scope["method"],
                route=route_name,
                status=status,
                duration_ms=round(
                    (time.perf_counter() - start) * 1000,
                    2,
                ),
            )

            request_id.reset(token)