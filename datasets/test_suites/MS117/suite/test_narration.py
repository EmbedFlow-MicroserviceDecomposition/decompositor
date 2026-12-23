"""Narration of fights and image generation, with no AI provider configured (fixed fallbacks)."""
import pytest

from conftest import FALLBACK_IMAGE_URL, FALLBACK_NARRATION


def to_narrate(**over):
    body = {"winnerTeam": "heroes", "winnerName": "Storm", "winnerPowers": "Weather control", "winnerLevel": 900,
            "loserTeam": "villains", "loserName": "Magneto", "loserPowers": "Magnetism", "loserLevel": 800,
            "location": {"name": "Genosha", "description": "An island nation"}}
    body.update(over)
    return body


REQUIRED = ["winnerTeam", "winnerName", "winnerPowers", "loserTeam", "loserName", "loserPowers"]


def test_hello(client):
    r = client.get("/api/narration/hello")
    assert r.status_code == 200 and r.text == "Hello Narration Resource"


def test_narrate_fight(client):
    r = client.post("/api/fights/narrate", json=to_narrate())
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    assert r.text.strip() == FALLBACK_NARRATION


def test_narrate_without_location_or_levels(client):
    body = {k: v for k, v in to_narrate().items() if k not in ("location", "winnerLevel", "loserLevel")}
    r = client.post("/api/fights/narrate", json=body)
    assert r.status_code == 200 and r.text.strip() == FALLBACK_NARRATION


def test_narrate_villain_victory(client):
    body = to_narrate(winnerTeam="villains", winnerName="Magneto", loserTeam="heroes", loserName="Storm")
    r = client.post("/api/fights/narrate", json=body)
    assert r.status_code == 200 and r.text.strip() == FALLBACK_NARRATION


@pytest.mark.parametrize("field", REQUIRED)
def test_narrate_requires_field(client, field):
    body = to_narrate()
    del body[field]
    assert client.post("/api/fights/narrate", json=body).status_code == 400


@pytest.mark.parametrize("field", REQUIRED)
def test_narrate_rejects_empty_field(client, field):
    assert client.post("/api/fights/narrate", json=to_narrate(**{field: ""})).status_code == 400


def test_narrate_empty_body_rejected(client):
    assert client.post("/api/fights/narrate", json={}).status_code == 400


def test_narrate_image(client):
    r = client.post("/api/fights/narrate/image", json={"narration": "A long battle", "winnerPictureUrl": "https://a",
                                                         "loserPictureUrl": "https://b"})
    assert r.status_code == 200
    assert r.json() == {"imageUrl": FALLBACK_IMAGE_URL}


def test_narrate_image_only_narration(client):
    r = client.post("/api/fights/narrate/image", json={"narration": "Short"})
    assert r.status_code == 200 and r.json() == {"imageUrl": FALLBACK_IMAGE_URL}


def test_narrate_image_requires_narration(client):
    assert client.post("/api/fights/narrate/image", json={"winnerPictureUrl": "https://a"}).status_code == 400


def test_narration_service_narrates(client):
    r = client.post("/api/narration", json=to_narrate())
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    assert r.text.strip() == FALLBACK_NARRATION


@pytest.mark.quirk
def test_narration_service_does_not_validate(client):
    r = client.post("/api/narration", json={})
    assert r.status_code == 200 and r.text.strip() == FALLBACK_NARRATION


@pytest.mark.quirk
def test_narration_service_image_fails_without_provider(client):
    assert client.post("/api/narration/image", json={"narration": "A long battle"}).status_code == 500


def test_narration_service_image_requires_narration(client):
    assert client.post("/api/narration/image", json={}).status_code == 400
