import os

import httpx
import pytest


def _base(override):
    url = os.environ.get(override) or os.environ.get("BASE_URL")
    if not url:
        pytest.exit(f"Set BASE_URL or {override}", returncode=4)
    return url.rstrip("/")


def _client(override):
    # trust_env=False: ignore HTTP(S)_PROXY for local targets.
    return httpx.Client(base_url=_base(override), timeout=60.0, trust_env=False)


@pytest.fixture(scope="session")
def city():
    with _client("CITY_BASE_URL") as client:
        yield client


@pytest.fixture(scope="session")
def route():
    with _client("ROUTE_BASE_URL") as client:
        yield client
