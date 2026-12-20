"""GET /city/info?name=<city>"""
import pytest

INFO = "/city/info"

# Fixed, read-only data set built into the system.
CITIES = [
    ("Gdynia", "Pomerania", 1234),
    ("Gdansk", "Pomerania", 12345),
    ("Sopot", "Pomerania", 123),
]


def assert_city(response, name, state, population):
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert body["name"] == name
    assert body["state"] == state
    assert body["population"] == population
    assert type(body["population"]) is int


def assert_not_found(response):
    # SUSPECTED BUG: an unknown city is 200 with an empty body, not 404.
    assert response.status_code == 200
    assert response.content == b""


@pytest.mark.parametrize("name,state,population", CITIES)
def test_known_city(city, name, state, population):
    assert_city(city.get(INFO, params={"name": name}), name, state, population)


@pytest.mark.parametrize("name,state,population", CITIES)
@pytest.mark.parametrize("transform", [str.lower, str.upper, str.swapcase])
def test_lookup_ignores_case_and_returns_canonical_name(
    city, transform, name, state, population
):
    response = city.get(INFO, params={"name": transform(name)})
    assert_city(response, name, state, population)


@pytest.mark.parametrize(
    "name",
    [
        "Warsaw",
        "",
        " ",
        " Gdynia",
        "Gdynia ",
        "Gdy",
        "Gdyniaa",
        "Gda\u0144sk",
        "Gdynia' OR '1'='1",
        "<script>",
        "../Gdynia",
        "123",
        "x" * 2000,
    ],
    ids=[
        "unknown", "empty", "space", "leading-space", "trailing-space",
        "prefix", "extra-letter", "diacritic", "quote-injection", "markup",
        "path-like", "digits", "2000-chars",
    ],
)
def test_unmatched_name(city, name):
    assert_not_found(city.get(INFO, params={"name": name}))


def test_missing_name_is_rejected(city):
    assert city.get(INFO).status_code == 400


@pytest.mark.parametrize("param", ["Name", "NAME", "city"])
def test_parameter_name_is_exact(city, param):
    assert city.get(INFO, params={param: "Gdynia"}).status_code == 400


def test_extra_parameters_are_ignored(city):
    response = city.get(INFO, params={"name": "Sopot", "population": "999", "x": "y"})
    assert_city(response, "Sopot", "Pomerania", 123)


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_write_methods_are_rejected_and_data_unchanged(city, method):
    response = city.request(method, INFO, params={"name": "Gdynia"})
    assert response.status_code == 405
    assert_city(city.get(INFO, params={"name": "Gdynia"}), "Gdynia", "Pomerania", 1234)


def test_repeated_reads_are_identical(city):
    bodies = [city.get(INFO, params={"name": "Gdansk"}).json() for _ in range(5)]
    assert all(body == bodies[0] for body in bodies)


def test_unknown_path_is_404(city):
    assert city.get("/city/does-not-exist-ms011").status_code == 404
