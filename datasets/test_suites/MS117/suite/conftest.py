import json
import os
import re
import secrets
import time

import httpx
import pytest
from websockets.sync.client import connect

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:20117").rstrip("/")
WS_URL = re.sub(r"^http", "ws", BASE_URL)
READY_TIMEOUT = float(os.environ.get("READY_TIMEOUT", "600"))
# How long a fight may take to reach the statistics streams.
SETTLE_TIMEOUT = float(os.environ.get("SETTLE_TIMEOUT", "20"))
# How long a stream must stay silent before it counts as caught up.
QUIET_PERIOD = float(os.environ.get("QUIET_PERIOD", "3"))

KINDS = ("heroes", "villains")

# Seed data of the original system.
SEED = {
    "heroes": [("Chewbacca", 30, ""), ("Yoda", 286000, None), ("Sailor Saturn", 182000, "Hotaru Tomoe")],
    "villains": [("Harvester", 116, ""), ("The Joker", 120, None), ("Darth Vader", 79000, None)],
}
LOCATIONS = {
    "Gotham City", "Earth", "Krypton", "Metropolis", "Alkali Lake", "Asgard", "The Savage Land", "Sakaar",
    "The Death Star", "Fortress of Solitude", "Atlantis", "Genosha", "Hoth", "Endor", "Coruscant", "Tatooine",
    "Neverwinter", "Baldur's Gate", "Greyhawk", "Tyr", "Tarantia", "Aquilonia", "Cimmeria", "Asteroid M", "Avalon",
    "Monster Island (Kaiju Island)", "Madripoor", "K'un-Zi", "K'un-Lun", "Latveria", "Wakanda",
}

# Without an AI provider, narration answers with these fixed texts.
FALLBACK_NARRATION = (
    "High above a bustling city, a symbol of hope and justice soared through the sky, while chaos reigned below, "
    "with malevolent laughter echoing through the streets.\nWith unwavering determination, the figure swiftly "
    "descended, effortlessly evading explosive attacks, closing the gap, and delivering a decisive blow that "
    "silenced the wicked laughter.\n\nIn the end, the battle concluded with a clear victory for the forces of good, "
    "as their commitment to peace triumphed over the chaos and villainy that had threatened the city.\nThe people "
    "knew that their protector had once again ensured their safety."
)
FALLBACK_IMAGE_URL = "https://dummyimage.com/240x320/1e8fff/ffffff&text=Fallback+Image"
FALLBACK_HERO = {"name": "Fallback hero", "level": 1, "powers": "Fallback hero powers",
                 "picture": "https://dummyimage.com/240x320/1e8fff/ffffff&text=Fallback+Hero"}
FALLBACK_VILLAIN = {"name": "Fallback villain", "level": 45, "powers": "Fallback villain powers",
                    "picture": "https://dummyimage.com/240x320/b22222/ffffff&text=Fallback+Villain"}

_NUM_RE = re.compile(r"(?<=/)\d+(?=/|$)")
_OID_RE = re.compile(r"(?<=/)[0-9a-f]{24}(?=/|$)")
_ITEM_RE = re.compile(r"^/api/(heroes|villains)/(\d+)$")


def unique(prefix="T"):
    return f"{prefix} {secrets.token_hex(5)}"


# Fighters reuse a small pool of names. The original's winner ranking only follows the first ~250 distinct
# winner names it sees (later ones never appear, and enough of them stall all statistics), so the suite must
# not create new winner names on every run.
POOL = [f"Pool Fighter {i:02d}" for i in range(1, 13)]


def fighter(level=100, **fields):
    """A fighter for a fight request; explicit fields (even empty or None) override the defaults."""
    body = {"name": secrets.choice(POOL), "level": level, "picture": f"https://img.example/{secrets.token_hex(3)}.png",
            "powers": "Flight, Strength"}
    body.update(fields)
    return body


def hero_wins(hero=None, villain=None, location=None):
    """Fighters whose levels make the hero win whatever the random adjustment."""
    body = {"hero": hero or fighter(level=1000, name=secrets.choice(POOL[:6])),
            "villain": villain or fighter(level=10, name=secrets.choice(POOL[6:]))}
    if location:
        body["location"] = location
    return body


def villain_wins(hero=None, villain=None):
    return {"hero": hero or fighter(level=10, name=secrets.choice(POOL[:6])),
            "villain": villain or fighter(level=1000, name=secrets.choice(POOL[6:]))}


# The runner reports the last request of a failed test as METHOD + route, never values.
_last = {}


def _remember(request):
    path = _OID_RE.sub("{id}", _NUM_RE.sub("{id}", request.url.path))
    _last["op"] = f"{request.method} {path}"


def _remember_response(response):
    _last["status"] = response.status_code


class Api:
    def __init__(self, client):
        self.c = client
        self.created = []

    def create(self, kind, **fields):
        body = {"name": unique(kind[:-2].title()), "level": 50}
        body.update(fields)
        r = self.c.post(f"/api/{kind}", json=body)
        assert r.status_code == 201, f"create {kind}: {r.status_code}"
        path = httpx.URL(r.headers["location"]).path
        m = _ITEM_RE.match(path)
        assert m and m.group(1) == kind, f"location path {path!r}"
        self.created.append(path)
        return path, body

    def get(self, path):
        r = self.c.get(path)
        assert r.status_code == 200, f"GET {path}: {r.status_code}"
        return r.json()

    def named(self, kind, name):
        """Characters whose name matches exactly."""
        r = self.c.get(f"/api/{kind}", params={"name_filter": name})
        assert r.status_code == 200
        return [x for x in r.json() if x["name"] == name]

    def fight(self, body):
        r = self.c.post("/api/fights", json=body)
        assert r.status_code == 200, f"fight: {r.status_code}"
        return r.json()

    def cleanup(self):
        for path in self.created:
            self.c.delete(path)


class Stream:
    """A statistics WebSocket; it pushes one message per fight processed after it connected."""

    def __init__(self, path):
        self.ws = connect(WS_URL + path, open_timeout=15, close_timeout=2)

    def drain(self):
        """Read until the stream is quiet; return the last message seen, or None."""
        last = None
        while True:
            try:
                last = json.loads(self.ws.recv(timeout=QUIET_PERIOD))
            except TimeoutError:
                return last

    def next(self, timeout=None):
        return json.loads(self.ws.recv(timeout=SETTLE_TIMEOUT if timeout is None else timeout))

    def until(self, done, timeout=None):
        """Read messages until done(message); return it, or the last one read when the time runs out."""
        deadline = time.monotonic() + (SETTLE_TIMEOUT if timeout is None else timeout)
        last = None
        while time.monotonic() < deadline:
            try:
                last = json.loads(self.ws.recv(timeout=max(0.1, deadline - time.monotonic())))
            except TimeoutError:
                break
            if done(last):
                return last
        return last

    def close(self):
        self.ws.close()


def ranking_now(api, s):
    """The current top-10 ranking: a new client only hears about the next fight, so trigger one."""
    s.drain()
    api.fight(hero_wins())
    return s.next()


def score_of(ranking, name):
    return next((x["score"] for x in ranking if x["name"] == name), None)


def _statistics_flowing(c, attempts=6):
    """True once a new fight shows up on the team stream; then read until any catch-up traffic has passed."""
    winners, team = Stream("/stats/winners"), Stream("/stats/team")
    try:
        for _ in range(attempts):
            team.drain()
            c.post("/api/fights", json=hero_wins())
            try:
                team.next(timeout=10)
            except TimeoutError:
                continue
            team.drain()
            winners.drain()
            return True
        return False
    finally:
        winners.close()
        team.close()


def _wait_until_ready(c):
    """Ready when both rosters are served, the fight service reaches its collaborators and fights are stored."""
    deadline = time.monotonic() + READY_TIMEOUT
    state = None
    while time.monotonic() < deadline:
        try:
            heroes, villains = c.get("/api/heroes"), c.get("/api/villains")
            locs = [c.get("/api/fights/randomlocation") for _ in range(5)]
            loc, pair = locs[-1], c.get("/api/fights/randomfighters")
            ok = (heroes.status_code == 200 and len(heroes.json()) > 0 and villains.status_code == 200
                  and len(villains.json()) > 0 and all(x.status_code == 200 and x.json().get("name") in LOCATIONS for x in locs)
                  and pair.status_code == 200 and pair.json()["hero"]["name"] != FALLBACK_HERO["name"]
                  and pair.json()["villain"]["name"] != FALLBACK_VILLAIN["name"])
            if ok:
                f = c.post("/api/fights", json=hero_wins())
                if f.status_code == 200 and c.get(f"/api/fights/{f.json()['id']}").status_code == 200:
                    if _statistics_flowing(c):
                        return
                    state = "statistics streams silent"
                else:
                    state = f"fight {f.status_code}"
            else:
                state = (heroes.status_code, villains.status_code, loc.status_code, pair.status_code)
        except (httpx.HTTPError, OSError, KeyError, ValueError, TypeError) as e:
            state = repr(e)[:120]
        time.sleep(3)
    pytest.exit(f"system not ready: {state}", returncode=2)


@pytest.fixture(scope="session")
def client():
    hooks = {"request": [_remember], "response": [_remember_response]}
    with httpx.Client(base_url=BASE_URL, timeout=120, event_hooks=hooks) as c:
        _wait_until_ready(c)
        yield c


@pytest.fixture
def api(client):
    a = Api(client)
    yield a
    a.cleanup()


@pytest.fixture
def stream():
    opened = []

    def open_(path):
        _last["op"] = f"WS {path}"
        s = Stream(path)
        opened.append(s)
        return s

    yield open_
    for s in opened:
        s.close()


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REVERSE") == "1":
        items.reverse()
    if os.environ.get("RUN_DESTRUCTIVE") != "1":
        skip = pytest.mark.skip(reason="destructive: set RUN_DESTRUCTIVE=1")
        for item in items:
            if "destructive" in item.keywords:
                item.add_marker(skip)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    if call.when == "setup":
        _last.clear()
    outcome = yield
    report = outcome.get_result()
    if report.failed and "op" in _last:
        item.user_properties.append(("op", _last["op"]))
        item.user_properties.append(("status", str(_last.get("status", ""))))
