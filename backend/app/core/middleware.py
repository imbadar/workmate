"""Runs around every request: logging, security headers, size limit, rate limit, CORS."""
import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .errors import error_response
from .rate_limit import client_ip, general_limiter

logger = logging.getLogger("uvicorn.error")
MAX_BODY_BYTES = 100 * 1024


def register_middleware(app: FastAPI) -> None:
    # The middleware added LAST runs FIRST.
    @app.middleware("http")
    async def limits(request: Request, call_next):
        if request.method != "OPTIONS":
            if not general_limiter.allow(client_ip(request)):
                return error_response(429, "RATE_LIMITED", "Too many requests. Try again later.")
            size = request.headers.get("content-length", "0")
            if size.isdigit() and int(size) > MAX_BODY_BYTES:
                return error_response(413, "BODY_TOO_LARGE", "The request body is larger than 100 KB.")
        return await call_next(request)

    app.add_middleware(CORSMiddleware, allow_origins=[config.FRONTEND_ORIGIN],
                       allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def log_and_secure(request: Request, call_next):
        request_id = uuid.uuid4().hex[:8]
        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("[%s] unhandled error", request_id)
            response = error_response(500, "INTERNAL_ERROR", "Something went wrong on the server.")
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        logger.info("[%s] %s %s user=%s status=%s %.0fms", request_id, request.method, request.url.path,
                    getattr(request.state, "user_id", "-"), response.status_code,
                    (time.perf_counter() - start) * 1000)
        return response
