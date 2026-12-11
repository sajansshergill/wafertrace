"""Small HTTP client shared by every API: throttling, retries with backoff."""
from __future__ import annotations

import logging
import time

import requests

log = logging.getLogger(__name__)

# Worth retrying: rate limited or a temporary server problem.
RETRY_STATUS = {429, 500, 502, 503, 504}


class ApiClient:
    def __init__(
        self,
        base_url: str,
        headers: dict | None = None,
        min_interval: float = 0.0,
        max_retries: int = 5,
        timeout: float = 30.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        if headers:
            self.session.headers.update(headers)
        self.min_interval = min_interval  # seconds between calls (be polite)
        self.max_retries = max_retries
        self.timeout = timeout
        self._last_call = 0.0

    def _throttle(self) -> None:
        wait = self.min_interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()

    def get(self, path: str = "", params: dict | None = None) -> requests.Response:
        url = f"{self.base_url}/{path.lstrip('/')}" if path else self.base_url
        last_error: Exception | None = None

        for attempt in range(self.max_retries):
            self._throttle()
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
            except (requests.ConnectionError, requests.Timeout) as exc:
                last_error = exc
            else:
                if resp.status_code not in RETRY_STATUS:
                    resp.raise_for_status()  # other 4xx errors are our fault: fail loudly
                    return resp
                last_error = requests.HTTPError(f"HTTP {resp.status_code} for {resp.url}")

            delay = 2**attempt
            log.warning("Attempt %d failed (%s); retrying in %ss", attempt + 1, last_error, delay)
            time.sleep(delay)

        raise RuntimeError(f"Gave up after {self.max_retries} attempts: {url}") from last_error