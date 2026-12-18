"""GET /route/route

Each call generates 10000 random points and returns their names in
nearest-neighbour visiting order from a random start. Coordinates are never
exposed, so the ordering itself cannot be checked from outside.
"""
from concurrent.futures import ThreadPoolExecutor

import pytest

ROUTE = "/route/route"
ALL_NAMES = {f"Loc{i}" for i in range(10000)}


def assert_route(response):
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert isinstance(body, list)
    # Boundaries: exactly 10000 stops, Loc0..Loc9999, each visited once.
    assert len(body) == 10000
    assert set(body) == ALL_NAMES
    return body


def test_route_visits_every_point_exactly_once(route):
    assert_route(route.get(ROUTE))


def test_route_is_randomised_between_calls(route):
    first = assert_route(route.get(ROUTE))
    second = assert_route(route.get(ROUTE))
    assert first != second


@pytest.mark.parametrize(
    "params",
    [{"count": "5"}, {"count": "-1"}, {"start": "Loc0"}, {"name": "Gdynia"}, {"count": "abc"}],
    ids=["count", "negative-count", "start", "name", "non-numeric"],
)
def test_query_parameters_are_ignored(route, params):
    # No input is supported: size and start cannot be chosen by the caller.
    assert_route(route.get(ROUTE, params=params))


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_write_methods_are_rejected(route, method):
    assert route.request(method, ROUTE).status_code == 405


def test_concurrent_requests(route):
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(lambda _: route.get(ROUTE), range(4)))
    for response in responses:
        assert_route(response)


def test_unknown_path_is_404(route):
    assert route.get("/route/does-not-exist-ms011").status_code == 404
