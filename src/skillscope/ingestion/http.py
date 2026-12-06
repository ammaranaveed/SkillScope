"""A small, polite HTTP helper: timeouts, retries and a clear User-Agent."""

from __future__ import annotations

import time
from typing import Any

import requests

from skillscope.config import HTTP_TIMEOUT_SECONDS, HTTP_USER_AGENT

# Temporary problems worth retrying. A 404 or 403 will not fix itself, so we do not retry those.
RETRY_STATUS = {429, 500, 502, 503, 504}


class FetchError(RuntimeError):
    """Raised when a URL could not be fetched (after retries) or was not valid JSON."""


def get_json(
    url: str,
    params: dict | None = None,
    session: requests.Session | None = None,
    retries: int = 3,
    backoff_seconds: float = 2.0,
    timeout: float = HTTP_TIMEOUT_SECONDS,
    sleep=time.sleep,
) -> Any:
    """GET a URL and return the decoded JSON. Waits 2s, 4s, ... between retries."""
    client = session or requests.Session()
    headers = {"User-Agent": HTTP_USER_AGENT, "Accept": "application/json"}
    last_error = "unknown error"

    for attempt in range(1, retries + 1):
        try:
            response = client.get(url, params=params, headers=headers, timeout=timeout)
            if response.status_code not in RETRY_STATUS:
                response.raise_for_status()  # 4xx errors stop here
                return response.json()
            last_error = f"HTTP {response.status_code}"
        except requests.exceptions.HTTPError as error:
            raise FetchError(f"{url} returned an error: {error}") from error
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as error:
            last_error = type(error).__name__
        except ValueError as error:  # the body was not valid JSON
            raise FetchError(f"{url} did not return valid JSON") from error

        if attempt < retries:
            sleep(backoff_seconds * 2 ** (attempt - 1))

    raise FetchError(f"Could not fetch {url} after {retries} attempts ({last_error})")