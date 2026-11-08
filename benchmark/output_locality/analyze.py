#!/usr/bin/env python3
"""Summarize each campaign separately; preserve per-case and per-call values."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    capture = json.loads((args.capture / "CAPTURE.json").read_text())
    assert capture["status"] == "pass" and capture["kind"] == "native"
    args.output.mkdir(parents=True, exist_ok=False)
    result = {"status": "incomplete", "capture_sha256": sha(args.capture / "CAPTURE.json"),
              "order": capture["order"], "config": capture["config"], "cases": []}
    flat = []
    for case in capture["cases"]:
        assert case["status"] == "pass"
        path = args.capture / (case["name"] + ".stdout.jsonl")
        assert sha(path) == case["stdout_sha256"]
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        facts = rows[0]
        calls = [row for row in rows if row["type"] == "call"]
        assert len(calls) == 21
        current = {"facts": facts, "all_calls": calls, "arms": {}}
        for arm in ["original", "identity_copy", "degree_packed"]:
            samples = [c for c in calls if c["arm"] == arm and not c["warmup"]]
            assert len(samples) == 6 and all(c["oracle"] == "pass" for c in samples)
            stats = {clock + "_" + label: operation([c[clock + "_ns"] for c in samples])
                     for clock in ("cpu", "wall")
                     for label, operation in (("median", statistics.median), ("min", min), ("max", max))}
            current["arms"][arm] = stats
        for arm, stats in current["arms"].items():
            for clock in ("cpu", "wall"):
                stats[clock + "_ratio"] = stats[clock + "_median"] / current["arms"]["original"][clock + "_median"]
                stats[clock + "_ns_per_item"] = stats[clock + "_median"] / (facts["n"] + facts["m"])
            flat.append({"campaign": capture["order"], "config": capture["config"],
                         "family": facts["family"], "n": facts["n"], "m": facts["m"],
                         "seed": facts["graph_seed"], "arm": arm, **stats})
        result["cases"].append(current)
    result["status"] = "pass"
    result["max_recorded_load1"] = max(c["load1"] for case in result["cases"] for c in case["all_calls"])
    result["host_idle_certified"] = False
    (args.output / "analysis.json").write_text(json.dumps(result, indent=2) + "\n")
    with (args.output / "summary.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0]))
        writer.writeheader(); writer.writerows(flat)
    lines = ["# Full-solver degree-packing results", "",
             f"Configuration: `{capture['config']}`. Campaign: `{capture['order']}`. "
             "All preprocessing and temporary-input destruction included. Each ratio is the ratio of six-call medians; "
             "two-seed ranges are not confidence intervals. This host is not certified idle.", "",
             "| Family | n | Packed/original CPU | Packed/original wall | Copy/original CPU |", "|---|---:|---:|---:|---:|"]
    groups = sorted({(r["family"], r["n"]) for r in flat})
    def span(values):
        return f"{min(values):.3f}–{max(values):.3f}×"
    for family, n in groups:
        group = [r for r in flat if (r["family"], r["n"]) == (family, n)]
        packed = [r for r in group if r["arm"] == "degree_packed"]
        copied = [r for r in group if r["arm"] == "identity_copy"]
        lines.append(f"| {family} | {n:,} | {span([r['cpu_ratio'] for r in packed])} | "
                     f"{span([r['wall_ratio'] for r in packed])} | {span([r['cpu_ratio'] for r in copied])} |")
    (args.output / "SUMMARY.md").write_text("\n".join(lines) + "\n")
    print("analyzed", len(result["cases"]), "cases", len(flat), "arm aggregates")


if __name__ == "__main__":
    main()
