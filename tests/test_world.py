from companion.core.rng import rng
from companion.world.conversations import conversations, members, training_examples, transcribe
from companion.world.language import EXTRA_TEMPLATES, LANGS, TEMPLATES


def test_every_intent_has_every_language_and_a_held_back_phrasing():
    for pools in (TEMPLATES, EXTRA_TEMPLATES):
        for intent, by_lang in pools.items():
            assert set(by_lang) == set(LANGS), intent
            assert all(len(v) >= 3 for v in by_lang.values()), intent


def test_training_never_uses_the_held_back_phrasing():
    texts, _ = training_examples(3, 400, 0.0)
    held_back = {pool[-1].split("{")[0].strip() for by in TEMPLATES.values() for pool in by.values() if pool[-1].split("{")[0].strip()}
    assert not any(t.startswith(h) for t in texts for h in held_back if len(h) > 12)


def test_worlds_are_reproducible_and_cover_three_countries():
    a, b = conversations(5, 300), conversations(5, 300)
    assert [t.text for t in a] == [t.text for t in b]
    assert {m.country for m in members(5, 2000)} == {"FR", "BE", "ES"}


def test_followups_carry_what_they_depend_on():
    turns = conversations(2, 1500)
    conv = [t for t in turns if t.needs == "conversation"]
    later = [t for t in turns if t.needs == "health_memory"]
    assert conv and later
    assert all(t.act for t in conv)
    assert all(t.remembered_body for t in later)


def test_speech_to_text_drops_punctuation_and_currency():
    out = transcribe("I paid €45, what do I get back?", rng(1, "x"))
    assert "€" not in out and "?" not in out and out == out.lower()
