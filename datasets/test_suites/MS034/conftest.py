import os
import time

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:26080").rstrip("/")
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))


def snapshot(c):
    """Both services' views, or None while either is not ready."""
    out = {}
    for name in ("one", "two"):
        r = c.get(f"/service-{name}/")
        if r.status_code != 200 or not r.content:
            return None
        out[name] = r.json()
    return out


def synced(views):
    one, two = views["one"], views["two"]
    return (one["remainingNameValuePair"] == {"service-two": two["originalValue"]}
            and two["remainingNameValuePair"] == {"service-one": one["originalValue"]})


@pytest.fixture(scope="session")
def client():
    with httpx.Client(base_url=BASE_URL, timeout=30) as c:
        deadline = time.time() + READY_TIMEOUT
        while True:
            try:
                views = snapshot(c)
                if views and synced(views):
                    # first use of an error path can exceed the gateway timeout
                    codes = [c.get(p).status_code for p in ("/nope", "/service-one/nope", "/service-two/nope")]
                    if codes == [404, 404, 404]:
                        break
                state = repr(views)
            except (httpx.HTTPError, KeyError, ValueError) as e:
                state = repr(e)
            if time.time() > deadline:
                pytest.exit(f"system not ready: {state}", returncode=2)
            time.sleep(3)
        yield c


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REVERSE_ORDER") == "1":
        items.reverse()
