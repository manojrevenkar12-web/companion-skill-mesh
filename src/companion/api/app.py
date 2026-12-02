"""Flask API for the companion. DATABASE_URL picks the store (PostgreSQL in production, SQLite or memory locally)."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from functools import cache
from typing import Any

from flask import Flask, Response, abort, jsonify, request
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest

from companion.core.settings import ROOT, settings
from companion.platform.contract import Manifest, registry, validate
from companion.platform.router import Router, train
from companion.platform.runtime import Companion, Phraser, Profile
from companion.store.sql import SqlStore
from companion.world.conversations import training_examples

LANGS = {"en", "fr", "nl", "es"}


@cache
def default_router() -> Router:
    eng = settings().engine
    x, y = training_examples(int(eng["router_training_seed"]), int(os.environ.get("ROUTER_TRAINING_MEMBERS", 2500)), 0.0)
    return train(x, y)


def _phraser() -> Phraser | None:
    url = os.environ.get("LLM_BASE_URL")
    if not url:
        return None
    from companion.llm.client import ChatPhraser

    return ChatPhraser(url, os.environ.get("LLM_API_KEY", ""), os.environ.get("LLM_MODEL", "mistral-small-latest"))


def create_app(store: SqlStore | None = None, router: Router | None = None) -> Flask:
    app = Flask(__name__)
    db = store or SqlStore(os.environ.get("DATABASE_URL", "sqlite+pysqlite:///:memory:"))
    companion = Companion(router or default_router(), db, _phraser())
    reg = CollectorRegistry()
    turns = Counter("companion_turns_total", "Member turns", ["channel", "skill"], registry=reg)
    handoffs = Counter("companion_red_flag_handoffs_total", "Red flags sent to a doctor", registry=reg)
    seconds = Histogram("companion_turn_seconds", "Time to build a reply", registry=reg)

    def body() -> dict[str, Any]:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            abort(400, "send a JSON object")
        return data

    @app.get("/healthz")
    def healthz() -> Any:
        return {"status": "ok"}

    @app.get("/metrics")
    def metrics() -> Response:
        return Response(generate_latest(reg), mimetype="text/plain")

    @app.get("/v1/skills")
    def skills() -> Any:
        return jsonify([{**m.__dict__, "intents": list(m.intents)} for m in registry().values()])

    @app.post("/v1/skills/validate")
    def validate_skill() -> Any:
        d = body()
        m = Manifest.parse(str(d.get("name", "")), d)
        errors = validate(m, registry())
        return jsonify({"ok": not errors, "errors": errors}), (200 if not errors else 422)

    @app.put("/v1/members/<member>")
    def put_member(member: str) -> Any:
        d = body()
        if (
            d.get("country") not in settings().countries["countries"]
            or d.get("language") not in LANGS
            or d.get("plan") not in ("essential", "standard", "premium")
        ):
            abort(422, "country must be FR, BE or ES; language en, fr, nl or es; plan essential, standard or premium")
        db.upsert_member(Profile(member, str(d["country"]), str(d["language"]), str(d["plan"])))
        return {"member": member}, 200

    @app.put("/v1/members/<member>/consent")
    def put_consent(member: str) -> Any:
        d = body()
        if db.profile(member) is None:
            abort(404, "unknown member")
        db.set_consent(member, bool(d.get("health_memory", False)))
        return {"member": member, "health_memory": db.consent(member)}

    @app.delete("/v1/members/<member>")
    def erase(member: str) -> Any:
        db.erase(member)
        return "", 204

    @app.post("/v1/members/<member>/messages")
    def message(member: str) -> Any:
        d = body()
        p = db.profile(member)
        if p is None:
            abort(404, "unknown member; PUT /v1/members/<id> first")
        text = str(d.get("text", "")).strip()
        if not text or len(text) > 2000:
            abort(422, "text must be 1 to 2000 characters")
        channel = d.get("channel", "chat")
        if channel not in ("chat", "voice"):
            abort(422, "channel must be chat or voice")
        with seconds.time():
            reply = companion.handle(p, text, str(channel))
        for s in reply.trace.get("skills") or ["clarify"]:
            turns.labels(channel, s).inc()
        if reply.handoff:
            handoffs.inc()
        db.log_turn(member, str(channel), list(reply.trace.get("skills", [])), reply.handoff)
        if "text/event-stream" in request.headers.get("Accept", ""):
            return Response(_stream(reply.as_dict()), mimetype="text/event-stream")
        return jsonify(reply.as_dict())

    @app.get("/v1/scorecard")
    def get_scorecard() -> Any:
        path = ROOT / "results" / "heldout.json"
        if not path.exists():
            abort(404, "no held-out results yet; run `companion heldout`")
        return jsonify(json.loads(path.read_text())["scorecard"])

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(422)
    def problem(e: Any) -> Any:
        return jsonify({"error": e.description}), e.code

    return app


def _stream(reply: dict[str, Any]) -> Iterator[str]:
    """Server-sent events: routing first (the app can show which skill answers), then text in chunks, then cards."""
    yield f"event: route\ndata: {json.dumps(reply['trace'])}\n\n"
    words = reply["text"].split(" ")
    for i in range(0, len(words), 6):
        yield f"event: text\ndata: {json.dumps(' '.join(words[i : i + 6]))}\n\n"
    for c in reply["cards"]:
        yield f"event: card\ndata: {json.dumps(c)}\n\n"
    yield f"event: done\ndata: {json.dumps({'handoff': reply['handoff']})}\n\n"
