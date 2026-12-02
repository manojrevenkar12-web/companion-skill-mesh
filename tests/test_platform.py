import pytest

from companion.platform import entities
from companion.platform.contract import Manifest, registry, validate
from companion.platform.coverage import reimburse
from companion.platform.memory import Fact, InMemoryStore
from companion.platform.redflag import is_red_flag, lexicon_hit
from companion.platform.runtime import Profile
from companion.store.sql import SqlStore


def test_entities_in_four_languages():
    assert entities.act("J'ai payé 45 € pour une séance de kiné") == "physio_session"
    assert entities.price("J'ai payé 45 € pour une séance de kiné") == 45.0
    assert entities.price("een tandkroon van 600 euro") == 600.0
    assert entities.act("una corona dental") == "dental_crown"
    assert entities.body("me duele la rodilla") == "knee"
    assert entities.price("no amount here") is None


def test_country_rules():
    fr = reimburse("FR", "standard", "gp_visit", 50)
    assert fr.statutory == 19.0  # 70% of €30 minus the €2 deductible
    assert fr.plan == pytest.approx(24.8)
    assert fr.statutory + fr.plan + fr.left_to_pay == pytest.approx(50)
    es = reimburse("ES", "premium", "dental_crown", 600)
    assert es.statutory == 0.0 and es.plan == 450  # capped
    be = reimburse("BE", "essential", "glasses", 200)
    assert be.statutory == 0.0 and be.plan == 80


def test_red_flags_survive_a_lost_word(router):
    assert lexicon_hit("Ik heb pijn op de borst")
    assert lexicon_hit("de repente no puedo hablar bien")  # three-word phrase, one word lost is still a hit
    assert lexicon_hit("je n'arrive parler")
    assert not lexicon_hit("Where is my order for the knee brace?")
    assert is_red_flag("My throat is swelling after eating peanuts", router)


def test_router_splits_two_part_messages(router):
    routed = router.route(["Où est ma commande de genouillère ? Et aussi, combien Alan rembourse pour une couronne dentaire à 600 € ?"])[0]
    assert set(routed) == {"shop_order", "coverage"}


def test_the_registry_passes_its_own_contract():
    reg = registry()
    assert all(validate(m, reg) == [] for m in reg.values())


def test_contract_rejects_bad_manifests():
    reg = registry()
    bad = Manifest("travel", "", ("coverage",), ("crystal_ball",), ("FR", "DE"), ("fax",), ("dreams",), 5000, red_flag=True)
    errs = " | ".join(validate(bad, reg))
    for msg in (
        "team is required",
        "already belong to insurance_support",
        "unknown tools",
        "unknown channels",
        "unknown countries",
        "unknown memory kinds",
        "latency budget",
        "red-flag skill",
        "resolved_min",
    ):
        assert msg in errs


@pytest.fixture(params=["memory", "sqlite"])
def store(request):
    if request.param == "memory":
        s = InMemoryStore()
    else:
        s = SqlStore("sqlite+pysqlite:///:memory:")
        s.upsert_member(Profile("m", "FR", "fr", "standard"))
    return s


def test_health_memory_needs_consent_and_goes_when_withdrawn(store):
    store.set_consent("m", False)
    assert not store.remember("m", Fact("health", "sore_body_part", "knee"))
    assert store.remember("m", Fact("contract", "last_act", "gp_visit"))
    store.set_consent("m", True)
    assert store.remember("m", Fact("health", "sore_body_part", "knee"))
    assert {f.kind for f in store.recall("m", ("health", "contract"))} == {"health", "contract"}
    store.set_consent("m", False)
    assert [f.kind for f in store.recall("m", ("health", "contract"))] == ["contract"]
    store.erase("m")
    assert store.recall("m", ("health", "contract", "programme")) == []


def test_unknown_memory_kind_is_refused(store):
    store.set_consent("m", True)
    with pytest.raises(ValueError):
        store.remember("m", Fact("gossip", "x", "y"))
