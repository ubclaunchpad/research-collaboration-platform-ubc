"""Compatibility alias for the crawler HTTP client module."""

import sys

from app.crawler import http_client

# Both import paths use the same module, including when tests patch its clock.
sys.modules[__name__] = http_client
