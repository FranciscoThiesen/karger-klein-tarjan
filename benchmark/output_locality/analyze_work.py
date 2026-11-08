#!/usr/bin/env python3
"""Compare untimed solver counters without charging preprocessing to them."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    capture = json.loads((args.capture / "CAPTURE.json").read_text())
    assert capture["status"] == "pass" and capture["kind"] == "work"
    args.output.mkdir(parents=True, exist_ok=False)
    result = {"status": "incomplete", "capture_sha256": sha(args.capture / "CAPTURE.json"),
              "config": capture["config"], "scope": "Untimed solver counters only; excludes preprocessing and implicit library work",
              "cases": []}
    rows = []
    for case in capture["cases"]:
        path = args.capture / (case["name"] + ".stdout.jsonl")
        assert sha(path) == case["stdout_sha256"] and case["status"] == "pass"
        data = [json.loads(line) for line in path.read_text().splitlines()]
        facts = data[0]
        work = {r["arm"]: {k: v for k, v in r.items() if k not in ("type", "arm", "solver_only")}
                for r in data if r["type"] == "work"}
        assert set(work) == {"original", "identity_copy", "degree_packed"}
        assert work["original"] == work["identity_copy"], "copy control changed deterministic work"
        changed = {key: {"original": value, "degree_packed": work["degree_packed"][key]}
                   for key, value in work["original"].items() if value != work["degree_packed"][key]}
        result["cases"].append({"facts": facts, "work": work, "changed_fields": changed})
        for arm, values in work.items():
            rows.append({"config": capture["config"], "family": facts["family"], "n": facts["n"],
                         "m": facts["m"], "seed": facts["graph_seed"], "arm": arm, **values})
    result["cases_with_changed_fields"] = sum(bool(c["changed_fields"]) for c in result["cases"])
    result["status"] = "pass"
    (args.output / "work.json").write_text(json.dumps(result, indent=2) + "\n")
    with (args.output / "work.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    print("analyzed", len(result["cases"]), "cases; changed solver work in", result["cases_with_changed_fields"])


if __name__ == "__main__":
    main()
