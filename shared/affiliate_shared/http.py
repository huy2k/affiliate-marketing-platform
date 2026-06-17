"""HTTP client helpers for service-to-service calls with retries + correlation_id."""
from __future__ import annotations

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from affiliate_shared.logging import get_correlation_id

DEFAULT_TIMEOUT = httpx.Timeout(connect=2.0, read=5.0, write=5.0, pool=2.0)


def make_internal_client(
    base_url: str,
    internal_api_key: str,
    timeout: httpx.Timeout | None = None,
) -> httpx.AsyncClient:
    headers = {"X-Internal-Key": internal_api_key}
    return httpx.AsyncClient(
        base_url=base_url,
        timeout=timeout or DEFAULT_TIMEOUT,
        headers=headers,
    )


async def request_with_retry(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    max_attempts: int = 3,
    **kwargs,
) -> httpx.Response:
    """Wrap an httpx call with exponential backoff on connection / 5xx errors."""
    headers = kwargs.pop("headers", {}) or {}
    cid = get_correlation_id()
    if cid:
        headers["X-Correlation-Id"] = cid

    async for attempt in AsyncRetrying(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=0.1, max=1.0),
        retry=retry_if_exception_type((httpx.TransportError, httpx.HTTPStatusError)),
        reraise=True,
    ):
        with attempt:
            resp = await client.request(method, url, headers=headers, **kwargs)
            if resp.status_code >= 500:
                resp.raise_for_status()
            return resp
    raise RuntimeError("unreachable")
