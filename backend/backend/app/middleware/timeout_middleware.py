"""Request timeout protection middleware."""

from __future__ import annotations

import asyncio

from fastapi import status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class TimeoutMiddleware(BaseHTTPMiddleware):
    """Ensure slow requests fail cleanly with HTTP 504 instead of hanging indefinitely."""

    def __init__(self, app, timeout_seconds: int = 120) -> None:
        super().__init__(app)
        self.timeout_seconds = max(5, timeout_seconds)

    async def dispatch(self, request: Request, call_next) -> Response:
        try:
            return await asyncio.wait_for(call_next(request), timeout=self.timeout_seconds)
        except asyncio.TimeoutError:
            request_id = getattr(request.state, "request_id", None)
            return JSONResponse(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                content={
                    "success": False,
                    "error": {
                        "code": "REQUEST_TIMEOUT",
                        "message": f"Request exceeded maximum execution time of {self.timeout_seconds}s.",
                        "details": None,
                        "request_id": request_id,
                    },
                },
            )
