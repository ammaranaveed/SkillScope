"""Tests for the HTTP helper (a fake session, no internet, no real waiting)."""

import pytest
import requests

from skillscope.ingestion.http import FetchError, get_json


class FakeResponse:
    def __init__(self, status_code=200, payload=None, bad_json=False):
        self.status_code = status_code
        self.payload = payload
        self.bad_json = bad_json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        if self.bad_json:
            raise ValueError("not json")
        return self.payload


class FakeSession:
    """Returns the prepared outcomes one by one; an Exception outcome is raised."""

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def no_sleep(seconds):
    pass


def test_success_on_first_try():
    session = FakeSession([FakeResponse(200, {"ok": True})])
    assert get_json("https://x", session=session, sleep=no_sleep) == {"ok": True}
    assert session.calls == 1


def test_retries_after_a_server_error():
    session = FakeSession([FakeResponse(503), FakeResponse(200, {"ok": 1})])
    assert get_json("https://x", session=session, sleep=no_sleep) == {"ok": 1}
    assert session.calls == 2


def test_retries_after_a_connection_error():
    session = FakeSession([requests.exceptions.ConnectionError("boom"), FakeResponse(200, {"ok": 1})])
    assert get_json("https://x", session=session, sleep=no_sleep) == {"ok": 1}
    assert session.calls == 2


def test_gives_up_after_all_retries():
    session = FakeSession([FakeResponse(503)] * 3)
    with pytest.raises(FetchError):
        get_json("https://x", session=session, sleep=no_sleep)
    assert session.calls == 3


def test_client_errors_are_not_retried():
    session = FakeSession([FakeResponse(404)])
    with pytest.raises(FetchError):
        get_json("https://x", session=session, sleep=no_sleep)
    assert session.calls == 1


def test_invalid_json_is_reported():
    session = FakeSession([FakeResponse(200, bad_json=True)])
    with pytest.raises(FetchError):
        get_json("https://x", session=session, sleep=no_sleep)