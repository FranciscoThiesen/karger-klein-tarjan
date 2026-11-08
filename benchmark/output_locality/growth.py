#!/usr/bin/env python3
"""Compute adjacent-size growth within each configuration/campaign/family/seed.

This reader is separate from the frozen native-capture source bindings. It adds
no measurement and never pools campaigns, configurations, or graph seeds.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.analysis.read_text())
    assert data["status"] == "pass"
    args.output.mkdir(parents=True, exist_ok=False)
    grouped = {}
    for case in data["cases"]:
        facts = case["facts"]
        grouped.setdefault((facts["family"], facts["graph_seed"]), []).append(case)
    rows = []
    for (family, seed), cases in sorted(grouped.items()):
        cases.sort(key=lambda c: c["facts"]["n"])
        for first, second in zip(cases, cases[1:]):
            a, b = first["facts"], second["facts"]
            size_ratio = (b["m"] + b["n"]) / (a["m"] + a["n"])
            for arm in ("original", "identity_copy", "degree_packed"):
                for clock in ("cpu", "wall"):
                    t0 = first["arms"][arm][clock + "_median"]
                    t1 = second["arms"][arm][clock + "_median"]
                    ratio = t1 / t0
                    rows.append({"campaign": data["order"], "config": data["config"],
                                 "family": family, "seed": seed, "arm": arm, "clock": clock,
                                 "n_before": a["n"], "n_after": b["n"],
                                 "items_before": a["n"] + a["m"], "items_after": b["n"] + b["m"],
                                 "time_before_ns": t0, "time_after_ns": t1,
                                 "size_ratio": size_ratio, "time_ratio": ratio,
                                 "per_item_cost_ratio": ratio / size_ratio,
                                 "effective_exponent": math.log(ratio) / math.log(size_ratio)})
    result = {"status": "pass", "analysis_sha256": hashlib.sha256(args.analysis.read_bytes()).hexdigest(),
              "note": "Finite-range slopes are descriptive, not an asymptotic-complexity proof.", "rows": rows}
    (args.output / "growth.json").write_text(json.dumps(result, indent=2) + "\n")
    if rows:
        with (args.output / "growth.csv").open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    print("computed", len(rows), "adjacent-size clock/arm contrasts")


if __name__ == "__main__":
    main()
