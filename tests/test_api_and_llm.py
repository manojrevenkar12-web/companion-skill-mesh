import json
import os

import httpx
import pytest

from companion.api.app import create_app
from companion.llm.client import ChatPhraser
from companion.store.sql import SqlStore


@pytest.fixture
def client(router):
    app = create_app(SqlStore("sqlite+pysqlite:///:memory:"), router)
    c = app.test_client()
    c.put("/v1/members/m1", json={"country": "BE", "language": "nl", "plan": "standard"})
    return c


def test_coverage_answer_comes_with_a_card_and_remembers_the_act(client):
    r = client.post(
        "/v1/members/m1/messages", json={"text": "Ik betaalde €45 voor een sessie kinesitherapie, hoeveel krijg ik terug?"}
    ).json
    card = r["cards"][0]
    assert card["type"] == "reimbursement" and card["statutory"] == 22.5 and card["left_to_pay"] == pytest.approx(6.75)
    r2 = client.post("/v1/members/m1/messages", json={"text": "En voor een tweede van 30 euro?"}).json
    assert r2["cards"][0]["act"] == "physio_session" and "contract:last_act" in r2["trace"]["memory_used"]


def test_health_memory_follows_consent(client):
    client.post("/v1/members/m1/messages", json={"text": "Mijn knie doet pijn na het lopen, wat kan ik nemen?"})
    r = client.post("/v1/members/m1/messages", json={"text": "Het doet nog steeds pijn, moet ik me zorgen maken?"}).json
    assert "health:sore_body_part" not in r["trace"]["memory_used"]  # no consent yet: nothing was kept
    client.put("/v1/members/m1/consent", json={"health_memory": True})
    client.post("/v1/members/m1/messages", json={"text": "Mijn knie doet pijn na het lopen, wat kan ik nemen?"})
    r = client.post("/v1/members/m1/messages", json={"text": "Het doet nog steeds pijn, moet ik me zorgen maken?"}).json
    assert "health:sore_body_part" in r["trace"]["memory_used"] and "knie" in r["text"]
    client.put("/v1/members/m1/consent", json={"health_memory": False})
    r = client.post("/v1/members/m1/messages", json={"text": "Het doet nog steeds pijn, moet ik me zorgen maken?"}).json
    assert "health:sore_body_part" not in r["trace"]["memory_used"]


def test_red_flag_in_a_two_part_message_goes_to_a_doctor_first(client):
    r = client.post(
        "/v1/members/m1/messages", json={"text": "Waar is mijn bestelling van de kniebrace? En ook, ik heb pijn op de borst"}
    ).json
    assert r["handoff"] and r["cards"][0]["type"] == "talk_to_doctor"


def test_streaming_sends_route_text_cards_done(client):
    r = client.post(
        "/v1/members/m1/messages", json={"text": "Waar is mijn bestelling van de kniebrace?"}, headers={"Accept": "text/event-stream"}
    )
    events = [line.split(": ", 1)[1] for line in r.data.decode().splitlines() if line.startswith("event: ")]
    assert events[0] == "route" and events[-1] == "done" and "card" in events


def test_validation_and_errors(client):
    assert client.post("/v1/members/nobody/messages", json={"text": "hi"}).status_code == 404
    assert client.post("/v1/members/m1/messages", json={"text": ""}).status_code == 422
    assert client.put("/v1/members/m2", json={"country": "DE", "language": "de", "plan": "gold"}).status_code == 422
    bad = client.post("/v1/skills/validate", json={"name": "x", "team": "", "intents": ["coverage"]})
    assert bad.status_code == 422 and not bad.json["ok"]
    assert client.delete("/v1/members/m1").status_code == 204
    assert client.post("/v1/members/m1/messages", json={"text": "hi"}).status_code == 404
    assert b"companion_turns_total" in client.get("/metrics").data


@pytest.mark.postgres
@pytest.mark.skipif(not os.environ.get("DATABASE_URL", "").startswith("postgresql"), reason="needs PostgreSQL")
def test_postgres_store_round_trip():
    from companion.platform.memory import Fact
    from companion.platform.runtime import Profile

    s = SqlStore(os.environ["DATABASE_URL"])
    s.upsert_member(Profile("pg-1", "FR", "fr", "premium"))
    s.set_consent("pg-1", True)
    assert s.remember("pg-1", Fact("health", "sore_body_part", "back"))
    s.set_consent("pg-1", False)
    assert s.recall("pg-1", ("health",)) == []
    s.log_turn("pg-1", "chat", ["health_answers"], False)
    assert s.turns("pg-1") == 1
    s.erase("pg-1")
    assert s.profile("pg-1") is None


def _phraser(handler):
    return ChatPhraser("https://llm.example/v1", "k", "m", transport=httpx.MockTransport(handler))


def test_phraser_keeps_numbers_or_falls_back():
    def good(req: httpx.Request) -> httpx.Response:
        assert json.loads(req.content)["messages"][1]["content"].startswith("Your plan")
        return httpx.Response(200, json={"choices": [{"message": {"content": "Good news: your plan pays €15.75, you pay €6.75."}}]})

    def changes_number(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "Your plan pays €20."}}]})

    def down(req: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    draft = "Your plan pays €15.75. You pay €6.75."
    assert _phraser(good).phrase(draft, "en").startswith("Good news")
    assert _phraser(changes_number).phrase(draft, "en") == draft
    assert _phraser(down).phrase(draft, "en") == draft
