import asyncio
from hashlib import sha256
from os import fstat
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic, time

import httpx
from pydantic import BaseModel, Field, PrivateAttr


class SourcePolicy(BaseModel):
    request_per_second: int = Field(gt=0)
    max_attempts: int = Field(default=4, gt=0)
    max_age_days: float = Field(default=30, ge=0)
    _next_request: float = PrivateAttr(default=0)  # time until next request
    _lock: asyncio.Lock = PrivateAttr(default_factory=asyncio.Lock)

    @property
    def interval(self) -> float:
        return 1 / self.request_per_second


class HTTPClient:
    def __init__(self, sources: dict[str, SourcePolicy]):
        self.client = httpx.AsyncClient(timeout=30, follow_redirects=True)
        self.sources = sources

    async def get(self, source: str, url: str, *, refresh: bool = False) -> bytes:
        policy = self.sources.get(source)
        if policy is None:
            raise ValueError(f"source {source} is not supported")
        if not source or Path(source).name != source or source in [".", ".."]:
            raise ValueError("source must be a single directory name")

        filename = sha256(url.encode("utf-8")).hexdigest()
        destination = Path("data/raw") / source / filename

        if not refresh and policy.max_age_days > 0:
            try:
                with destination.open("rb") as saved:
                    age_seconds = time() - fstat(saved.fileno()).st_mtime
                    if age_seconds < policy.max_age_days * 86_400:
                        return saved.read()
            except FileNotFoundError:
                pass

        content = await self._fetch(url, policy)
        self._save_raw(destination, content)
        return content

    async def _fetch(self, url: str, policy: SourcePolicy) -> bytes:
        if policy.max_attempts < 1:
            raise ValueError("max_attempts must be greater than or equal to 1")
        for attempt in range(policy.max_attempts):
            async with policy._lock:
                await asyncio.sleep(max(0, policy._next_request - monotonic()))
                policy._next_request = monotonic() + policy.interval

            try:
                response = await self.client.get(url)
                response.raise_for_status()
                return response.content
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                retryable = status == 429 or 500 <= status < 600
                if not retryable or attempt == policy.max_attempts - 1:
                    raise
            except httpx.TransportError:
                if attempt == policy.max_attempts - 1:
                    raise
            await asyncio.sleep(2**attempt)
        raise ValueError("url is unreachable")

    @staticmethod
    def _save_raw(destination: Path, content: bytes) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            dir=destination.parent, delete_on_close=False
        ) as temporary:
            temporary.write(content)
            temporary.close()
            Path(temporary.name).replace(destination)

    async def close(self):
        await self.client.aclose()
