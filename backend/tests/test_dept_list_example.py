import asyncio
from pathlib import Path

import httpx

from app.crawler.parsers.base import Professor
from app.sample_implementation.dept_list_example import (
    CS_LISTING_URL,
    CSListingAdapter,
)


def test_fetch_and_normalize_saved_cs_listing(make_scraper_client):
    html = (Path(__file__).parent / "fixtures" / "cs_faculty.html").read_bytes()
    urls = []

    def respond(request):
        urls.append(str(request.url))
        return httpx.Response(200, content=html)

    async def run():
        async with make_scraper_client(respond) as client:
            listing = CSListingAdapter(client)
            return listing.normalize(await listing.fetch())

    assert asyncio.run(run()) == [
        Professor(
            id="ada-example",
            full_name="Ada Example",
            title="Professor",
            department="Computer Science",
            profile_url="https://www.cs.ubc.ca/people/ada-example/",
            emails=["ada@cs.ubc.ca"],
            lab_names=["Example Lab"],
        )
    ]
    assert urls == [CS_LISTING_URL]
