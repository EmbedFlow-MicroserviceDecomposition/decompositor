"""Behaviour shared by the three resources."""
import pytest

RESOURCES = ["employees", "departments", "organizations"]
MAX_LONG = 9223372036854775807


@pytest.fixture(params=RESOURCES)
def resource(request, api):
    return getattr(api, request.param)


def test_list_is_json_array(resource):
    r = resource.get()
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/json")
    assert isinstance(r.json(), list) and r.json()


@pytest.mark.parametrize("value", ["abc", "1.5", str(MAX_LONG + 1)])
def test_non_integer_id_is_rejected(resource, value):
    assert resource.get(f"/{value}").status_code == 400


@pytest.mark.quirk
@pytest.mark.parametrize("value", [0, -1, MAX_LONG])
def test_unknown_id_is_server_error(resource, value):
    assert resource.get(f"/{value}").status_code == 500


@pytest.mark.parametrize("content", [b"", b"null", b"[]", b"{bad", b'"text"'])
def test_unreadable_body_is_rejected(resource, content):
    r = resource.post(content=content, headers={"Content-Type": "application/json"})
    assert r.status_code == 400


@pytest.mark.quirk
def test_non_json_content_type_is_rejected(resource):
    r = resource.post(content=b"name=x", headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


@pytest.mark.quirk
@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_records_cannot_be_changed_or_deleted(resource, method):
    first = resource.ok()[0]["id"]
    assert resource.request(method, f"/{first}", json={}).status_code == 405
    assert resource.get(f"/{first}").status_code == 200
