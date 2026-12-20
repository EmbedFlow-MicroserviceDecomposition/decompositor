import time
import uuid

import pytest

from conftest import snapshot, synced

SERVICES = ["/service-one/", "/service-two/"]
ALL = ["/", *SERVICES]


def wait_synced(client, timeout=30):
    end = time.time() + timeout
    while True:
        views = snapshot(client)
        if views and synced(views):
            return views
        assert time.time() < end, "services did not agree"
        time.sleep(0.5)


def test_gateway_root(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.text == "Message from API-Gateway!!"
    assert r.headers["content-type"] == "text/plain;charset=UTF-8"


@pytest.mark.parametrize("path,name,other", [("/service-one/", "service-one", "service-two"),
                                             ("/service-two/", "service-two", "service-one")])
def test_service_view(client, path, name, other):
    wait_synced(client)
    r = client.get(path)
    assert r.status_code == 200 and r.headers["content-type"] == "application/json"
    body = r.json()
    assert set(body) == {"originalName", "originalValue", "remainingNameValuePair"}
    assert body["originalName"] == name
    assert str(uuid.UUID(body["originalValue"])) == body["originalValue"]
    assert list(body["remainingNameValuePair"]) == [other]


@pytest.mark.parametrize("path", ["/service-one", "/service-two"])
def test_without_trailing_slash(client, path):
    assert client.get(path).json()["originalName"] == path[1:]


def test_values_are_exchanged(client):
    views = wait_synced(client)
    assert views["one"]["originalValue"] != views["two"]["originalValue"]


def test_service_one_value_rotates_and_is_propagated(client):
    before = wait_synced(client)["one"]["originalValue"]
    end = time.time() + 90
    while wait_synced(client)["one"]["originalValue"] == before:
        assert time.time() < end, "value did not change within 90 seconds"
        time.sleep(2)


@pytest.mark.quirk
def test_service_two_value_does_not_rotate(client):
    before = wait_synced(client)["two"]["originalValue"]
    time.sleep(75)
    assert wait_synced(client)["two"]["originalValue"] == before


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
@pytest.mark.parametrize("path", ALL)
def test_method_not_allowed(client, method, path):
    r = client.request(method, path)
    assert r.status_code == 405
    body = r.json()
    assert (body["status"], body["error"], body["path"]) == (405, "Method Not Allowed", "/")
    assert body["timestamp"].endswith("+00:00")


@pytest.mark.quirk
@pytest.mark.parametrize("path,keys", [
    ("/nope", {"timestamp", "status", "error", "message", "path"}),
    ("/service-one/nope", {"timestamp", "status", "error", "message", "path", "requestId"}),
    ("/service-two/nope", {"timestamp", "status", "error", "path"})])
def test_not_found_format_differs_per_service(client, path, keys):
    r = client.get(path)
    assert r.status_code == 404
    body = r.json()
    assert set(body) == keys
    assert body["path"] == "/nope"


@pytest.mark.quirk
def test_route_without_a_service(client):
    r = client.get("/service-three/")
    assert r.status_code == 500
    assert r.json()["error"] == "Internal Server Error"


@pytest.mark.parametrize("path", ["/actuator/health", "/service-one/actuator/health", "/service-two/actuator/health"])
def test_health(client, path):
    r = client.get(path)
    assert r.status_code == 200
    assert r.json() == {"status": "UP"}
    assert r.headers["content-type"] == "application/vnd.spring-boot.actuator.v3+json"


def test_gateway_info(client):
    assert client.get("/actuator/info").json() == {"component": "API-Gateway"}


@pytest.mark.parametrize("path", ["/info", "/service-one/actuator/info", "/service-two/actuator/info"])
def test_info_not_exposed(client, path):
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("path", ALL)
def test_cors_get(client, path):
    r = client.get(path, headers={"Origin": "http://x.test"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://x.test"
    assert r.headers["access-control-allow-credentials"] == "true"


@pytest.mark.parametrize("path", SERVICES)
def test_cors_preflight(client, path):
    headers = {"Origin": "http://x.test", "Access-Control-Request-Method": "GET"}
    r = client.options(path, headers=headers)
    assert r.status_code == 200 and r.headers["access-control-allow-methods"] == "GET"
    r = client.options(path, headers={**headers, "Access-Control-Request-Method": "POST"})
    assert (r.status_code, r.text) == (403, "Invalid CORS request")


@pytest.mark.parametrize("path", SERVICES)
def test_json_only(client, path):
    assert client.get(path, headers={"Accept": "application/xml"}).status_code == 406
