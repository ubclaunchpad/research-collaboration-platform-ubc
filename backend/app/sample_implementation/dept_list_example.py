import argparse
import asyncio
import json

from app.crawler.adapter_interface import adapter
from app.crawler.http_client import HTTPClient, SourcePolicy
from app.crawler.parsers.base import Professor
from app.crawler.parsers.cs_parser import CSParser

SOURCE = "Dept_List"
CS_LISTING_URL = "https://www.cs.ubc.ca/people/faculty"


class CSListingAdapter(adapter):
    def __init__(self, client: HTTPClient):
        self.client = client
        self.parser = CSParser()

    async def fetch(self, *, refresh: bool = False) -> bytes:
        return await self.client.get(SOURCE, CS_LISTING_URL, refresh=refresh)

    def normalize(self, response: bytes) -> list[Professor]:
        return self.parser.parse(response.decode("utf-8"))


async def main(*, refresh: bool = False) -> None:
    client = HTTPClient({SOURCE: SourcePolicy(request_per_second=1)})
    try:
        listing = CSListingAdapter(client)
        html = await listing.fetch(refresh=refresh)
        records = [professor.to_dict() for professor in listing.normalize(html)]
        print(json.dumps(records, indent=2, ensure_ascii=False))
    finally:
        await client.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Fetch the UBC CS faculty listing.")
    cli.add_argument("--refresh", action="store_true", help="Download a fresh copy.")
    asyncio.run(main(refresh=cli.parse_args().refresh))
