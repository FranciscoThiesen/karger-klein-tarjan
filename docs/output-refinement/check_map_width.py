#!/usr/bin/env python3
"""Independently replay map-width arithmetic and recorded gates from raw data.

No project analyzer is imported. Only relative receipts/records are required;
native executables and their original absolute paths are not needed. Matching
build/capture binary digests checks receipt consistency, not a binary rebuild.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "benchmark/results/map-width-2026-11-07"
ARMS = ("baseline", "wide_refactor", "narrow")
CLOCKS = ("cpu", "wall")
ORDERS = ((0, 1, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0), (0, 2, 1), (1, 0, 2))
DENSE = ("leaf_hierarchy4", "leaf_shuffled4", "random_32")
SPARSE = ("grid2d_random", "star", "hierarchical_path")
SEEDS = (19000013, 19000043)
MACROS = ("KKT_EXPERIMENT_RETAIN_PARALLEL", "KKT_EXPERIMENT_PACKED_MINIMUM",
          "KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP", "KKT_EXPERIMENT_EIGHTH_SAMPLING",
          "KKT_EXPERIMENT_COMPRESSED_QUERIES", "KKT_EXPERIMENT_DEPTH_QUERIES",
          "KKT_EXPERIMENT_PREFIX_LABEL_DEPTH", "KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS")
WIDTH_FIELDS = ("narrow_calls", "wide_calls", "converted_vertices")
EXTRA_FIELDS = ("initialized_slots", "contraction_vertex_visits")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def median(values):
    assert len(values) == 6
    ordered = sorted(values)
    return Fraction(ordered[2] + ordered[3], 2)


def matrix(order):
    cases = [(family, 2 ** exponent, seed)
             for family in DENSE for exponent in range(14, 21) for seed in SEEDS]
    cases += [(family, 2 ** exponent, seed)
              for family in SPARSE for exponent in (14, 16, 18, 20) for seed in SEEDS]
    assert len(cases) == 66 and len(set(cases)) == 66
    random.Random(20261107).shuffle(cases)
    return cases[::-1] if order == "reverse" else cases


def expected_edges(family, n):
    if family in DENSE:
        return 32 * n
    if family == "grid2d_random":
        side = math.isqrt(n)
        assert side * side == n
        return 2 * n - 2 * side
    return n - 1


def capture_rows(folder, kind, order, build):
    capture_path = folder / "CAPTURE.json"
    capture = read(capture_path)
    assert capture["status"] == "pass" and capture["kind"] == kind
    assert capture["order"] == order and len(capture["cases"]) == 66
    assert capture["build_sha256"] == sha(STUDY / "build01/BUILD.json")
    assert capture["base_revision"] == build["base_revision"]
    assert capture["source_sha256"] == build["source_sha256"]
    assert capture["binary_sha256"] == build["builds"][kind]["binary_sha256"]
    assert len(list(folder.glob("*.stdout.jsonl"))) == 66
    assert len(list(folder.glob("*.stderr.txt"))) == 66
    result = []
    for ordinal, (record, intended) in enumerate(zip(capture["cases"], matrix(order))):
        family, n, seed = intended
        name = f"{ordinal:02d}-{family}-{n}-{seed}"
        assert record["name"] == name
        assert (record["family"], record["n"], record["graph_seed"]) == intended
        assert record["status"] == "pass" and record["exit_code"] == 0
        assert record["elapsed_ns"] > 0
        assert record["command"][1:] == [family, str(n), str(seed), "42", order]
        raw = folder / (name + ".stdout.jsonl")
        assert sha(raw) == record["stdout_sha256"]
        assert sha(folder / (name + ".stderr.txt")) == record["stderr_sha256"]
        rows = [json.loads(line) for line in raw.read_text().splitlines()]
        facts = rows[0]
        assert facts["type"] == "case"
        assert (facts["family"], facts["n"], facts["graph_seed"]) == intended
        assert facts["m"] == expected_edges(family, n)
        assert facts["solver_seed"] == 42 and facts["result_contract"] == "vector"
        assert facts["reverse"] is (order == "reverse")
        assert type(facts["fingerprint"]) is int
        expected_calls = 21 if kind == "native" else 3
        assert rows[-1] == dict(type="complete", status="pass", calls=expected_calls)
        result.append((facts, rows[1:-1]))
    return capture, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-only", action="store_true",
                        help="Check the two native campaigns before the separate work capture closes")
    args = parser.parse_args()
    build = read(STUDY / "build01/BUILD.json")
    assert build["status"] == "pass" and tuple(build["macros"]) == MACROS
    for kind in ("native", "work", "sanitizer"):
        record = build["builds"][kind]
        assert record["last_build_exit"] == record["link_exit"] == record["self_test_exit"] == 0
        tests = read(STUDY / ("build01/" + kind + ".self-test.stdout"))
        assert tests["status"] == "pass" and tests["prefix_cases"] > 0
        assert tests["full_solver_triples"] > 0

    checked = dict(json_numeric=0, csv_numeric=0, growth_numeric=0, work_equivalences=0)
    receipts, facts_by_key, recomputed, outcome, measured_load = {}, {}, {}, {}, []
    summaries = {}

    def equal_number(actual, expected, bucket):
        assert isinstance(actual, (int, float)) and not isinstance(actual, bool)
        assert math.isfinite(actual)
        assert math.isclose(float(expected), actual, rel_tol=1e-12, abs_tol=1e-12), (actual, expected)
        checked[bucket] += 1

    for order in ("forward", "reverse"):
        folder = STUDY / ("capture-" + order + "01")
        capture, cases = capture_rows(folder, "native", order, build)
        analysis_path = STUDY / ("analysis-" + order + "01/analysis.json")
        analysis = read(analysis_path)
        assert analysis["status"] == "pass" and analysis["kind"] == "native"
        assert analysis["order"] == order and analysis["base_revision"] == build["base_revision"]
        assert analysis["capture_sha256"] == sha(folder / "CAPTURE.json")
        assert analysis["host_idle_certified"] is False
        assert len(analysis["cases"]) == 66
        expected_flat = []
        campaign_values, campaign_load = {}, []
        for (facts, calls), exported in zip(cases, analysis["cases"]):
            assert len(calls) == 21
            assert facts == exported["facts"] and calls == exported["calls"]
            key = (facts["family"], facts["n"], facts["graph_seed"])
            invariant = {k: v for k, v in facts.items() if k != "reverse"}
            assert key not in facts_by_key or facts_by_key[key] == invariant
            facts_by_key[key] = invariant
            for index, call in enumerate(calls):
                round_ = index // 3 - 1
                permutation = ORDERS[0 if round_ < 0 else round_]
                if order == "reverse":
                    permutation = permutation[::-1]
                assert call["type"] == "call" and call["call"] == index
                assert call["round"] == round_ and call["warmup"] is (round_ < 0)
                assert call["arm"] == ARMS[permutation[index % 3]]
                assert call["oracle"] == "pass" and call["selected"] == facts["n"] - 1
                for clock in ("cpu", "wall", "continuous"):
                    assert type(call[clock + "_ns"]) is int and call[clock + "_ns"] > 0
                assert abs(call["wall_ns"] - call["continuous_ns"]) < 10000000 + call["wall_ns"] // 100
                campaign_load.append(call["load1"])
            medians = {arm: {clock: median([call[clock + "_ns"] for call in calls
                        if call["arm"] == arm and not call["warmup"]]) for clock in CLOCKS} for arm in ARMS}
            arms = {}
            for arm in ARMS:
                arms[arm] = {}
                samples = [call for call in calls if call["arm"] == arm and not call["warmup"]]
                for clock in CLOCKS:
                    values = [call[clock + "_ns"] for call in samples]
                    expected = dict(median=medians[arm][clock], min=min(values), max=max(values),
                                    ratio=medians[arm][clock] / medians["baseline"][clock],
                                    ratio_to_wide=medians[arm][clock] / medians["wide_refactor"][clock],
                                    ns_per_item=medians[arm][clock] / (facts["m"] + facts["n"]))
                    for suffix, value in expected.items():
                        field = clock + "_" + suffix
                        arms[arm][field] = value
                        equal_number(exported["arms"][arm][field], value, "json_numeric")
                expected_flat.append(dict(family=key[0], n=key[1], m=facts["m"], seed=key[2], arm=arm, **arms[arm]))
            passes = all(arms["narrow"][clock + "_ratio"] <= Fraction(9, 10) for clock in CLOCKS)
            assert exported["passes_case_screen"] is passes
            outcome[(order,) + key] = passes
            campaign_values[key] = (facts, arms)
            recomputed[(order,) + key] = arms
        assert analysis["max_recorded_load1"] == max(campaign_load)
        measured_load.extend(campaign_load)
        with (analysis_path.parent / "summary.csv").open() as stream:
            exported_csv = list(csv.DictReader(stream))
        assert len(exported_csv) == len(expected_flat) == 198
        for actual, expected in zip(exported_csv, expected_flat):
            assert set(actual) == set(expected)
            for field, value in expected.items():
                if isinstance(value, str):
                    assert actual[field] == value
                elif field in ("n", "m", "seed"):
                    assert int(actual[field]) == value
                else:
                    equal_number(float(actual[field]), value, "csv_numeric")
        expected_growth = []
        for family, seed, arm in sorted({(key[0], key[2], arm) for key in campaign_values for arm in ARMS}):
            group = sorted((key for key in campaign_values if (key[0], key[2]) == (family, seed)), key=lambda k: k[1])
            for lower, upper in zip(group, group[1:]):
                lo, lo_arms = campaign_values[lower]
                hi, hi_arms = campaign_values[upper]
                expected_growth.append(dict(family=family, seed=seed, arm=arm, lower_n=lo["n"], upper_n=hi["n"],
                    input_growth=Fraction(hi["n"] + hi["m"], lo["n"] + lo["m"]),
                    cpu_growth=hi_arms[arm]["cpu_median"] / lo_arms[arm]["cpu_median"],
                    wall_growth=hi_arms[arm]["wall_median"] / lo_arms[arm]["wall_median"]))
        assert len(analysis["adjacent_growth"]) == len(expected_growth) == 162
        for actual, expected in zip(analysis["adjacent_growth"], expected_growth):
            assert set(actual) == set(expected)
            for field, value in expected.items():
                if field.endswith("growth"):
                    equal_number(actual[field], value, "growth_numeric")
                else:
                    assert actual[field] == value
        receipts[order] = dict(capture_sha256=sha(folder / "CAPTURE.json"),
                               analysis_sha256=sha(analysis_path), csv_sha256=sha(analysis_path.parent / "summary.csv"))
        summaries[order] = campaign_values

    full_screen = []
    ratio_ranges = []
    for family, n in sorted({(key[0], key[1]) for key in facts_by_key}):
        passed = all(outcome[(order, family, n, seed)] for order in ("forward", "reverse") for seed in SEEDS)
        full_screen.append(dict(family=family, n=n, passed=passed))
        for order in ("forward", "reverse"):
            values = [recomputed[(order, family, n, seed)] for seed in SEEDS]
            record = dict(family=family, n=n, campaign=order)
            for clock in CLOCKS:
                for name, arm, metric in (("narrow_to_baseline", "narrow", "ratio"),
                                          ("narrow_to_wide", "narrow", "ratio_to_wide"),
                                          ("wide_to_baseline", "wide_refactor", "ratio")):
                    ratios = [value[arm][clock + "_" + metric] for value in values]
                    record[clock + "_" + name] = [float(min(ratios)), float(max(ratios))]
            ratio_ranges.append(record)

    dispatch = []
    work_receipt = None
    if not args.native_only:
        folder = STUDY / "capture-work01"
        capture, cases = capture_rows(folder, "work", "forward", build)
        analysis_path = STUDY / "analysis-work01/analysis.json"
        analysis = read(analysis_path)
        assert analysis["status"] == "pass" and analysis["kind"] == "work"
        assert analysis["capture_sha256"] == sha(folder / "CAPTURE.json")
        assert analysis["base_revision"] == build["base_revision"] and analysis["order"] == "forward"
        assert len(analysis["cases"]) == 66
        for (facts, records), exported in zip(cases, analysis["cases"]):
            assert len(records) == 1 and records[0] == exported["work"] and facts == exported["facts"]
            work = records[0]
            assert work["type"] == "work" and work["equivalence"] == "pass"
            assert tuple(work["arms"]) == ARMS
            key = (facts["family"], facts["n"], facts["graph_seed"])
            assert {k: v for k, v in facts.items() if k != "reverse"} == facts_by_key[key]
            for field in WIDTH_FIELDS:
                assert len(work[field]) == 3 and all(type(v) is int and v >= 0 for v in work[field])
            assert all(work[field][0] == 0 for field in WIDTH_FIELDS)
            assert work["narrow_calls"][1] == work["converted_vertices"][1] == 0
            assert work["wide_calls"][1] == work["narrow_calls"][2] + work["wide_calls"][2]
            converted = work["converted_vertices"][2]
            fields = set(work) - {"type", "equivalence", "arms", "largest_narrow_first_components", *WIDTH_FIELDS}
            assert len(fields) == 65
            for field in sorted(fields):
                values = work[field]
                assert len(values) == 3 and all(type(v) is int and v >= 0 for v in values)
                assert values[1] == values[0]
                assert values[2] == values[0] + (converted if field in EXTRA_FIELDS else 0)
                checked["work_equivalences"] += 2
            assert converted <= work["kkt_vertices"][0] <= 2 * facts["n"]
            assert work["root_after_two_vertices"][0] <= facts["n"] // 4
            assert work["wide_calls"][1] <= work["kkt_calls"][0]
            largest = work["largest_narrow_first_components"]
            assert type(largest) is int and 0 <= largest <= 65536
            if work["narrow_calls"][2] == 0:
                assert converted == largest == 0
            else:
                assert largest >= 2 and converted > 0
            # Inference from the dispatch totals and the source's contraction
            # bound, not a separately recorded root-component measurement.
            # A narrow root has <=65536 first components, so after round two
            # every child has <=32768 vertices and all descendants fit uint16.
            root_dispatch = ("wide" if work["wide_calls"][2] > 0 else
                             "narrow" if work["narrow_calls"][2] > 0 else
                             "no_dispatch_first_round_terminal")
            dispatch.append(dict(family=key[0], n=key[1], seed=key[2],
                                 narrow_calls=work["narrow_calls"][2], wide_calls=work["wide_calls"][2],
                                 forced_wide_calls=work["wide_calls"][1], converted_vertices=converted,
                                 converted_per_root_vertex=float(Fraction(converted, facts["n"])),
                                 recursive_vertices=work["kkt_vertices"][0],
                                 largest_narrow_first_components=largest,
                                 root_dispatch_inferred=root_dispatch))
        work_receipt = dict(capture_sha256=sha(folder / "CAPTURE.json"), analysis_sha256=sha(analysis_path))

    result = dict(status="pass", stage="native-only" if args.native_only else "native-and-work",
                  checker_sha256=sha(Path(__file__)), build_receipt_sha256=sha(STUDY / "build01/BUILD.json"),
                  arithmetic_counts=checked, mirrored_inputs=66, native_cases=132, raw_native_calls=2772,
                  retained_warmups=396, measured_calls=2376, native_receipts=receipts,
                  predeclared_screen=full_screen,
                  ten_percent_screen_passes=[item for item in full_screen if item["passed"]],
                  ratio_ranges=ratio_ranges, work_cases=len(dispatch), work_receipt=work_receipt,
                  dispatch=dispatch, max_recorded_load1=max(measured_load), host_idle_certified=False,
                  scope="Independent exact-rational arithmetic, schedule, mirrored-input, raw-hash and recorded oracle/clock checks. Build/binary digests are checked for receipt consistency; absent native products are not rebuilt or rehashed. No hardware-event attribution or C++ refinement proof.")
    if dispatch:
        result["dispatch_ranges"] = []
        for family, n in sorted({(row["family"], row["n"]) for row in dispatch}):
            group = [row for row in dispatch if (row["family"], row["n"]) == (family, n)]
            assert sorted(row["seed"] for row in group) == list(SEEDS)
            record = dict(family=family, n=n,
                          root_dispatch_inferred=sorted({row["root_dispatch_inferred"] for row in group}))
            for field in ("narrow_calls", "wide_calls", "forced_wide_calls", "converted_vertices",
                          "converted_per_root_vertex", "largest_narrow_first_components"):
                record[field] = [min(row[field] for row in group), max(row[field] for row in group)]
            result["dispatch_ranges"].append(record)
        result["root_dispatch_inference"] = "Any wide call implies a wide root: a narrow root has at most 65536 first components, hence each recursive child has at most 32768 vertices after the second contraction; all descendants therefore fit. With no wide calls but some narrow calls the root is narrow. No calls means the helper returned before map dispatch. This classifies the root width without claiming an unrecorded exact root-component count."
        result["conversion_bound"] = dict(all_cases_pass=True,
            max_converted_per_root_vertex=max(row["converted_per_root_vertex"] for row in dispatch),
            reasoning="Conditional vertex-budget argument: each of two recursive children has at most n/4 vertices after two contractions and isolate removal. Summed vertex sizes per depth are at most n/2^depth; their total is at most 2n. Narrow conversions charge a subset of these vertex occurrences. The checker verifies converted_vertices <= recorded kkt_vertices <= 2n for every one of the 66 full-solver inputs; this does not formally refine the C++ recursion.")
    filename = "MAP_WIDTH_NATIVE_CHECKS.json" if args.native_only else "MAP_WIDTH_CHECKS.json"
    output = ROOT / "docs/output-refinement" / filename
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in ("status", "stage", "arithmetic_counts", "raw_native_calls",
                                                  "work_cases", "ten_percent_screen_passes")}))


if __name__ == "__main__":
    main()
