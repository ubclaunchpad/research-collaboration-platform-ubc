"""Shared HTTP client for all data sources: rate limits, retries and a raw cache."""

import asyncio
import hashlib
import time
from pathlib import Path

import httpx
from pydantic import BaseModel, Field, PrivateAttr

RETRY_STATUS = {429, 500, 502, 503, 504}
DEFAULT_CACHE_DIR = Path(__file__).resolve().parent / "data" / "raw"
USER_AGENT = "Mozilla/5.0 (compatible; ubc-launchpad-research-platform)"

# patched in tests so backoff doesn't slow them down
_sleep = asyncio.sleep


class SourcePolicy(BaseModel):
    request_per_second: float = Field(gt=0)
    max_attempts: int = Field(default=4, gt=0)
    # cached responses older than this are fetched again
    max_age_days: float = Field(default=30, ge=0)
    _next_request: float = PrivateAttr(default=0)
    _lock: asyncio.Lock = PrivateAttr(default_factory=asyncio.Lock)

    @property
    def interval(self) -> float:
        return 1 / self.request_per_second


class HTTPClient:
    def __init__(
        self,
        sources: dict[str, SourcePolicy],
        cache_dir: Path = DEFAULT_CACHE_DIR,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.client = httpx.AsyncClient(
            timeout=30,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
            transport=transport,
        )
        self.sources = sources
        self.cache_dir = cache_dir

    async def get(self, source: str, url: str, refresh: bool = False) -> bytes:
        """Returns the response body, from data/raw/<source>/ when it's fresh."""
        policy = self.sources.get(source)
        if policy is None:
            raise ValueError(f"source {source} is not supported")

        cache_file = self.cache_dir / source / hashlib.sha256(url.encode()).hexdigest()
        if not refresh and cache_file.exists():
            age_days = (time.time() - cache_file.stat().st_mtime) / 86400
            if age_days <= policy.max_age_days:
                return cache_file.read_bytes()

        content = await self._fetch(policy, url)
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_bytes(content)
        return content

    async def _wait_turn(self, policy: SourcePolicy) -> None:
        # the lock only guards picking a slot, so a slow source's backoff
        # never blocks other requests
        async with policy._lock:
            now = time.monotonic()
            start = max(now, policy._next_request)
            policy._next_request = start + policy.interval
        await _sleep(start - now)

    async def _fetch(self, policy: SourcePolicy, url: str) -> bytes:
        for attempt in range(policy.max_attempts):
            last = attempt == policy.max_attempts - 1
            await self._wait_turn(policy)
            try:
                response = await self.client.get(url)
                response.raise_for_status()
                return response.content
            except httpx.HTTPStatusError as err:
                # 404 and other client errors won't fix themselves, fail now
                if err.response.status_code not in RETRY_STATUS or last:
                    raise
            except httpx.TransportError:
                if last:
                    raise
            await _sleep(2**attempt)
        raise AssertionError("unreachable")

    async def close(self) -> None:
        await self.client.aclose()
