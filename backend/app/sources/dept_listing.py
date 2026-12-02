"""Department faculty listing as a source, wrapping the parsers in app/crawler."""

import asyncio
import json

from app.adapter_interface import SourceAdapter
from app.crawler.parsers.base import BaseDepartmentParser, Professor
from app.crawler.parsers.cs_parser import CSParser
from app.http_client import HTTPClient, SourcePolicy


class DeptListingAdapter(SourceAdapter[list[Professor]]):
    source = "dept_list"

    def __init__(self, client: HTTPClient, parser: BaseDepartmentParser, url: str):
        super().__init__(client)
        self.parser = parser
        self.url = url

    async def fetch(self, refresh: bool = False) -> bytes:
        return await self.client.get(self.source, self.url, refresh=refresh)

    def normalize(self, raw: bytes) -> list[Professor]:
        return self.parser.parse(raw.decode("utf-8"))


async def main() -> None:
    client = HTTPClient({"dept_list": SourcePolicy(request_per_second=1)})
    try:
        adapter = DeptListingAdapter(
            client, CSParser(), "https://www.cs.ubc.ca/people/faculty"
        )
        profs = await adapter.run()
        print(json.dumps([p.to_dict() for p in profs[:3]], indent=2))
        print(f"{len(profs)} profs")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
