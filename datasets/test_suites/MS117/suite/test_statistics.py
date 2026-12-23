"""Live fight statistics pushed over WebSockets: team scores and the top-10 winners."""
import pytest

from conftest import fighter, hero_wins, ranking_now, score_of, unique, villain_wins


def team_fields(m):
    return set(m) == {"heroWins", "villainWins", "numberOfFights", "heroWinRatio"}


def test_team_stream_counts_hero_win(api, stream):
    s = stream("/stats/team")
    s.drain()
    api.fight(hero_wins())
    a = s.next()
    api.fight(hero_wins())
    b = s.next()
    assert team_fields(a) and team_fields(b)
    assert b["heroWins"] == a["heroWins"] + 1
    assert b["villainWins"] == a["villainWins"]
    assert b["numberOfFights"] == a["numberOfFights"] + 1


def test_team_stream_counts_villain_win(api, stream):
    s = stream("/stats/team")
    s.drain()
    api.fight(hero_wins())
    a = s.next()
    api.fight(villain_wins())
    b = s.next()
    assert b["villainWins"] == a["villainWins"] + 1
    assert b["heroWins"] == a["heroWins"]
    assert b["numberOfFights"] == a["numberOfFights"] + 1


def test_team_totals_consistent(api, stream):
    s = stream("/stats/team")
    s.drain()
    api.fight(villain_wins())
    m = s.next()
    assert m["numberOfFights"] == m["heroWins"] + m["villainWins"]
    assert m["numberOfFights"] >= 1
    assert m["heroWinRatio"] == pytest.approx(m["heroWins"] / m["numberOfFights"])


def test_team_stream_one_message_per_fight(api, stream):
    s = stream("/stats/team")
    s.drain()
    for _ in range(3):
        api.fight(hero_wins())
    msgs = [s.next() for _ in range(3)]
    assert [m["numberOfFights"] for m in msgs] == [msgs[0]["numberOfFights"] + i for i in range(3)]
    assert s.drain() is None


def test_rejected_fight_not_counted(api, stream):
    s = stream("/stats/team")
    s.drain()
    assert api.c.post("/api/fights", json={"hero": fighter()}).status_code == 400
    assert s.drain() is None


def test_streams_are_broadcast_to_every_client(api, stream):
    s1, s2 = stream("/stats/team"), stream("/stats/team")
    s1.drain()
    s2.drain()
    api.fight(hero_wins())
    assert s1.next() == s2.next()


def test_winners_ranking_counts_wins(api, stream):
    s = stream("/stats/winners")
    top = ranking_now(api, s)
    name, score = top[0]["name"], top[0]["score"]
    api.fight(hero_wins(hero=fighter(name=name, level=1000)))
    after = s.until(lambda m: score_of(m, name) == score + 1)
    assert score_of(after, name) == score + 1
    assert all(set(x) == {"name", "score"} for x in after)


def test_winners_ranking_sorted_and_capped(api, stream):
    s = stream("/stats/winners")
    top = ranking_now(api, s)
    assert 1 <= len(top) <= 10
    scores = [x["score"] for x in top]
    assert scores == sorted(scores, reverse=True)
    assert len({x["name"] for x in top}) == len(top)
    assert all(isinstance(x["score"], int) and x["score"] >= 1 for x in top)


def test_winners_ranking_credits_villains(api, stream):
    s = stream("/stats/winners")
    top = ranking_now(api, s)
    name, score = top[-1]["name"], top[-1]["score"]
    api.fight(villain_wins(villain=fighter(name=name, level=1000)))
    after = s.until(lambda m: score_of(m, name) == score + 1)
    assert score_of(after, name) == score + 1


def test_losers_not_ranked(api, stream):
    s = stream("/stats/winners")
    s.drain()
    loser = unique("Loser")
    api.fight(hero_wins(villain=fighter(name=loser, level=1)))
    top = s.next()
    assert score_of(top, loser) is None


def test_winner_score_keeps_growing(api, stream):
    s = stream("/stats/winners")
    top = ranking_now(api, s)
    name, score = top[0]["name"], top[0]["score"]
    for _ in range(3):
        api.fight(hero_wins(hero=fighter(name=name, level=1000)))
    after = s.until(lambda m: score_of(m, name) == score + 3)
    assert score_of(after, name) == score + 3
    assert after[0]["name"] == name


def test_ranking_update_per_fight(api, stream):
    s = stream("/stats/winners")
    top = ranking_now(api, s)
    name = top[0]["name"]
    for _ in range(2):
        api.fight(hero_wins(hero=fighter(name=name, level=1000)))
    first, second = s.next(), s.next()
    assert score_of(second, name) == score_of(first, name) + 1
