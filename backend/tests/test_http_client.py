import asyncio
import os
from pathlib import Path
from time import time

import httpx
import pytest

from app import http_client

SOURCE = "Dept_List"
URL = "https://example.test/faculty"
RAW_DIR = Path("data/raw") / SOURCE


@pytest.fixture
def clock(monkeypatch):
    now = 0.0

    async def sleep(delay):
        nonlocal now
        now += delay

    def monotonic():
        return now

    monkeypatch.setattr(http_client, "monotonic", monotonic)
    monkeypatch.setattr(asyncio, "sleep", sleep)
    return monotonic


def test_retries_429_and_500_and_above_then_succeeds(make_scraper_client, clock):
    statuses = iter([429, 503, 200])
    attempts = []

    def respond(request):
        attempts.append(clock())
        return httpx.Response(next(statuses), content=b"listing")

    async def run():
        async with make_scraper_client(respond) as client:
            assert await client.get(SOURCE, URL) == b"listing"

    asyncio.run(run())
    assert attempts == [0, 1, 3]


@pytest.mark.parametrize(
    ("status", "expected_attempts"), [(404, [0]), (503, [0, 1, 3])]
)
def test_failed_requests(make_scraper_client, clock, status, expected_attempts):
    attempts = []

    def respond(request):
        attempts.append(clock())
        return httpx.Response(status)

    async def run():
        async with make_scraper_client(respond, max_attempts=3) as client:
            with pytest.raises(httpx.HTTPStatusError) as error:
                await client.get(SOURCE, URL)
            assert error.value.response.status_code == status

    asyncio.run(run())
    assert attempts == expected_attempts
    assert clock() == expected_attempts[-1]
    assert not RAW_DIR.exists()


def test_rate_limit_spaces_two_requests(make_scraper_client, clock):
    attempts = []

    def respond(request):
        attempts.append(clock())
        return httpx.Response(200)

    async def run():
        async with make_scraper_client(respond) as client:
            await client.get(SOURCE, URL)
            await client.get(SOURCE, f"{URL}?page=2")

    asyncio.run(run())
    assert attempts == [0, 0.5]


def test_cache_reads_separate_files_on_next_run(make_scraper_client, clock):
    urls = [f"{URL}?page=1", f"{URL}?page=2"]
    requests = []

    def respond(request):
        url = str(request.url)
        requests.append(url)
        return httpx.Response(200, content=url.encode())

    async def run():
        async with make_scraper_client(respond) as client:
            for url in urls:
                assert await client.get(SOURCE, url) == url.encode()

        files = {file.read_bytes(): file for file in RAW_DIR.iterdir()}
        assert set(files) == {url.encode() for url in urls}
        files[urls[0].encode()].write_bytes(b"saved on disk")

        async with make_scraper_client(respond) as client:
            assert await client.get(SOURCE, urls[0]) == b"saved on disk"
            assert await client.get(SOURCE, urls[1]) == urls[1].encode()

    asyncio.run(run())
    assert requests == urls


@pytest.mark.parametrize("refresh", [False, True], ids=["expired", "forced"])
def test_cache_refetches_and_replaces_saved_body(make_scraper_client, clock, refresh):
    bodies = iter([b"old", b"new"])

    def respond(request):
        return httpx.Response(200, content=next(bodies))

    async def run():
        async with make_scraper_client(respond, max_age_days=2) as client:
            assert await client.get(SOURCE, URL) == b"old"
            (saved,) = RAW_DIR.iterdir()
            if not refresh:
                expired = time() - 3 * 86_400
                os.utime(saved, (expired, expired))
            assert await client.get(SOURCE, URL, refresh=refresh) == b"new"
            assert saved.read_bytes() == b"new"
            assert await client.get(SOURCE, URL) == b"new"

    asyncio.run(run())
