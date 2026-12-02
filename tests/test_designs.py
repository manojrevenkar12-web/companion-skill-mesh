from companion.lab.designs import DESIGNS, metrics, run
from companion.world.conversations import conversations


def _m(router, name, turns):
    return metrics(run(DESIGNS[name], turns, router, 3))


def test_designs_differ_where_they_should(router):
    turns = conversations(3, 1500)
    one, bots, mesh = (_m(router, n, turns) for n in ("one_agent", "team_bots", "skill_mesh"))
    assert mesh["resolved"] > one["resolved"] > bots["resolved"]
    assert mesh["red_flags_handed_off"] >= 0.99 > one["red_flags_handed_off"]
    assert mesh["privacy_leaks_per_1k_followups"] == 0 < one["privacy_leaks_per_1k_followups"]
    assert mesh["wrong_amounts_per_1k"] < one["wrong_amounts_per_1k"]
    assert bots["resolved_multi"] < mesh["resolved_multi"]


def test_ablations_move_their_metric(router):
    turns = conversations(4, 1500)
    mesh = _m(router, "skill_mesh", turns)
    assert _m(router, "mesh_no_consent_filter", turns)["privacy_leaks_per_1k_followups"] > 0
    assert _m(router, "mesh_no_memory", turns)["asked_again_with_consent"] > mesh["asked_again_with_consent"]
    assert _m(router, "mesh_no_country_rules", turns)["wrong_amounts_per_1k_ES"] > 500
    assert _m(router, "mesh_model_writes_amounts", turns)["wrong_amounts_per_1k"] > mesh["wrong_amounts_per_1k"]
    assert _m(router, "mesh_classifier_routing_only", turns)["routed_by_model_fallback"] == 0


def test_same_luck_for_every_run(router):
    turns = conversations(6, 400)
    assert _m(router, "skill_mesh", turns) == _m(router, "skill_mesh", turns)
