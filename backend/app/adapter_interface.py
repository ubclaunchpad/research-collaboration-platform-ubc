"""Interface every data source implements: fetch raw data, then normalize it."""

from abc import ABC, abstractmethod

from app.http_client import HTTPClient


class SourceAdapter[T](ABC):
    # key into HTTPClient's sources, also the folder under data/raw/
    source: str

    def __init__(self, client: HTTPClient):
        self.client = client

    @abstractmethod
    async def fetch(self, refresh: bool = False) -> bytes:
        """Returns the raw response. HTTPClient caches it under data/raw/."""

    @abstractmethod
    def normalize(self, raw: bytes) -> T:
        """Turns the raw response into our own records."""

    async def run(self, refresh: bool = False) -> T:
        return self.normalize(await self.fetch(refresh))
