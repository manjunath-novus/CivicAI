"""HTTP security controls for CivicAI."""

import logging
import re

from uuid import uuid4

from starlette.responses import JSONResponse
from time import perf_counter

from starlette.types import (
    ASGIApp,
    Scope,
    Receive,
    Send,
    Message,
)


logger = logging.getLogger(__name__)


MAX_JSON_BODY_BYTES = 64 * 1024
SLOW_REQUEST_THRESHOLD_MS = 1000.0


REQUEST_ID_PATTERN = re.compile(
    r"^[A-Za-z0-9_-]{1,64}$"
)


class SecurityMiddleware:
    """Apply HTTP security and bounded JSON body handling."""

    def __init__(
        self,
        app: ASGIApp,
        max_json_body_bytes: int = MAX_JSON_BODY_BYTES,
    ):

        if max_json_body_bytes <= 0:
            raise ValueError(
                "JSON body limit must be positive."
            )

        self.app = app

        self.max_json_body_bytes = (
            max_json_body_bytes
        )

    @staticmethod
    def _get_header(
        scope: Scope,
        name: bytes,
    ) -> str:

        for key, value in scope.get("headers", []):

            if key.lower() == name:

                return value.decode("latin-1")

        return ""

    @staticmethod
    def _is_api_request(path: str) -> bool:

        return (
            path == "/api"
            or path.startswith("/api/")
        )

    def _request_id(self, scope: Scope) -> str:

        supplied = self._get_header(
            scope,
            b"x-request-id",
        )

        if REQUEST_ID_PATTERN.fullmatch(supplied):

            return supplied

        return uuid4().hex

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:

        if scope["type"] != "http":

            await self.app(
                scope,
                receive,
                send,
            )

            return

        started_at = perf_counter()
        request_id = self._request_id(scope)

        scope.setdefault(
            "state",
            {},
        )["request_id"] = request_id

        path = scope.get("path", "")

        is_api = self._is_api_request(path)

        status_code = 500

        async def secured_send(
            message: Message,
        ) -> None:

            nonlocal status_code

            if message["type"] == "http.response.start":

                status_code = message["status"]

                headers = {
                    b"x-content-type-options": b"nosniff",

                    b"x-frame-options": b"DENY",

                    b"referrer-policy": b"no-referrer",

                    b"x-request-id": request_id.encode(
                        "ascii"
                    ),
                }

                if is_api:

                    headers[b"cache-control"] = (
                        b"no-store"
                    )

                existing_headers = [
                    (key, value)

                    for key, value in message.get(
                        "headers",
                        [],
                    )

                    if key.lower() not in headers
                ]

                message = {
                    **message,

                    "headers": (
                        existing_headers
                        + list(headers.items())
                    ),
                }

            await send(message)

        async def reject_request(
            code: int,
            error_code: str,
            message: str,
        ) -> None:

            response = JSONResponse(
                status_code=code,

                content={
                    "success": False,

                    "error": {
                        "code": error_code,
                        "message": message,
                    },
                },
            )

            await response(
                scope,
                receive,
                secured_send,
            )

        content_type = self._get_header(
            scope,
            b"content-type",
        )

        media_type = (
            content_type
            .split(";", 1)[0]
            .strip()
            .lower()
        )

        is_json = (
            media_type == "application/json"
            or media_type.endswith("+json")
        )

        try:

            if is_api and is_json:

                content_length = self._get_header(
                    scope,
                    b"content-length",
                )

                if content_length:

                    try:

                        declared_length = int(
                            content_length
                        )

                        if declared_length < 0:

                            raise ValueError

                    except ValueError:

                        await reject_request(
                            400,
                            "INVALID_CONTENT_LENGTH",
                            "Invalid request content length.",
                        )

                        return

                    if (
                        declared_length
                        > self.max_json_body_bytes
                    ):

                        await reject_request(
                            413,
                            "PAYLOAD_TOO_LARGE",
                            "JSON request body is too large.",
                        )

                        return

                body = bytearray()

                while True:

                    message = await receive()

                    if (
                        message["type"]
                        == "http.disconnect"
                    ):

                        return

                    chunk = message.get(
                        "body",
                        b"",
                    )

                    if (
                        len(body) + len(chunk)
                        > self.max_json_body_bytes
                    ):

                        await reject_request(
                            413,
                            "PAYLOAD_TOO_LARGE",
                            "JSON request body is too large.",
                        )

                        return

                    body.extend(chunk)

                    if not message.get(
                        "more_body",
                        False,
                    ):

                        break

                delivered = False

                async def replay_receive() -> Message:

                    nonlocal delivered

                    if not delivered:

                        delivered = True

                        return {
                            "type": "http.request",

                            "body": bytes(body),

                            "more_body": False,
                        }

                    return await receive()

                await self.app(
                    scope,
                    replay_receive,
                    secured_send,
                )

            else:

                await self.app(
                    scope,
                    receive,
                    secured_send,
                )

        finally:
            duration_ms = (
                perf_counter() - started_at
            ) * 1000

            log_level = (
                logging.WARNING
                if duration_ms >= SLOW_REQUEST_THRESHOLD_MS
                else logging.INFO
            )

            logger.log(
                log_level,
                (
                    "request_id=%s method=%s "
                    "status=%s duration_ms=%.2f"
                ),
                request_id,
                scope.get("method", ""),
                status_code,
                duration_ms,
            )