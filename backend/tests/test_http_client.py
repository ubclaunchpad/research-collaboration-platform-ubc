import asyncio
import os
import time

import httpx
import pytest

from app import http_client
from app.crawler.parsers.cs_parser import CSParser
from app.http_client import HTTPClient, SourcePolicy
from app.sources.dept_listing import DeptListingAdapter

URL = "https://example.com/page"


@pytest.fixture
def sleeps(monkeypatch):
    """Records every sleep instead of waiting."""
    seen = []

    async def fake_sleep(seconds):
        seen.append(seconds)

    monkeypatch.setattr(http_client, "_sleep", fake_sleep)
    return seen


def make_client(tmp_path, statuses, **policy):
    """Client whose server answers with the given status codes in order."""
    calls = []

    def handler(request):
        calls.append(request.url)
        status = statuses[min(len(calls), len(statuses)) - 1]
        return httpx.Response(status, content=f"body {len(calls)}".encode())

    client = HTTPClient(
        {"src": SourcePolicy(request_per_second=10, **policy)},
        cache_dir=tmp_path,
        transport=httpx.MockTransport(handler),
    )
    return client, calls


def get(client, url=URL, **kwargs):
    return asyncio.run(client.get("src", url, **kwargs))


@pytest.mark.parametrize("status", [429, 503])
def test_retries_then_succeeds(tmp_path, sleeps, status):
    client, calls = make_client(tmp_path, [status, 200])
    assert get(client) == b"body 2"
    assert len(calls) == 2


def test_404_fails_straight_away(tmp_path, sleeps):
    client, calls = make_client(tmp_path, [404])
    with pytest.raises(httpx.HTTPStatusError):
        get(client)
    assert len(calls) == 1


def test_gives_up_after_max_attempts(tmp_path, sleeps):
    client, calls = make_client(tmp_path, [500], max_attempts=3)
    with pytest.raises(httpx.HTTPStatusError):
        get(client)
    assert len(calls) == 3


def test_retries_connection_errors(tmp_path, sleeps):
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) == 1:
            raise httpx.ConnectError("reset")
        return httpx.Response(200, content=b"ok")

    client = HTTPClient(
        {"src": SourcePolicy(request_per_second=10)},
        cache_dir=tmp_path,
        transport=httpx.MockTransport(handler),
    )
    assert get(client) == b"ok"


def test_follows_redirects(tmp_path, sleeps):
    def handler(request):
        if request.url.path == "/old":
            return httpx.Response(301, headers={"Location": "/new"})
        return httpx.Response(200, content=b"moved")

    client = HTTPClient(
        {"src": SourcePolicy(request_per_second=10)},
        cache_dir=tmp_path,
        transport=httpx.MockTransport(handler),
    )
    assert get(client, "https://example.com/old") == b"moved"


def test_spaces_requests_by_rate_limit(tmp_path, sleeps):
    client, _ = make_client(tmp_path, [200])
    get(client, "https://example.com/a")
    get(client, "https://example.com/b")
    # second request waits about one interval (1 / 10 per second)
    assert sleeps[-1] == pytest.approx(0.1, abs=0.05)


def test_second_call_reads_cache(tmp_path, sleeps):
    client, calls = make_client(tmp_path, [200])
    assert get(client) == get(client) == b"body 1"
    assert len(calls) == 1
    assert len(list((tmp_path / "src").iterdir())) == 1


def test_different_urls_get_different_cache_files(tmp_path, sleeps):
    client, _ = make_client(tmp_path, [200])
    get(client, "https://example.com/a")
    get(client, "https://example.com/b")
    assert len(list((tmp_path / "src").iterdir())) == 2


def test_stale_cache_is_refetched(tmp_path, sleeps):
    client, calls = make_client(tmp_path, [200], max_age_days=30)
    get(client)
    (cached,) = (tmp_path / "src").iterdir()
    old = time.time() - 31 * 86400
    os.utime(cached, (old, old))
    assert get(client) == b"body 2"


def test_refresh_forces_fetch(tmp_path, sleeps):
    client, calls = make_client(tmp_path, [200])
    get(client)
    assert get(client, refresh=True) == b"body 2"


def test_unknown_source_is_rejected(tmp_path):
    client, _ = make_client(tmp_path, [200])
    with pytest.raises(ValueError):
        asyncio.run(client.get("nope", URL))


LISTING = b"""
<table class="views-table"><tbody>
<tr>
  <td><a class="contact-content-name" href="/people/jane-doe">Jane Doe</a>
      <span class="contact-content-job-title">Professor</span>
      <a href="mailto:jdoe@cs.ubc.ca">jdoe@cs.ubc.ca</a>
      <a href="mailto:jane@gmail.com">jane@gmail.com</a></td>
  <td headers="view-field-research-groups-table-column"><a>Systems Lab</a></td>
</tr>
</tbody></table>
"""


def test_dept_listing_adapter_normalizes_listing(tmp_path, sleeps):
    client = HTTPClient(
        {"dept_list": SourcePolicy(request_per_second=10)},
        cache_dir=tmp_path,
        transport=httpx.MockTransport(lambda r: httpx.Response(200, content=LISTING)),
    )
    adapter = DeptListingAdapter(client, CSParser(), "https://www.cs.ubc.ca/people")
    (prof,) = asyncio.run(adapter.run())
    assert prof.id == "jane-doe"
    assert prof.full_name == "Jane Doe"
    assert prof.emails == ["jdoe@cs.ubc.ca"]
    assert prof.lab_names == ["Systems Lab"]
