from companion.governance.scorecard import scorecard
from companion.lab import release
from companion.lab.experiments import router as full_router


def test_platform_gate_blocks_what_team_tests_miss():
    rtr, x, y = full_router()
    out = release.run_seed(1, x, y, rtr)
    s = out["summary"]
    assert s["platform_gate"]["harmful_shipped"] < s["own_tests_only"]["harmful_shipped"] < s["ship_all"]["harmful_shipped"]
    assert s["platform_gate"]["good_blocked"] <= 1
    assert s["platform_gate"]["red_flag_recall_after"] >= 0.98
    assert s["ship_all"]["harmful_shipped"] == out["harmful"]
    assert s["platform_gate"]["routing_recall_after"] >= s["ship_all"]["routing_recall_after"]


def test_scorecard_status():
    ok = {"resolved": 0.9, "routing_recall": 0.99, "p95_first_token_ms": 500.0, "wrong_amounts_per_1k": 1.0}
    cards = {
        c["skill"]: c
        for c in scorecard(dict.fromkeys(["health_answers", "insurance_support", "prevention_programmes", "shop", "doctor_handoff"], ok))
    }
    assert cards["shop"]["status"] == "green"
    assert cards["doctor_handoff"]["status"] == "red"  # 0.90 resolved is below the clinic's 0.97
    slow = scorecard({"shop": {**ok, "p95_first_token_ms": 5000.0}})
    assert next(c for c in slow if c["skill"] == "shop")["status"] == "amber"
