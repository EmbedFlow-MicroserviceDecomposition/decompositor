"""The two business services do not call each other; these flows check that
they coexist behind the same client-facing paths without affecting each other."""
from concurrent.futures import ThreadPoolExecutor

from test_city import CITIES, INFO, assert_city
from test_route import ROUTE, assert_route


def test_city_lookups_unaffected_by_route_computation(city, route):
    before = [city.get(INFO, params={"name": c[0]}).json() for c in CITIES]
    assert_route(route.get(ROUTE))
    after = [city.get(INFO, params={"name": c[0]}).json() for c in CITIES]
    assert before == after


def test_city_answers_while_routes_are_computing(city, route):
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = [pool.submit(route.get, ROUTE) for _ in range(2)]
        for name, state, population in CITIES:
            assert_city(city.get(INFO, params={"name": name}), name, state, population)
        for future in pending:
            assert_route(future.result())


def test_city_names_are_not_route_stops(route):
    stops = set(assert_route(route.get(ROUTE)))
    assert not stops & {name for name, _, _ in CITIES}
