import time

import pytest

from conftest import PROJECT, PROJECT_CMD, rid

FIELDS = ("name", "repoUrl", "siteUrl", "category", "description")


def test_create_and_read(api):
    body, project = api.new_project()
    assert set(project) == {"aggregateVersion", "_links", *FIELDS}
    assert all(project[k] == body[k] for k in FIELDS)
    assert project["aggregateVersion"] == 0
    r = api.get(f"{PROJECT}/{rid(project)}")
    assert r.status_code == 200 and r.json() == project


def test_count_grows_by_one(api):
    before = api.projects()["page"]["totalElements"]
    api.new_project()
    assert api.projects()["page"]["totalElements"] == before + 1


def test_missing_name(api):
    r = api.post(PROJECT_CMD, json={"repoUrl": "r", "siteUrl": "s", "category": "c", "description": "d"})
    assert r.status_code == 400
    assert "Name is mandatory" in r.text


@pytest.mark.quirk
def test_update_accepted_but_not_applied_to_read_side(api):
    body, project = api.new_project()
    new = {"name": body["name"] + "x", "repoUrl": "r2", "siteUrl": "s2", "description": "d2"}
    r = api.post(f"{PROJECT_CMD}/{rid(project)}/updatecommand", json=new)
    assert (r.status_code, r.content) == (202, b"")
    time.sleep(2)
    assert api.get(f"{PROJECT}/{rid(project)}").json() == project


def test_update_unknown(api):
    r = api.post(f"{PROJECT_CMD}/nope/updatecommand", json={"name": "n", "repoUrl": "r", "siteUrl": "s", "description": "d"})
    assert r.status_code == 500
    assert r.json()["exception"].endswith("AggregateNotFoundException")
    assert r.json()["path"] == "/projectcommands/nope/updatecommand"


def test_read_unknown(api):
    assert api.get(f"{PROJECT}/nope").status_code == 404


def test_page_past_end(api):
    api.new_project()
    r = api.get(PROJECT, params={"size": 2000, "page": 50}).json()
    assert r["_embedded"]["projects"] == [] and r["page"]["number"] == 50
