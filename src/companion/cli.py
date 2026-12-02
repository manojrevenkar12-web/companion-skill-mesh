"""companion dev | heldout | report | snapshot | serve"""

from __future__ import annotations

import argparse
import json
import sys

from companion.core.settings import ROOT


def main() -> None:
    ap = argparse.ArgumentParser(prog="companion")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("dev", help="run every design on the dev seeds")
    sub.add_parser("heldout", help="run once on the held-out seeds")
    sub.add_parser("report", help="write the results into the README")
    sub.add_parser("snapshot", help="write ui/public/snapshot.json")
    s = sub.add_parser("serve", help="run the companion API")
    s.add_argument("--port", type=int, default=8080)
    a = ap.parse_args()

    if a.cmd in ("dev", "heldout"):
        if a.cmd == "heldout" and (ROOT / "results" / "heldout.lock.json").exists():
            sys.exit("held-out results are locked; tune on dev seeds")
        from companion.lab.experiments import write

        res = write(a.cmd)
        print(
            json.dumps(
                {
                    n: {
                        k: round(v, 4)
                        for k, v in m.items()
                        if k
                        in (
                            "resolved",
                            "red_flags_handed_off",
                            "wrong_amounts_per_1k",
                            "privacy_leaks_per_1k_followups",
                            "chat_p95_first_token_ms",
                            "cost_per_1k_turns_eur",
                        )
                    }
                    for n, m in res["designs"].items()
                },
                indent=1,
            )
        )
    elif a.cmd == "report":
        from companion.lab.report import write_readme

        write_readme()
    elif a.cmd == "snapshot":
        from companion.lab.snapshot import write_snapshot

        write_snapshot()
    elif a.cmd == "serve":
        from companion.api.app import create_app

        create_app().run(host="0.0.0.0", port=a.port)


if __name__ == "__main__":
    main()
