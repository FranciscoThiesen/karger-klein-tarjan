#!/usr/bin/env python3
"""Replay complete eight-solver captures without trimming or curve fitting.

Comparisons pair algorithms within a case, graph seed, solver seed, campaign and
repetition. Descriptive pooled summaries never replace the per-stratum results.
Exact rational values accompany floating-point display values.
"""

import argparse
from collections import defaultdict
import copy
from fractions import Fraction
import glob
import hashlib
import json
from pathlib import Path
import statistics
import sys


ALGORITHMS = ("kkt", "kruskal", "prim", "boruvka", "compacting_boruvka",
              "retained_packed", "retained_composed", "retained_fused")
BASELINES = ALGORITHMS[1:]
CASE_FIELDS = ("family", "n", "m", "density", "mode")
STRATUM_FIELDS = CASE_FIELDS + ("campaign", "graph_seed", "solver_seed")
CLOCKS = ("wall_ns", "cpu_ns")
IDENTITY_FIELDS = STRATUM_FIELDS + ("build_id", "config_id")
FLAGS = ("oracle", "input_unchanged", "clock_guard", "counter_guard")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rational(value):
    value = Fraction(value)
    return {"numerator": value.numerator, "denominator": value.denominator,
            "value": float(value)}


def distribution(values):
    values = [Fraction(value) for value in values]
    require(bool(values), "cannot summarize an empty collection")
    return {"count": len(values), "min": rational(min(values)),
            "median": rational(statistics.median(values)), "max": rational(max(values)),
            "values": [rational(value) for value in values]}


def ratio_distribution(values):
    result = distribution(values)
    result.update(kkt_faster=sum(value < 1 for value in values),
                  equal=sum(value == 1 for value in values),
                  kkt_slower=sum(value > 1 for value in values))
    return result


def fields(row, names):
    return {name: row[name] for name in names}


def key(row, names):
    return tuple(row[name] for name in names)


def coherent_metrics(rows):
    """Every ratio uses the same calls and complete sums, never medians."""
    require(bool(rows), "no calls for coherent metrics")
    nitems = rows[0]["n"] + rows[0]["m"]
    require(all(row["n"] + row["m"] == nitems for row in rows), "mixed item counts")
    sums = {clock: sum(row[clock] for row in rows) for clock in CLOCKS}
    values = {clock + "_per_item": Fraction(sums[clock], len(rows) * nitems)
              for clock in CLOCKS}
    has_counters = ["instructions" in row for row in rows]
    require(all(has_counters) or not any(has_counters), "partial counter coverage")
    if all(has_counters):
        sums.update({counter: sum(row[counter] for row in rows)
                     for counter in ("instructions", "cycles")})
        values.update(instructions_per_item=Fraction(sums["instructions"], len(rows) * nitems),
                      cycles_per_instruction=Fraction(sums["cycles"], sums["instructions"]),
                      cycles_per_item=Fraction(sums["cycles"], len(rows) * nitems),
                      cycles_per_cpu_ns=Fraction(sums["cycles"], sums["cpu_ns"]))
        reconstructed = (values["instructions_per_item"] * values["cycles_per_instruction"] /
                         values["cycles_per_cpu_ns"])
        require(reconstructed == values["cpu_ns_per_item"], "coherent factor identity failed")
        values["cpu_identity_residual"] = Fraction(0)
    return {"calls": len(rows), "N": nitems, "sums": sums,
            "metrics": {name: rational(value) for name, value in values.items()}}


def summarize(rows):
    """Input is validated normalized calls; warmups remain counted, never fitted."""
    timed = [row for row in rows if not row["warmup"]]
    require(bool(timed), "capture has no measured calls")
    groups = defaultdict(list)
    for row in timed:
        groups[key(row, STRATUM_FIELDS)].append(row)
    result = {"raw_calls": len(rows), "warmup_calls": len(rows) - len(timed),
              "timed_calls": len(timed), "rows_removed": 0, "rows_adjusted": 0,
              "strata": [], "paired_trials": [], "cases": []}
    pooled = defaultdict(lambda: defaultdict(list))
    case_strata = defaultdict(list)
    for group_key, group in sorted(groups.items()):
        identity = dict(zip(STRATUM_FIELDS, group_key))
        index = {}
        for row in group:
            row_key = (row["rep"], row["algorithm"])
            require(row_key not in index, f"duplicate timed pair member: {identity}, {row_key}")
            index[row_key] = row
        repetitions = sorted({row["rep"] for row in group})
        require(repetitions == list(range(len(repetitions))), f"noncontiguous repetitions: {identity}")
        require(set(index) == {(rep, algorithm) for rep in repetitions for algorithm in ALGORITHMS},
                f"incomplete eight-solver stratum: {identity}")
        stratum = {"key": identity, "repetitions": repetitions, "solvers": {}, "comparisons": {}}
        for algorithm in ALGORITHMS:
            calls = [index[rep, algorithm] for rep in repetitions]
            stratum["solvers"][algorithm] = {
                **{clock: distribution([row[clock] for row in calls]) for clock in CLOCKS},
                "coherent": coherent_metrics(calls)}
        ratios = {baseline: {clock: [] for clock in CLOCKS} for baseline in BASELINES}
        trial_wins = []
        for rep in repetitions:
            kkt = index[rep, "kkt"]
            trial = {**identity, "rep": rep, "ratios": {}}
            for baseline in BASELINES:
                comparison = index[rep, baseline]
                trial["ratios"][baseline] = {}
                for clock in CLOCKS:
                    ratio = Fraction(kkt[clock], comparison[clock])
                    ratios[baseline][clock].append(ratio)
                    pooled[(key(kkt, CASE_FIELDS), baseline)][clock].append(ratio)
                    trial["ratios"][baseline][clock] = rational(ratio)
            trial["faster_than_all"] = {
                clock: all(ratios[baseline][clock][-1] < 1 for baseline in BASELINES)
                for clock in CLOCKS}
            trial["faster_than_all_both_clocks"] = all(trial["faster_than_all"].values())
            trial_wins.append(trial["faster_than_all_both_clocks"])
            result["paired_trials"].append(trial)
        for baseline in BASELINES:
            stratum["comparisons"][baseline] = {
                clock: ratio_distribution(ratios[baseline][clock]) for clock in CLOCKS}
        stratum["all_baselines_paired_median_lead"] = all(
            statistics.median(ratios[baseline][clock]) < 1
            for baseline in BASELINES for clock in CLOCKS)
        stratum["all_baselines_at_least_10_percent"] = all(
            statistics.median(ratios[baseline][clock]) <= Fraction(9, 10)
            for baseline in BASELINES for clock in CLOCKS)
        stratum["individual_trials_faster_than_all_both_clocks"] = sum(trial_wins)
        result["strata"].append(stratum)
        case_strata[key(group[0], CASE_FIELDS)].append(stratum)
    for case_key, strata in sorted(case_strata.items()):
        case = {"key": dict(zip(CASE_FIELDS, case_key)), "strata": len(strata),
                "every_stratum_paired_median_lead": all(s["all_baselines_paired_median_lead"] for s in strata),
                "every_stratum_at_least_10_percent": all(s["all_baselines_at_least_10_percent"] for s in strata),
                "pooled_comparisons": {}}
        for baseline in BASELINES:
            case["pooled_comparisons"][baseline] = {
                clock: ratio_distribution(pooled[(case_key, baseline)][clock]) for clock in CLOCKS}
        result["cases"].append(case)
    return result


def integer(row, name, minimum=0):
    require(type(row.get(name)) is int and row[name] >= minimum,
            f"{name} must be an integer >= {minimum}")
    return row[name]


def nonempty_string(row, name):
    require(type(row.get(name)) is str and row[name], f"{name} must be a nonempty string")
    return row[name]


def phase(campaign):
    for value in ("discovery", "confirmation"):
        if campaign.startswith(value):
            return value
    raise ValueError(f"campaign must begin with discovery or confirmation: {campaign!r}")


def validate_identity(row):
    for name in ("family", "campaign", "build_id", "config_id"):
        nonempty_string(row, name)
    require(row["config_id"] == "current8-native-output-v1", "unsupported capture configuration")
    for name in ("n", "density"):
        integer(row, name, 1)
    for name in ("m", "graph_seed", "solver_seed"):
        integer(row, name)
    require(row.get("mode") in ("plain", "observed"), "unknown observation mode")
    phase(row["campaign"])


def validate_capture(records, source):
    """Reject a complete capture on any failed gate; never drop a failing row."""
    require(len(records) >= 2, f"{source}: incomplete capture")
    require(all(type(row) is dict for row in records), f"{source}: records must be objects")
    errors = [row.get("message", "unspecified") for row in records if row.get("type") == "error"]
    require(not errors, f"{source}: recorded failure: {errors}")
    require(records[-1].get("type") == "case_complete", f"{source}: missing final case_complete")
    completion = records[-1]
    validate_identity(completion)
    repetitions = integer(completion, "repetitions", len(ALGORITHMS))
    warmups = integer(completion, "warmups", 1)
    require(repetitions % len(ALGORITHMS) == 0, f"{source}: incomplete position rotation")
    algorithms = completion.get("algorithms")
    require((type(algorithms) is int and algorithms == len(ALGORITHMS)) or
            (type(algorithms) is list and len(algorithms) == len(ALGORITHMS) and
             all(type(algorithm) is str for algorithm in algorithms) and
             set(algorithms) == set(ALGORITHMS)), f"{source}: incorrect algorithm count/list")
    identity = fields(completion, IDENTITY_FIELDS)
    calls = records[:-1]
    expected_schedule = [(warmup, rep, order)
                         for warmup, count in ((True, warmups), (False, repetitions))
                         for rep in range(count) for order in range(len(ALGORITHMS))]
    require(len(calls) == len(expected_schedule), f"{source}: incomplete call matrix")
    fingerprints = None
    blocks = defaultdict(set)
    base_order = [row.get("algorithm") for row in calls[warmups * len(ALGORITHMS):
                                                       (warmups + 1) * len(ALGORITHMS)]]
    previous_wall_after = None
    for line, (row, scheduled) in enumerate(zip(calls, expected_schedule), 1):
        prefix = f"{source}:{line}"
        require(row.get("type") == "measurement", f"{prefix}: unexpected record type")
        validate_identity(row)
        require(fields(row, IDENTITY_FIELDS) == identity, f"{prefix}: case identity changed")
        require(type(row.get("warmup")) is bool, f"{prefix}: warmup must be boolean")
        integer(row, "rep")
        integer(row, "order")
        require((row["warmup"], row["rep"], row["order"]) == scheduled,
                f"{prefix}: warmup/repetition/order schedule mismatch")
        require(row.get("algorithm") in ALGORITHMS, f"{prefix}: unknown algorithm")
        require(row["algorithm"] == base_order[(row["order"] + row["rep"]) % len(ALGORITHMS)],
                f"{prefix}: algorithm rotation mismatch")
        block = blocks[row["warmup"], row["rep"]]
        require(row["algorithm"] not in block, f"{prefix}: duplicate algorithm in repetition")
        block.add(row["algorithm"])
        for flag in FLAGS:
            require(type(row.get(flag)) is bool and row[flag], f"{prefix}: {flag} did not pass")
        for clock in CLOCKS:
            integer(row, clock, 1)
        # Independently replay emitted clock arithmetic whenever snapshots are
        # present; current main.cpp emits all four clock pairs.
        clock_fields = [clock + "_" + endpoint + "_ns"
                        for clock in ("wall", "cpu", "continuous", "utc")
                        for endpoint in ("before", "after")]
        if any(name in row for name in clock_fields):
            for name in clock_fields:
                integer(row, name)
            for clock in ("wall", "cpu"):
                require(row[clock + "_after_ns"] - row[clock + "_before_ns"] == row[clock + "_ns"],
                        f"{prefix}: {clock} delta differs from raw timestamps")
            continuous = row["continuous_after_ns"] - row["continuous_before_ns"]
            require(continuous >= 0 and abs(continuous - row["wall_ns"]) < 10000000 + row["wall_ns"] // 100,
                    f"{prefix}: independently reconstructed continuous-clock guard failed")
            require(previous_wall_after is None or row["wall_before_ns"] >= previous_wall_after,
                    f"{prefix}: overlapping/reversed measurement intervals")
            previous_wall_after = row["wall_after_ns"]
        current_fingerprints = tuple(nonempty_string(row, name)
                                     for name in ("graph_fingerprint", "mst_fingerprint"))
        if fingerprints is None:
            fingerprints = current_fingerprints
        require(current_fingerprints == fingerprints, f"{prefix}: graph/MST fingerprints changed")
        if row["mode"] == "observed":
            for counter in ("instructions", "cycles"):
                integer(row, counter, 1)
            if "observation" in row:
                observation = row["observation"]
                require(type(observation) is dict and observation.get("validation") == "pass",
                        f"{prefix}: raw counter observation did not pass")
                require(all(type(observation.get(side)) is dict for side in ("before", "after")),
                        f"{prefix}: missing raw counter snapshots")
                for counter in ("instructions", "cycles"):
                    before = integer(observation.get("before", {}), counter)
                    after = integer(observation.get("after", {}), counter)
                    require(after - before == row[counter], f"{prefix}: {counter} delta differs from snapshots")
        else:
            require(all(row.get(counter) is None for counter in ("instructions", "cycles")),
                    f"{prefix}: plain capture unexpectedly contains counters")
        row["_source"] = {"path": str(source), "line": line}
        if row["mode"] == "plain":
            row.pop("instructions", None)
            row.pop("cycles", None)
    require(all(block == set(ALGORITHMS) for block in blocks.values()),
            f"{source}: incomplete solver block")
    for name, value in zip(("graph_fingerprint", "mst_fingerprint"), fingerprints):
        if name in completion:
            require(completion[name] == value, f"{source}: completion fingerprint differs")
    return calls, {"key": identity, "repetitions": repetitions, "warmups": warmups,
                   "graph_fingerprint": fingerprints[0], "mst_fingerprint": fingerprints[1],
                   "measured_calls": repetitions * len(ALGORITHMS),
                   "warmup_calls": warmups * len(ALGORITHMS)}


def resolve_inputs(patterns):
    paths = []
    for pattern in patterns:
        candidate = Path(pattern)
        if candidate.is_dir():
            matches = sorted(candidate.rglob("*.jsonl"))
        elif candidate.is_file():
            matches = [candidate]
        else:
            matches = [Path(match) for match in sorted(glob.glob(pattern, recursive=True))]
        require(bool(matches), f"no capture files match {pattern!r}")
        require(all(path.is_file() for path in matches), f"input pattern includes a directory: {pattern!r}")
        paths.extend(path.resolve() for path in matches)
    require(len(paths) == len(set(paths)), "input selectors repeat a capture path")
    return paths


def decode_record(value):
    def object_pairs(pairs):
        result = {}
        for name, item in pairs:
            require(name not in result, f"duplicate JSON key: {name}")
            result[name] = item
        return result

    def invalid_constant(value):
        raise ValueError(f"nonfinite JSON constant: {value}")

    return json.loads(value, object_pairs_hook=object_pairs, parse_constant=invalid_constant)


def load_inputs(paths):
    calls, captures = [], []
    identities = set()
    builds, configs, phases = set(), set(), set()
    graphs = {}
    for path in paths:
        content = path.read_bytes()
        require(bool(content) and content.endswith(b"\n"), f"{path}: incomplete final line")
        records = []
        for line, value in enumerate(content.decode("utf-8").splitlines(), 1):
            require(value.strip(), f"{path}:{line}: blank record")
            try:
                records.append(decode_record(value))
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line}: malformed JSON: {error.msg}") from error
        rows, capture = validate_capture(records, path)
        identity = key(capture["key"], IDENTITY_FIELDS)
        require(identity not in identities, f"{path}: duplicate captured stratum")
        identities.add(identity)
        builds.add(capture["key"]["build_id"])
        configs.add(capture["key"]["config_id"])
        phases.add(phase(capture["key"]["campaign"]))
        graph_key = key(capture["key"], ("family", "n", "m", "density", "graph_seed"))
        fingerprints = (capture["graph_fingerprint"], capture["mst_fingerprint"])
        require(graph_key not in graphs or graphs[graph_key] == fingerprints,
                f"{path}: graph or MST changed across campaigns/solver seeds/modes")
        graphs[graph_key] = fingerprints
        capture.update(path=str(path), sha256=hashlib.sha256(content).hexdigest(), bytes=len(content))
        captures.append(capture)
        calls.extend(rows)
    require(len(builds) == len(configs) == 1, "mixed build/config identities; analyze separately")
    require(len(phases) == 1, "discovery and confirmation must be analyzed separately")
    result = summarize(calls)
    result.update(schema="kkt_all_solver_frontier_analysis_v1", validation="pass",
                  algorithms=list(ALGORITHMS), baselines=list(BASELINES),
                  build_id=next(iter(builds)), config_id=next(iter(configs)),
                  study_phase=next(iter(phases)), inputs=captures,
                  analyzer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  scope=["Descriptive measured comparisons; no significance test or extrapolation.",
                         "No trimming: all accepted timed calls included; warmups retained and counted separately.",
                         "Plain and observed modes are separate cases; no observer-overhead subtraction.",
                         "Campaign labels alone do not certify held-out seeds or an idle machine.",
                         "Ratios are KKT/baseline within the same repetition; lower is better.",
                         "Ten-percent screen is descriptive and requires every seed/campaign stratum on both clocks."])
    return result


def decimal(value):
    return value["value"]


def markdown(result):
    text = ["# Current KKT against all seven controls", "",
            f"Phase: **{result['study_phase']}**. Build: `{result['build_id']}`. "
            f"{result['timed_calls']} timed calls and {result['warmup_calls']} retained warmups; no trimming.", "",
            "Ratios are medians of matched KKT/baseline ratios. Each bracket is the full observed "
            "range, not a confidence interval. A case-wide lead requires every graph-seed, "
            "solver-seed and campaign stratum to lead against every control on both clocks.", ""]
    for case in result["cases"]:
        identity = case["key"]
        text += [f"## {identity['family']} · n={identity['n']:,} · m={identity['m']:,} · "
                 f"density={identity['density']} · {identity['mode']}", "",
                 f"All-stratum lead: **{case['every_stratum_paired_median_lead']}**. "
                 f"All-stratum ≥10% lead: **{case['every_stratum_at_least_10_percent']}**. "
                 f"Strata: {case['strata']}.", "",
                 "| Control | Pooled wall ratio [range] | Pooled CPU ratio [range] |",
                 "|---|---:|---:|"]
        for baseline in BASELINES:
            rendered = []
            for clock in CLOCKS:
                stat = case["pooled_comparisons"][baseline][clock]
                rendered.append(f"{decimal(stat['median']):.4f} "
                                f"[{decimal(stat['min']):.4f}, {decimal(stat['max']):.4f}]")
            text.append(f"| {baseline} | {rendered[0]} | {rendered[1]} |")
        text += ["", "Per-stratum paired median ratios (wall / CPU):", "",
                 "| Campaign / graph seed / solver seed | " + " | ".join(BASELINES) + " |",
                 "|---|" + "---:|" * len(BASELINES)]
        for stratum in result["strata"]:
            if fields(stratum["key"], CASE_FIELDS) != identity:
                continue
            details = stratum["key"]
            label = f"{details['campaign']} / {details['graph_seed']} / {details['solver_seed']}"
            rendered = [" / ".join(f"{decimal(stratum['comparisons'][baseline][clock]['median']):.4f}"
                                    for clock in CLOCKS) for baseline in BASELINES]
            text.append("| " + " | ".join([label] + rendered) + " |")
        text.append("")
    text += ["## Scope", ""] + [f"- {note}" for note in result["scope"]] + [""]
    return "\n".join(text)


def self_test():
    identity = dict(family="synthetic", n=16, m=256, density=16, mode="plain",
                    campaign="discovery-test", graph_seed=101, solver_seed=202,
                    build_id="synthetic-build", config_id="current8-native-output-v1")
    records = []
    for warmup, repetitions in ((True, 1), (False, 8)):
        for rep in range(repetitions):
            for order in range(len(ALGORITHMS)):
                algorithm = ALGORITHMS[(order + rep) % len(ALGORITHMS)]
                elapsed = (100 + 10 * rep) * (1 if algorithm == "kkt" else 2)
                if warmup and algorithm == "kkt":
                    elapsed = 10**12
                records.append(dict(type="measurement", **identity, rep=rep, warmup=warmup,
                    order=order, algorithm=algorithm, wall_ns=elapsed, cpu_ns=2 * elapsed,
                    **{flag: True for flag in FLAGS}, graph_fingerprint="graph",
                    mst_fingerprint="mst", instructions=None, cycles=None))
    records.append(dict(type="case_complete", **identity, repetitions=8, warmups=1,
                        algorithms=len(ALGORITHMS)))
    calls, _ = validate_capture(copy.deepcopy(records), "synthetic")
    result = summarize(calls)
    require(result["timed_calls"] == 64 and result["warmup_calls"] == 8, "warmup accounting")
    require(result["cases"][0]["every_stratum_paired_median_lead"], "known all-control winner")
    checks = ["complete_matrix", "warmup_exclusion", "known_winner"]
    altered = copy.deepcopy(calls)
    for row in altered:
        if not row["warmup"] and row["algorithm"] in ("kkt", "kruskal"):
            row["wall_ns"] = ({"kkt": [100, 100, 100, 100, 10000, 10000, 10000, 10100],
                               "kruskal": [200, 200, 200, 200, 20000, 20000, 20000, 5000]}
                              [row["algorithm"]][row["rep"]])
    stat = summarize(altered)["strata"][0]["comparisons"]["kruskal"]["wall_ns"]
    require(stat["median"] == rational(Fraction(1, 2)), "paired median became ratio of medians")
    checks.append("paired_not_independent_medians")
    bad_stratum = [dict(row, campaign="discovery-second", wall_ns=101 if row["algorithm"] == "kkt" else 100,
                        cpu_ns=101 if row["algorithm"] == "kkt" else 100)
                   for row in calls if not row["warmup"] and row["rep"] == 0]
    case = summarize(calls + bad_stratum)["cases"][0]
    require(not case["every_stratum_paired_median_lead"] and
            case["pooled_comparisons"]["kruskal"]["wall_ns"]["median"]["value"] < 1,
            "pooled median hid a losing stratum")
    checks.append("losing_stratum_preserved")
    observed = copy.deepcopy(records)
    for row in observed:
        row["mode"] = "observed"
        if row["type"] == "measurement":
            row.update(instructions=1000 + row["rep"], cycles=3000 + 3 * row["rep"])
    observed_calls, _ = validate_capture(observed, "synthetic-observed")
    metrics = summarize(observed_calls)["strata"][0]["solvers"]["kkt"]["coherent"]["metrics"]
    require(metrics["cycles_per_instruction"] == rational(3) and
            metrics["cpu_identity_residual"] == rational(0), "coherent counter identity")
    require(len(summarize(calls + observed_calls)["cases"]) == 2, "observer modes were pooled")
    checks += ["coherent_counters", "observer_modes_separate"]
    mutations = {
        "failed_oracle": lambda rows: rows[0].update(oracle=False),
        "failed_clock": lambda rows: rows[0].update(clock_guard=False),
        "failed_counter": lambda rows: rows[0].update(counter_guard=False),
        "input_changed": lambda rows: rows[0].update(input_unchanged=False),
        "duplicate_solver": lambda rows: rows[1].update(algorithm=rows[0]["algorithm"]),
        "missing_call": lambda rows: rows.pop(0),
        "missing_completion": lambda rows: rows.pop(),
        "fingerprint_changed": lambda rows: rows[0].update(graph_fingerprint="changed"),
        "case_changed": lambda rows: rows[0].update(m=257),
        "zero_clock": lambda rows: rows[0].update(cpu_ns=0),
        "wrong_schedule": lambda rows: rows[0].update(order=1),
        "bool_as_rep": lambda rows: rows[0].update(rep=False),
        "plain_with_counters": lambda rows: rows[0].update(instructions=1000),
        "wrong_completion_count": lambda rows: rows[-1].update(repetitions=4),
        "failure_record": lambda rows: rows.insert(0, dict(type="error", message="intentional")),
    }
    for name, mutate in mutations.items():
        changed = copy.deepcopy(records)
        mutate(changed)
        try:
            validate_capture(changed, name)
        except ValueError:
            checks.append("reject_" + name)
        else:
            raise ValueError(f"self-test failed to reject {name}")
    for value in ('{"x": 1, "x": 2}', '{"x": NaN}'):
        try:
            decode_record(value)
        except ValueError:
            checks.append("reject_invalid_json")
        else:
            raise ValueError("self-test accepted invalid JSON")
    clocked = copy.deepcopy(records)
    cursor = 1000000
    for row in clocked[:-1]:
        row.update(wall_before_ns=cursor, wall_after_ns=cursor + row["wall_ns"],
                   cpu_before_ns=cursor, cpu_after_ns=cursor + row["cpu_ns"],
                   continuous_before_ns=cursor, continuous_after_ns=cursor + row["wall_ns"],
                   utc_before_ns=cursor, utc_after_ns=cursor + row["wall_ns"])
        cursor = row["wall_after_ns"] + 1000
    validate_capture(copy.deepcopy(clocked), "synthetic-clocked")
    checks.append("raw_clock_reconstruction")
    for name, mutate in {
        "wrong_raw_delta": lambda rows: rows[0].update(cpu_after_ns=rows[0]["cpu_after_ns"] + 1),
        "continuous_gap": lambda rows: rows[0].update(continuous_after_ns=rows[0]["continuous_after_ns"] + 10**15),
        "unbalanced_rotation": lambda rows: (rows[16].update(algorithm=records[17]["algorithm"]),
                                               rows[17].update(algorithm=records[16]["algorithm"])),
    }.items():
        changed = copy.deepcopy(clocked)
        mutate(changed)
        try:
            validate_capture(changed, name)
        except ValueError:
            checks.append("reject_" + name)
        else:
            raise ValueError(f"self-test failed to reject {name}")
    return {"validation": "pass", "checks": len(checks), "names": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="*", help="JSONL files, directories, or quoted glob patterns")
    parser.add_argument("--output", type=Path, help="new output directory or .json path")
    parser.add_argument("--force", action="store_true", help="replace derived analysis files only")
    parser.add_argument("--self-test", action="store_true", help="run synthetic analysis and rejection checks only")
    args = parser.parse_args()
    if args.self_test:
        require(not args.inputs and args.output is None, "--self-test does not accept captures/output")
        print(json.dumps(self_test()))
        return
    require(args.inputs and args.output is not None, "inputs and --output are required")
    paths = resolve_inputs(args.inputs)
    result = load_inputs(paths)
    if args.output.suffix == ".json":
        json_path, markdown_path = args.output, args.output.with_suffix(".md")
    else:
        json_path, markdown_path = args.output / "analysis.json", args.output / "SUMMARY.md"
    for path in (json_path, markdown_path):
        require(path.resolve() not in paths, "output would overwrite raw capture")
        require(args.force or not path.exists(), f"output already exists: {path}; use --force")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    markdown_path.write_text(markdown(result))
    print(json.dumps({"validation": "pass", "timed_calls": result["timed_calls"],
                      "warmup_calls": result["warmup_calls"], "cases": len(result["cases"]),
                      "all_stratum_leads": sum(case["every_stratum_paired_median_lead"]
                                               for case in result["cases"]),
                      "json": str(json_path), "markdown": str(markdown_path)}))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        print(f"analysis rejected: {error}", file=sys.stderr)
        sys.exit(1)
