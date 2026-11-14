#!/usr/bin/env python3
"""Independent arithmetic and protocol replay for locality-regime controls.

Only standard-library modules are imported. Raw capture/build receipts are the
authority; no analysis module or native executable is needed for replay.
"""
import argparse
import csv
import copy
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = ("local_grid", "permuted_grid", "tiled_forest256", "permuted_tiled_forest256")
SIZES = (16384, 65536, 262144, 1048576)
SEEDS = (19000013, 19000043)
MACROS = ("KKT_EXPERIMENT_RETAIN_PARALLEL", "KKT_EXPERIMENT_PACKED_MINIMUM",
          "KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP", "KKT_EXPERIMENT_EIGHTH_SAMPLING",
          "KKT_EXPERIMENT_COMPRESSED_QUERIES", "KKT_EXPERIMENT_DEPTH_QUERIES",
          "KKT_EXPERIMENT_PREFIX_LABEL_DEPTH", "KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS")
COUNTERS = ("user_time_mach", "system_time_mach", "instructions", "cycles",
            "user_ptime_mach", "system_ptime_mach", "pinstructions", "pcycles")
BASE = "5e0f009166cddae3f6bbecfc43c71ac0c6850725"
PROXY_FIELDS = frozenset("""contraction_vertex_visits contraction_edge_visits contraction_arc_visits
isolation_vertex_visits isolation_edge_visits sampling_edge_visits kkt_edge_visits
verifier_vertex_visits verifier_edge_visits verifier_arc_visits fbt_vertex_visits
fbt_edge_visits fbt_arc_visits path_init_vertices path_visit_vertices path_query_visits
path_binary_search_steps median_entries lca_queries lca_euler_entries lca_log_entries
lca_block_scan_visits lca_sparse_cells lca_micro_cells initialized_slots edge_materializations
hash_lookup_calls hash_insert_items""".split())


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return loads(Path(path).read_text())


def loads(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON key: " + key)
            result[key] = value
        return result

    def finite(value):
        result = float(value)
        require(math.isfinite(result), "nonfinite JSON number")
        return result

    def invalid_constant(value):
        raise ValueError("nonfinite JSON literal: " + value)

    return json.loads(text, object_pairs_hook=unique, parse_float=finite,
                      parse_constant=invalid_constant)


def integer(value, name, minimum=0):
    require(type(value) is int and minimum <= value <= (1 << 64) - 1,
            f"invalid uint64 {name}: {value!r}")
    return value


def fraction_json(value):
    if isinstance(value, Fraction):
        return float(value)
    raise TypeError(type(value).__name__)


def same_number(actual, expected, label):
    require(type(actual) in (int, float) and math.isfinite(actual), f"nonfinite {label}")
    require(actual == float(expected),
            f"numeric mismatch {label}: {actual!r} != {float(expected)!r}")


def snapshot(snapshot):
    require(type(snapshot["result"]) is type(snapshot["errno"]) is int and
            snapshot["result"] == 0 and snapshot["errno"] == 0,
            "V6 system call failed")
    require(snapshot["clock_ok"] is True, "V6 snapshot clock failed")
    require(integer(snapshot["proc_start_abstime"], "process start", 1) > 0 and
            integer(snapshot["proc_exit_abstime"], "process exit") == 0, "V6 process lifecycle mismatch")
    require(type(snapshot["uuid_hex"]) is str and len(snapshot["uuid_hex"]) == 32 and
            all(c in "0123456789abcdef" for c in snapshot["uuid_hex"]), "invalid process UUID")
    before = integer(snapshot["before_ns"], "snapshot before", 1)
    after = integer(snapshot["after_ns"], "snapshot after", 1)
    require(before <= after, "V6 snapshot clock moved backwards")
    values = [integer(snapshot[field], field) for field in COUNTERS]
    require(all(values[i + 4] <= values[i] for i in range(4)),
            "V6 absolute P subset exceeds total")
    return values


def counter_pair(before, after):
    a, b = snapshot(before), snapshot(after)
    require(before["proc_start_abstime"] == after["proc_start_abstime"] and
            before["uuid_hex"] == after["uuid_hex"], "V6 process identity changed")
    require(before["after_ns"] <= after["before_ns"], "V6 observation order invalid")
    delta = [y - x for x, y in zip(a, b)]
    require(all(x >= 0 for x in delta), "V6 counters moved backwards")
    require(all(delta[i + 4] <= delta[i] for i in range(4)),
            "V6 incremental P subset exceeds total")
    return dict(zip(COUNTERS, delta))


def normalized(sums, nitems, calls):
    """Derive every accounting factor from the same sums, never medians."""
    require(nitems > 0 and calls > 0, "invalid normalization denominator")
    instruction = sums["instructions"]
    cycle = sums["cycles"]
    cpu = sums["cpu_ns"]
    wall = sums["wall_ns"]
    require(min(instruction, cycle, cpu, wall) > 0, "empty observed sums")
    count = nitems * calls
    result = dict(instructions_per_item=Fraction(instruction, count),
                  cycles_per_instruction=Fraction(cycle, instruction),
                  cycles_per_item=Fraction(cycle, count),
                  cpu_ns_per_item=Fraction(cpu, count),
                  wall_ns_per_item=Fraction(wall, count),
                  cycles_per_cpu_ns=Fraction(cycle, cpu))
    require(result["cycles_per_item"] == result["instructions_per_item"] *
            result["cycles_per_instruction"], "cycle identity failed")
    require(result["cpu_ns_per_item"] == result["instructions_per_item"] *
            result["cycles_per_instruction"] / result["cycles_per_cpu_ns"],
            "CPU identity failed")
    return result


def growth(low, high):
    result = {key: high[key] / low[key] for key in low}
    require(result["cycles_per_item"] == result["instructions_per_item"] *
            result["cycles_per_instruction"], "growth cycle identity failed")
    reconstructed = result["instructions_per_item"] * result["cycles_per_instruction"] / result["cycles_per_cpu_ns"]
    require(result["cpu_ns_per_item"] == reconstructed, "growth CPU identity failed")
    result["cpu_growth_reconstructed"] = reconstructed
    result["cpu_growth_identity_residual"] = Fraction(0)
    return result


def intervals(row):
    require(row["clock_guard"] == "pass", "recorded clock guard failed")
    for clock in ("cpu", "wall", "continuous"):
        start = integer(row[clock + "_before_ns"], clock + " start", 1)
        end = integer(row[clock + "_after_ns"], clock + " end", 1)
        require(end >= start and integer(row[clock + "_ns"], clock + " elapsed") == end - start,
                f"{clock} elapsed value differs from endpoints")
    require(abs(row["continuous_ns"] - row["wall_ns"]) <
            10000000 + row["wall_ns"] // 100, "sleep/clock gate failed")
    if row["type"] != "noop":
        require(row["cpu_ns"] > 0 and row["wall_ns"] > 0,
                "zero substantive clock interval")


def observation(row, pid, previous):
    intervals(row)
    observed = row["observation"]
    require(observed["schema"] == "kkt_prefix_rusage_observation_v1" and
            type(observed["flavor"]) is int and observed["flavor"] == 6 and observed["validation"] == "pass",
            "invalid V6 observation schema or status")
    require(observed["pid"] == pid and pid > 1, "V6 PID mismatch")
    require(type(observed["timebase_result"]) is int and observed["timebase_result"] == 0,
            "Mach timebase call failed")
    numer = integer(observed["timebase_numer"], "timebase numerator", 1)
    denom = integer(observed["timebase_denom"], "timebase denominator", 1)
    require(numer <= (1 << 32) - 1 and denom <= (1 << 32) - 1, "Mach timebase exceeds uint32")
    before, after = observed["before"], observed["after"]
    delta = counter_pair(before, after)
    if row["type"] != "noop":
        require(delta["instructions"] > 0 and delta["cycles"] > 0,
                "empty measured counter interval")
    require(before["after_ns"] <= row["wall_before_ns"] and
            row["wall_after_ns"] <= after["before_ns"],
            "V6 counter snapshots do not bracket solver wall timer")
    if previous is not None:
        counter_pair(previous, before)
    delta["counter_cpu_ns"] = Fraction(
        (delta["user_time_mach"] + delta["system_time_mach"]) * numer, denom)
    delta["counter_pcpu_ns"] = Fraction(
        (delta["user_ptime_mach"] + delta["system_ptime_mach"]) * numer, denom)
    delta["counter_kernel_ns"] = Fraction(delta["system_time_mach"] * numer, denom)
    return delta, after


def native_rows(facts, rows, order):
    require(len(rows) == 16, "native child must retain 14 calls and two no-ops")
    require(rows[0]["type"] == rows[-1]["type"] == "noop" and
            rows[0]["position"] == "before" and rows[-1]["position"] == "after",
            "missing bracketing no-op observations")
    calls = rows[1:-1]
    nitems = facts["N"]
    previous = None
    summed = {mode: dict(cpu_ns=0, wall_ns=0, continuous_ns=0) for mode in ("observed", "plain")}
    observations, noops, loads = [], [], []
    previous_row, scale = None, None
    for offset, row in enumerate(rows):
        intervals(row)
        require(row["pid"] == facts["pid"], "call PID differs from case")
        if previous_row is not None:
            require(all(previous_row[clock + "_after_ns"] <= row[clock + "_before_ns"]
                        for clock in ("cpu", "wall", "continuous")),
                    "inner clock intervals moved backwards between calls")
        previous_row = row
        if row["type"] == "noop":
            require(row["mode"] == "observed", "no-op not observed")
        else:
            index = offset - 1
            round_ = index // 2 - 1
            mode_order = ("observed", "plain") if round_ < 0 or round_ % 2 == 0 else ("plain", "observed")
            if order == "reverse":
                mode_order = mode_order[::-1]
            require(row["type"] == "call" and row["call"] == index and
                    row["round"] == round_ and row["warmup"] is (round_ == -1) and
                    row["mode"] == mode_order[index % 2], "call schedule mismatch")
            require(row["oracle"] == "pass" and row["input_unchanged"] is True,
                    "oracle/input integrity gate failed")
            require(row["selected"] == facts["selected"] and
                    row["output_fingerprint"] == facts["output_fingerprint"],
                    "returned forest differs from oracle")
        if "load1" in row:
            require(type(row["load1"]) in (int, float) and math.isfinite(row["load1"]) and
                    row["load1"] >= 0, "invalid load value")
            loads.append(row["load1"])
        if row["mode"] == "observed":
            current_scale = (row["observation"]["timebase_numer"], row["observation"]["timebase_denom"])
            require(scale is None or current_scale == scale, "timebase changed within child")
            scale = current_scale
            delta, previous = observation(row, facts["pid"], previous)
            if row["type"] == "noop":
                noops.append(dict(position=row["position"], delta=delta,
                                  cpu_ns=row["cpu_ns"], wall_ns=row["wall_ns"]))
            elif not row["warmup"]:
                observations.append(delta)
                for key, value in delta.items():
                    summed["observed"][key] = summed["observed"].get(key, 0) + value
        else:
            require(row["mode"] == "plain" and row["observation"] is None,
                    "plain call unexpectedly contains V6 observation")
        if row["type"] == "call" and not row["warmup"]:
            for key in ("cpu_ns", "wall_ns", "continuous_ns"):
                summed[row["mode"]][key] += row[key]
    require(len(observations) == 6, "wrong number of observed measurements")
    for mode in ("observed", "plain"):
        require(sum(c["mode"] == mode and not c["warmup"] for c in calls) == 6,
                "wrong measured-mode multiplicity")
    factors = normalized(summed["observed"], nitems, 6)
    totals = summed["observed"]
    require(totals["counter_cpu_ns"] > 0, "zero counter CPU denominator")
    shares = dict(p_instruction_share=Fraction(totals["pinstructions"], totals["instructions"]),
                  p_cycle_share=Fraction(totals["pcycles"], totals["cycles"]),
                  p_counter_cpu_share=totals["counter_pcpu_ns"] / totals["counter_cpu_ns"],
                  kernel_counter_cpu_share=totals["counter_kernel_ns"] / totals["counter_cpu_ns"])
    observer = {clock + "_observed_to_plain": Fraction(summed["observed"][clock + "_ns"],
                summed["plain"][clock + "_ns"]) for clock in ("cpu", "wall")}
    plain = {clock + "_ns_per_item": Fraction(summed["plain"][clock + "_ns"], 6 * nitems)
             for clock in ("cpu", "wall")}
    return dict(sums=summed, factors=factors, shares=shares, observer=observer,
                plain=plain, noops=noops, load1=loads)


def expected_edges(family, n):
    require(family in FAMILIES, "unknown declared family")
    if family.endswith("grid"):
        side = math.isqrt(n)
        require(side * side == n, "grid dimensions must be square")
        return 2 * side * (side - 1)
    require(n % 256 == 0, "tile count must be integral")
    return 8 * n


def expected_components(family, n):
    expected_edges(family, n)
    return 1 if family.endswith("grid") else n // 256


def matrix(order):
    cases = [(family, n, seed) for family in FAMILIES for n in SIZES for seed in SEEDS]
    random.Random(20261113).shuffle(cases)
    return cases[::-1] if order == "reverse" else cases


def case_facts(facts, intended, order):
    family, n, seed = intended
    require(facts["type"] == "case" and
            (facts["family"], facts["n"], facts["graph_seed"]) == intended,
            "case identity/order mismatch")
    require(facts["m"] == expected_edges(family, n) and facts["N"] == n + expected_edges(family, n), "input volume mismatch")
    require(facts["solver_seed"] == 42 and facts["result_contract"] == "vector" and
            facts["reverse"] is (order == "reverse"), "case configuration mismatch")
    require(facts["selected"] == n - expected_components(family, n), "fixture returned wrong forest size")
    integer(facts["fingerprint"], "input fingerprint")
    integer(facts["output_fingerprint"], "output fingerprint")
    integer(facts["pid"], "child PID", 2)
    require(integer(facts["components"], "components", 1) == expected_components(family, n),
            "component count differs from declared construction")
    require(integer(facts["tile_vertices"], "tile size") == (0 if family.endswith("grid") else 256),
            "tile-size metadata differs")
    integer(facts["canonical_fingerprint"], "canonical weighted graph fingerprint")
    integer(facts["sorted_output_fingerprint"], "sorted forest fingerprint")
    if family in ("local_grid", "tiled_forest256"):
        require(facts["canonical_fingerprint"] == facts["fingerprint"],
                "local layout differs from canonical graph")


def work_rows(facts, rows, source):
    require(len(rows) == 1 and rows[0]["type"] == "work", "wrong work record count")
    row = rows[0]
    require(row["oracle"] == "pass" and row["input_unchanged"] is True,
            "work correctness gate failed")
    require(row["output_fingerprint"] == facts["output_fingerprint"], "work output differs")
    fields = row["fields"]
    registry = re.findall(r'\{"([a-z_]+)",\s*&kkt_work::WorkStats::[a-z_]+,\s*(true|false)\}',
                          (source / "benchmark/work_metrics.hpp").read_text())
    require(len(registry) == 65 and len(set(name for name, _ in registry)) == 65,
            "unexpected source work registry")
    require(set(fields) == {name for name, _ in registry}, "work field schema differs")
    require(PROXY_FIELDS == {name for name, flag in registry if flag == "true"},
            "work proxy semantics changed")
    for name, value in fields.items():
        integer(value, name)
    proxy = sum(fields[name] for name in PROXY_FIELDS)
    require(row["work_proxy"] == proxy, "logical work proxy sum mismatch")
    require(fields["current_depth"] == 0, "recursive depth did not unwind")
    require(facts["n"] <= fields["kkt_vertices"] <= 2 * facts["n"],
            "recursive vertex budget exceeded")
    require(fields["verifier_edges"] >= fields["filtered_edges"], "negative heavy-removal count")
    require(fields["kkt_edges"] >= facts["m"] and fields["kkt_calls"] > 0,
            "root work missing")
    require(fields["root_after_two_vertices"] <= facts["n"] // 4,
            "two-contraction vertex bound failed")
    return dict(fields=fields, work_proxy=proxy,
                work_proxy_per_item=Fraction(proxy, facts["N"]),
                recursive_edges_per_input_edge=Fraction(fields["kkt_edges"], facts["m"]),
                recursive_vertices_per_input_vertex=Fraction(fields["kkt_vertices"], facts["n"]))


def safe_relative(root, relative):
    path = Path(relative)
    require(not path.is_absolute() and ".." not in path.parts, f"nonportable path: {relative}")
    return root / path


def build_receipt(study):
    folder = study / "build01"
    path = folder / "BUILD.json"
    build = read(path)
    require(build["schema"] == "kkt_unit_cost_regimes_build_v1" and
            build["status"] == "pass" and build["base_revision"] == BASE,
            "build revision/status mismatch")
    require(tuple(build["macros"]) == MACROS, "selected macros differ")
    source = safe_relative(folder, build["source_relative"])
    require(source.is_dir(), "portable frozen sources missing")
    for relative, expected in build["source_sha256"].items():
        require(digest(safe_relative(source, relative)) == expected,
                f"source digest differs: {relative}")
        if relative.endswith((".hpp", ".cpp")):
            text = safe_relative(source, relative).read_text()
            for include in re.findall(r'^\s*#\s*include\s*"([^"]+)"', text, re.MULTILINE):
                dependency = (source / relative).parent / include
                require(dependency.resolve().is_relative_to(source.resolve()) and
                        str(dependency.resolve().relative_to(source.resolve())) in build["source_sha256"],
                        "quoted include not bound in source closure")
    for kind in ("native", "work", "sanitizer"):
        record = build["builds"][kind]
        require(record["last_build_exit"] == record["link_exit"] == 0,
                f"{kind} build/correctness failed")
        require("arm64" in record["binary_format"], f"{kind} binary not native arm64")
        require(len(record["binary_sha256"]) == 64 and bool(record["compiler"]),
                f"{kind} compiler/binary provenance missing")
        require(record["commands"], f"{kind} compile commands missing")
        for command in record["commands"]:
            require("-UNDEBUG" in command and "-DNDEBUG" not in command and "-arm64" in command,
                    "assertions/native architecture command mismatch")
            require(all("-D" + name in command for name in MACROS), "compile macro missing")
            expected_defines = {"-D" + name for name in MACROS}
            if kind == "work":
                expected_defines.add("-DKKT_ENABLE_WORK_STATS")
            require({flag for flag in command if flag.startswith("-D")} == expected_defines,
                    "unexpected compile-time policy")
            require(not any("KKT_ENABLE_PHASE_STATS" in part or "KKT_SCALING_ALLOCATIONS" in part
                            for part in command), "unplanned phase/allocation hook")
            if kind == "native":
                require(not any("KKT_ENABLE_WORK_STATS" in part for part in command),
                        "native binary contains work instrumentation")
        expected_names = ["self-test"] + (["capability"] if kind == "native" else []) + ["envelope-forward", "envelope-reverse"]
        require([r["name"] for r in record["validation"]] == expected_names, "build validations incomplete")
        for validation in record["validation"]:
            require(validation["exit_code"] == 0, "build validation child failed")
            stdout = safe_relative(folder, validation["stdout"])
            stderr = safe_relative(folder, validation["stderr"])
            require(digest(stdout) == validation["stdout_sha256"] and
                    digest(stderr) == validation["stderr_sha256"], "build validation digest mismatch")
            rows = [loads(line) for line in stdout.read_text().splitlines()]
            label = validation["name"]
            if label == "self-test":
                require(rows == [dict(type="self_test", status="pass", fixtures=59, solves=354, pair_checks=8)],
                        "self-test coverage/status changed")
                continue
            require(rows[0]["pid"] == validation["pid"], "build validation PID mismatch")
            if label == "capability":
                check_capability(rows)
            else:
                order = label.removeprefix("envelope-")
                family, seed = ("local_grid", SEEDS[0]) if order == "forward" else ("permuted_tiled_forest256", SEEDS[1])
                case_facts(rows[0], (family, 1024, seed), order)
                if kind == "work":
                    require(rows[-1] == dict(type="complete", status="pass", calls=1, noops=0),
                            "work envelope incomplete")
                    work_rows(rows[0], rows[1:-1], source)
                else:
                    require(rows[-1] == dict(type="complete", status="pass", calls=14, noops=2),
                            "native/sanitizer envelope incomplete")
                    native_rows(rows[0], rows[1:-1], order)
    return build, source, path


def check_capability(rows):
    require(len(rows) == 40 and rows[0]["type"] == "capability" and
            rows[-1] == dict(type="complete", status="pass", noops=32, loops=6),
            "capability matrix incomplete")
    pid = integer(rows[0]["pid"], "capability PID", 2)
    expected = {}
    x = integer(rows[0]["seed"], "probe seed")
    mask = (1 << 64) - 1
    for i in range(2000000):
        x ^= x >> 12
        x ^= (x << 25) & mask
        x ^= x >> 27
        x = (x * 2685821657736338717) & mask
        if i in (999999, 1999999):
            expected[i + 1] = x
    previous = None
    for index, row in enumerate(rows[1:-1]):
        require(row["pid"] == pid, "capability call PID changed")
        if index < 32:
            require(row["type"] == "noop" and row["position"] == "capability" and
                    row["index"] == index, "capability no-op schedule mismatch")
        else:
            loop = index - 32
            iterations = 1000000 * (1 + loop % 2)
            require(row["type"] == "probe_loop" and row["index"] == loop and
                    row["iterations"] == iterations and
                    row["checksum"] == row["expected_checksum"] == expected[iterations],
                    "capability computation/checksum mismatch")
        _, previous = observation(row, pid, previous)


def capture(study, name, kind, order, build, source, build_path):
    folder = study / name
    path = folder / "CAPTURE.json"
    receipt = read(path)
    require(receipt["schema"] == "kkt_unit_cost_regimes_capture_v1" and
            receipt["status"] == "pass" and receipt["kind"] == kind and receipt["order"] == order,
            f"capture status/config mismatch: {name}")
    require(receipt["base_revision"] == BASE and receipt["build_sha256"] == digest(build_path),
            "capture build binding mismatch")
    require(receipt["binary_sha256"] == build["builds"][kind]["binary_sha256"] and
            receipt["source_sha256"] == build["source_sha256"], "capture source/binary mismatch")
    require(receipt["shuffle_seed"] == 20261113 and
            (folder / receipt["build"]).resolve() == build_path.resolve(),
            "capture build location/schedule binding mismatch")
    require(len(receipt["cases"]) == 32, "capture matrix incomplete")
    require(len(list(folder.glob("*.stdout.jsonl"))) == 32 and
            len(list(folder.glob("*.stderr.txt"))) == 32, "extra or missing child records")
    result = []
    for ordinal, (record, intended) in enumerate(zip(receipt["cases"], matrix(order))):
        family, n, seed = intended
        basename = f"{ordinal:02d}-{family}-{n}-{seed}"
        require(record["name"] == basename and
                (record["family"], record["n"], record["graph_seed"]) == intended,
                "manifest case schedule mismatch")
        require(record["status"] == "pass" and record["exit_code"] == 0 and
                record["elapsed_ns"] > 0, "child failure retained in purported pass capture")
        require(record["command"][1:] == [family, str(n), str(seed), "42", order],
                "child command differs from protocol")
        raw = folder / (basename + ".stdout.jsonl")
        stderr = folder / (basename + ".stderr.txt")
        require(record["stdout"] == raw.name and record["stderr"] == stderr.name and
                record["solver_seed"] == 42, "manifest raw paths/seed mismatch")
        require(digest(raw) == record["stdout_sha256"] and digest(stderr) == record["stderr_sha256"],
                "child output digest mismatch")
        rows = [loads(line) for line in raw.read_text().splitlines()]
        facts = rows[0]
        case_facts(facts, intended, order)
        require(record["pid"] == facts["pid"], "manifest PID differs from child")
        expected_complete = dict(type="complete", status="pass", calls=14, noops=2) if kind == "native" else dict(type="complete", status="pass", calls=1, noops=0)
        require(rows[-1] == expected_complete, "child did not complete declared calls")
        computed = native_rows(facts, rows[1:-1], order) if kind == "native" else work_rows(facts, rows[1:-1], source)
        result.append(dict(facts=facts, computed=computed, raw_sha256=digest(raw), raw=raw.name))
    return receipt, result


def exact(value):
    """Export integer numerators/denominators, retaining exact identities."""
    if isinstance(value, Fraction):
        return dict(numerator=value.numerator, denominator=value.denominator)
    if isinstance(value, dict):
        return {k: exact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [exact(v) for v in value]
    return value


def all_growth(cases):
    indexed = {(c["facts"]["family"], c["facts"]["n"], c["facts"]["graph_seed"]): c for c in cases}
    result = []
    for family in sorted(FAMILIES):
        for seed in SEEDS:
            for low, high in list(zip(SIZES, SIZES[1:])) + [(SIZES[0], SIZES[-1])]:
                a, b = indexed[(family, low, seed)], indexed[(family, high, seed)]
                values = growth(a["computed"]["factors"], b["computed"]["factors"])
                result.append(dict(family=family, graph_seed=seed, low_n=low, high_n=high,
                                   kind="endpoint" if low == SIZES[0] and high == SIZES[-1] else "adjacent",
                                   factors=values))
    return result


def regime_diagnostics(replay):
    """Recompute predeclared full-range screens directly from raw reductions."""
    thresholds = {"instructions_per_item": Fraction(21, 20),
                  "cycles_per_instruction": Fraction(11, 10),
                  "cpu_ns_per_item": Fraction(23, 20)}
    result = dict(flatness_thresholds=thresholds, flatness_curves=[],
                  activity=[], family_screen=[], twins=[])
    pairs = (("grid", "local_grid", "permuted_grid"),
             ("tiled_forest256", "tiled_forest256", "permuted_tiled_forest256"))
    for order in ("forward", "reverse"):
        cases = replay["native"][order]["cases"]
        indexed = {(r["facts"]["family"], r["facts"]["n"], r["facts"]["graph_seed"]): r
                   for r in cases}
        require(len(indexed) == 32, "diagnostic input matrix incomplete")
        for family in sorted(FAMILIES):
            for seed in SEEDS:
                values = [indexed[(family, n, seed)]["computed"]["factors"] for n in SIZES]
                spreads = {key: max(row[key] for row in values) / min(row[key] for row in values)
                           for key in thresholds}
                result["flatness_curves"].append(dict(family=family, graph_seed=seed, order=order,
                    spreads=spreads, passed=all(spreads[key] <= thresholds[key] for key in thresholds)))
        for _, local, permuted in pairs:
            for n in SIZES:
                for seed in SEEDS:
                    a, b = (indexed[(family, n, seed)]["facts"] for family in (local, permuted))
                    for field in ("n", "m", "N", "graph_seed", "solver_seed", "selected", "components",
                                  "tile_vertices", "canonical_fingerprint", "sorted_output_fingerprint"):
                        require(a[field] == b[field], "native layout twin mismatch: " + field)
    work = replay["work"]
    if work is not None:
        for case in work["cases"]:
            facts, fields = case["facts"], case["computed"]["fields"]
            fractions = dict(sampling_per_m=Fraction(fields["sampling_edge_visits"], facts["m"]),
                             verifier_per_m=Fraction(fields["verifier_edges"], facts["m"]),
                             heavy_removed_per_m=Fraction(fields["verifier_edges"] - fields["filtered_edges"], facts["m"]))
            recursive = fields["kkt_calls"] > 1 and all(fields[name] > 0 for name in
                                                       ("sampling_calls", "verifier_calls", "verifier_queries"))
            passes = (recursive and fractions["sampling_per_m"] >= Fraction(1, 20) and
                      fractions["verifier_per_m"] >= Fraction(1, 20) and
                      fractions["heavy_removed_per_m"] >= Fraction(1, 100))
            result["activity"].append(dict(family=facts["family"], n=facts["n"], graph_seed=facts["graph_seed"],
                                           **fractions, recursive=recursive, passed=passes))
        indexed = {(c["facts"]["family"], c["facts"]["n"], c["facts"]["graph_seed"]): c
                   for c in work["cases"]}
        require(len(indexed) == 32, "work twin matrix incomplete")
        for base, local, permuted in pairs:
            for n in SIZES:
                for seed in SEEDS:
                    a, b = (indexed[(family, n, seed)] for family in (local, permuted))
                    for key in ("canonical_fingerprint", "sorted_output_fingerprint"):
                        require(a["facts"][key] == b["facts"][key], "work layout twin mismatch: " + key)
                    a_fields, b_fields = a["computed"]["fields"], b["computed"]["fields"]
                    differences = [name for name in a_fields if a_fields[name] != b_fields[name]]
                    result["twins"].append(dict(family_base=base, n=n, graph_seed=seed,
                        fields_equal=not differences, differences=differences,
                        canonical_fingerprint=a["facts"]["canonical_fingerprint"],
                        sorted_output_fingerprint=a["facts"]["sorted_output_fingerprint"]))
    for family in sorted(FAMILIES):
        flat_cases = [c for c in result["flatness_curves"] if c["family"] == family]
        require(len(flat_cases) == 4, "flatness seed/order coverage incomplete")
        flat = all(c["passed"] for c in flat_cases)
        activity_cases = [c for c in result["activity"] if c["family"] == family]
        require(len(activity_cases) == (8 if work is not None else 0), "activity seed/size coverage incomplete")
        active = all(c["passed"] for c in activity_cases) if work is not None else None
        result["family_screen"].append(dict(family=family, flat=flat, activity=active,
                                            qualified=flat and active is True))
    result["exact_diagnostics"] = exact({key: result[key] for key in
                                        ("flatness_thresholds", "flatness_curves", "activity")})
    return result


def compare_analysis(study, directory, replay, native_only):
    """Compare all exported arithmetic with a separate raw-data reconstruction."""
    path = directory / "analysis.json"
    analysis = read(path)
    require(analysis["schema"] == "kkt_unit_cost_regimes_analysis_v1" and
            analysis["status"] == "pass", "primary analysis status/schema differs")
    require(analysis["analyzer_sha256"] == digest(Path(__file__).with_name("analyze.py")),
            "primary analyzer source digest differs")
    counts = dict(json_numeric=0, exact_rationals=0, csv_numeric=0)
    expected_metrics, expected_growth, expected_work = {}, {}, {}

    def number(actual, expected, label):
        same_number(actual, expected, label)
        counts["json_numeric"] += 1

    def ratio(actual, expected, label):
        expected = Fraction(expected)
        require(set(actual) == {"numerator", "denominator", "value"}, "ratio schema: " + label)
        require(type(actual["numerator"]) is type(actual["denominator"]) is int and
                actual["numerator"] == expected.numerator and actual["denominator"] == expected.denominator,
                "exact rational mismatch: " + label)
        number(actual["value"], expected, label)
        counts["exact_rationals"] += 1

    def distribution(exported, values, label):
        require(set(exported) == {"min", "max", "median", "values"}, "distribution schema: " + label)
        require(len(values) == len(exported["values"]) and values, "distribution sample count: " + label)
        ordered = sorted(values)
        middle = len(ordered) // 2
        if len(ordered) % 2:
            med = ordered[middle]
        elif any(type(v) is float for v in ordered):
            med = (ordered[middle - 1] + ordered[middle]) / 2
        else:
            med = Fraction(ordered[middle - 1] + ordered[middle], 2)
        for key, value in (("min", min(values)), ("max", max(values)), ("median", med)):
            number(exported[key], value, label + "." + key)
        for actual, value in zip(exported["values"], values):
            number(actual, value, label + ".values")

    def verify_case_key(exported, facts, order):
        expected = {key: facts[key] for key in ("family", "n", "m", "N", "graph_seed", "solver_seed")}
        expected["order"] = order
        require(exported == expected, "analysis case key mismatch")

    require(len(analysis["campaigns"]) == 2 and
            [c["order"] for c in analysis["campaigns"]] == ["forward", "reverse"],
            "primary campaign order differs")
    for exported in analysis["campaigns"]:
        order = exported["order"]
        rebuilt = replay["native"][order]
        name = "native-" + order + "01"
        manifest = read(study / name / "CAPTURE.json")
        require(exported["capture_sha256"] == rebuilt["capture_sha256"] and
                exported["build_sha256"] == replay["build_sha256"] and
                exported["binary_sha256"] == manifest["binary_sha256"], "analysis capture bindings differ")
        require(tuple(Path(exported["capture"]).parts[-2:]) == (name, "CAPTURE.json"),
                "analysis capture path differs")
        require(exported["host_load_before"] == manifest["host_before"]["load_average"] and
                exported["host_load_after"] == manifest["host_after"]["load_average"],
                "analysis host facts differ")
        require(len(exported["cases"]) == 32, "analysis native cases missing")
        indexed = {}
        for actual, case in zip(exported["cases"], rebuilt["cases"]):
            facts, computed = case["facts"], case["computed"]
            verify_case_key(actual["key"], facts, order)
            require(actual["facts"] == facts and actual["stdout"] == case["raw"] and
                    actual["stdout_sha256"] == case["raw_sha256"], "analysis raw case binding differs")
            raw = [loads(line) for line in (study / name / case["raw"]).read_text().splitlines()][1:-1]
            require(set(actual["modes"]) == {"observed", "plain"}, "analysis modes differ")
            for mode in ("observed", "plain"):
                summary = actual["modes"][mode]
                calls = [r for r in raw if r["type"] == "call" and not r["warmup"] and r["mode"] == mode]
                require(summary["calls"] == 6 and summary["call_indices"] == [r["call"] for r in calls],
                        "analysis call selection differs")
                sums = computed["sums"][mode]
                require(set(summary["sums"]) == set(sums), "analysis sum field schema differs")
                for field, value in sums.items():
                    if isinstance(value, Fraction):
                        ratio(summary["sums"][field], value, "sum." + field)
                    else:
                        require(type(summary["sums"][field]) is int and summary["sums"][field] == value,
                                "raw integer sum differs: " + field)
                        counts["json_numeric"] += 1
                metrics = dict(computed["plain"]) if mode == "plain" else {
                    **computed["factors"], **computed["shares"],
                    "counter_cpu_to_inner_cpu": sums["counter_cpu_ns"] / sums["cpu_ns"]}
                require(set(summary["metrics"]) == set(metrics), "analysis metric field schema differs")
                for metric, value in metrics.items():
                    ratio(summary["metrics"][metric], value, "metric." + metric)
                    expected_metrics[(order, facts["family"], facts["n"], facts["graph_seed"], mode, metric)] = value
                measurements = []
                for call in calls:
                    values = {clock: call[clock] for clock in ("cpu_ns", "wall_ns", "continuous_ns")}
                    if mode == "observed":
                        delta, _ = observation(call, facts["pid"], None)
                        values.update(delta)
                    measurements.append(values)
                require(set(summary["ranges"]) == set(measurements[0]), "range field schema differs")
                for field in measurements[0]:
                    distribution(summary["ranges"][field], [m[field] for m in measurements], "range." + field)
                distribution(summary["load1"], [r["load1"] for r in calls], "load1")
                if mode == "observed":
                    distribution(summary["counter_envelope_ns"], [r["observation"]["after"]["after_ns"] -
                        r["observation"]["before"]["before_ns"] for r in calls], "counter_envelope")
                    distribution(summary["snapshot_call_ns"], [r["observation"][side]["after_ns"] -
                        r["observation"][side]["before_ns"] for r in calls for side in ("before", "after")], "snapshot_call")
            require(set(actual["observer_ratios"]) == {"cpu_ns", "wall_ns"}, "observer ratio fields differ")
            for clock in ("cpu", "wall"):
                ratio(actual["observer_ratios"][clock + "_ns"], computed["observer"][clock + "_observed_to_plain"],
                      "observer." + clock)
            noops = [r for r in raw if r["type"] == "noop"]
            require(len(actual["noops"]) == len(noops) == 2, "analysis no-ops missing")
            for out, row in zip(actual["noops"], noops):
                require(out["position"] == row["position"], "analysis no-op order differs")
                delta, _ = observation(row, facts["pid"], None)
                require(set(out["deltas"]) == set(delta), "no-op delta schema differs")
                for field, value in delta.items():
                    ratio(out["deltas"][field], value, "noop." + field)
                require(out["clocks"] == {clock: row[clock] for clock in ("cpu_ns", "wall_ns", "continuous_ns")},
                        "no-op clocks differ")
                obs = row["observation"]
                number(out["envelope_ns"], obs["after"]["after_ns"] - obs["before"]["before_ns"], "noop.envelope")
                require(out["snapshot_call_ns"] == [obs[side]["after_ns"] - obs[side]["before_ns"]
                        for side in ("before", "after")], "no-op snapshot durations differ")
            indexed[(facts["family"], facts["n"], facts["graph_seed"])] = computed
        require(len(exported["growth"]) == len(rebuilt["growth"]) == 32, "growth matrix incomplete")
        for actual, expected in zip(exported["growth"], rebuilt["growth"]):
            for field in ("family", "graph_seed", "low_n", "high_n", "kind"):
                require(actual[field] == expected[field], "growth key/order mismatch")
            require(actual["order"] == order and set(actual["metrics"]) == set(expected["factors"]),
                    "growth metric schema mismatch")
            a = indexed[(actual["family"], actual["low_n"], actual["graph_seed"])]
            b = indexed[(actual["family"], actual["high_n"], actual["graph_seed"])]
            for mode, values in (("observed", expected["factors"]),
                                 ("plain", {key: b["plain"][key] / a["plain"][key] for key in a["plain"]})):
                output_values = actual["metrics"] if mode == "observed" else actual["plain_metrics"]
                require(set(output_values) == set(values), "growth field schema mismatch")
                for metric, value in values.items():
                    ratio(output_values[metric], value, "growth." + metric)
                    key = (order, actual["family"], actual["graph_seed"], actual["low_n"], actual["high_n"], actual["kind"], mode, metric)
                    expected_growth[key] = value
    require(set(analysis["flatness_thresholds"]) == set(replay["flatness_thresholds"]),
            "flatness threshold schema differs")
    for key, value in replay["flatness_thresholds"].items():
        ratio(analysis["flatness_thresholds"][key], value, "flatness.threshold." + key)
    require(len(analysis["flatness_curves"]) == 16, "flatness curve coverage incomplete")
    for actual, expected in zip(analysis["flatness_curves"], replay["flatness_curves"]):
        require(all(actual[key] == expected[key] for key in ("family", "graph_seed", "order")) and
                actual["passed"] is expected["passed"], "flatness curve key/decision mismatch")
        require(set(actual["spreads"]) == set(expected["spreads"]), "flatness metric schema differs")
        for metric, value in expected["spreads"].items():
            ratio(actual["spreads"][metric], value, "flatness.spread." + metric)
    if not native_only:
        work = analysis["work"]
        require(work["order"] == "forward" and work["capture_sha256"] == replay["work"]["capture_sha256"] and
                work["build_sha256"] == replay["build_sha256"] and len(work["cases"]) == 32,
                "analysis work bindings differ")
        for actual, expected in zip(work["cases"], replay["work"]["cases"]):
            facts, computed = expected["facts"], expected["computed"]
            verify_case_key(actual["key"], facts, "forward")
            require(actual["facts"] == facts and actual["fields"] == computed["fields"] and
                    actual["work_proxy"] == computed["work_proxy"] and actual["stdout"] == expected["raw"] and
                    actual["stdout_sha256"] == expected["raw_sha256"], "analysis work values differ")
            counts["json_numeric"] += 66
            ratio(actual["work_proxy_per_item"], computed["work_proxy_per_item"], "work.proxy")
            require(set(actual["normalized_fields"]) == set(computed["fields"]), "normalized work schema differs")
            for field, value in computed["fields"].items():
                ratio(actual["normalized_fields"][field], Fraction(value, facts["N"]), "work." + field)
            expected_work[(facts["family"], facts["n"], facts["graph_seed"])] = computed
    if not native_only:
        require(len(analysis["activity"]) == len(replay["activity"]) == 32,
                "activity matrix incomplete")
        for actual, expected in zip(analysis["activity"], replay["activity"]):
            require(all(actual[key] == expected[key] for key in ("family", "n", "graph_seed")) and
                    actual["recursive"] is expected["recursive"] and actual["passed"] is expected["passed"],
                    "activity key/decision mismatch")
            for field in ("sampling_per_m", "verifier_per_m", "heavy_removed_per_m"):
                ratio(actual[field], expected[field], "activity." + field)
        require(analysis["twins"] == replay["twins"], "layout-twin identity/work comparison differs")
        require(len(analysis["family_screen"]) == 4, "family screen incomplete")
        for actual, expected in zip(analysis["family_screen"], replay["family_screen"]):
            require(actual["family"] == expected["family"] and
                    all(actual[key] is expected[key] for key in ("flat", "activity", "qualified")),
                    "family qualification differs")
    check_csv(directory, expected_metrics, expected_growth, expected_work, counts)
    return dict(status="pass", analysis_sha256=digest(path), numeric_checks=counts,
                csv_sha256={p.name: digest(p) for p in directory.glob("*.csv")})


def check_csv(directory, metrics, changes, work, counts):
    for filename, expected in (("metrics.csv", metrics), ("growth.csv", changes)):
        seen = set()
        with (directory / filename).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        require(len(rows) == len(expected), "CSV row count differs: " + filename)
        for row in rows:
            if filename == "metrics.csv":
                n = int(row["n"])
                require(int(row["m"]) == expected_edges(row["family"], n) and int(row["N"]) == n + expected_edges(row["family"], n) and int(row["solver_seed"]) == 42,
                        "metrics CSV input volumes differ")
                key = (row["order"], row["family"], n, int(row["graph_seed"]), row["mode"], row["metric"])
            else:
                key = (row["order"], row["family"], int(row["graph_seed"]), int(row["low_n"]),
                       int(row["high_n"]), row["kind"], row["mode"], row["metric"])
            require(key in expected and key not in seen, "CSV duplicated or unexpected key")
            seen.add(key)
            value = Fraction(expected[key])
            require(int(row["numerator"]) == value.numerator and int(row["denominator"]) == value.denominator,
                    "CSV exact ratio differs")
            same_number(float(row["value"]), value, filename)
            counts["csv_numeric"] += 3
    if work:
        with (directory / "work.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        require(len(rows) == len(work), "work CSV row count differs")
        seen = set()
        for row in rows:
            key = row["family"], int(row["n"]), int(row["graph_seed"])
            require(key in work and key not in seen and row["order"] == "forward", "work CSV key differs")
            seen.add(key)
            require(int(row["m"]) == expected_edges(key[0], key[1]) and int(row["N"]) == key[1] + expected_edges(key[0], key[1]) and int(row["solver_seed"]) == 42,
                    "work CSV input volumes differ")
            expected = {**work[key]["fields"], "work_proxy": work[key]["work_proxy"]}
            for field, value in expected.items():
                require(int(row[field]) == value, "work CSV value differs: " + field)
                counts["csv_numeric"] += 1


def overview(replay):
    result = {}
    for order, campaign in replay["native"].items():
        families = {}
        for family in FAMILIES:
            endpoints = [row["factors"] for row in campaign["growth"]
                         if row["family"] == family and row["kind"] == "endpoint"]
            require(len(endpoints) == 2, "endpoint family seed coverage incomplete")
            cases = [case for case in campaign["cases"] if case["facts"]["family"] == family]
            families[family] = dict(endpoint={key: dict(min=min(e[key] for e in endpoints),
                                                       max=max(e[key] for e in endpoints))
                                              for key in endpoints[0]},
                observer_by_size={str(n): {key: dict(min=min(c["computed"]["observer"][key] for c in cases if c["facts"]["n"] == n),
                                                    max=max(c["computed"]["observer"][key] for c in cases if c["facts"]["n"] == n))
                                           for key in ("cpu_observed_to_plain", "wall_observed_to_plain")}
                                  for n in SIZES})
        cases = campaign["cases"]
        shares = {key: dict(min=min(c["computed"]["shares"][key] for c in cases),
                            max=max(c["computed"]["shares"][key] for c in cases))
                  for key in cases[0]["computed"]["shares"]}
        observer = {key: dict(min=min(c["computed"]["observer"][key] for c in cases),
                              max=max(c["computed"]["observer"][key] for c in cases))
                    for key in ("cpu_observed_to_plain", "wall_observed_to_plain")}
        loads = [load for case in cases for load in case["computed"]["load1"]]
        result[order] = dict(families=families, shares=shares, observer_ratios=observer,
                             call_load1=dict(min=min(loads), max=max(loads)))
    return result


def rejection_controls(study, directory, replay, native_only):
    """Known corruptions must fail the intended gate, not an unrelated I/O error."""
    checks = []

    def rejected(name, operation, message):
        try:
            operation()
        except AssertionError as error:
            require(message in str(error), "negative control failed an unintended gate: " + str(error))
            checks.append(dict(name=name, status="rejected", reason=str(error)))
        else:
            raise AssertionError("negative control was accepted: " + name)

    case = replay["native"]["forward"]["cases"][0]
    rows = [loads(line) for line in (study / "native-forward01" / case["raw"]).read_text().splitlines()]
    broken = copy.deepcopy(rows[1:-1])
    broken[1]["mode"] = "plain"
    rejected("wrong_mode_schedule", lambda: native_rows(rows[0], broken, "forward"), "call schedule mismatch")
    broken = copy.deepcopy(rows[1:-1])
    broken[0]["observation"]["before"]["result"] = False
    rejected("boolean_v6_status", lambda: native_rows(rows[0], broken, "forward"), "V6 system call failed")
    rejected("duplicate_json_key", lambda: loads('{"x":1,"x":2}'), "duplicate JSON key")
    broken_replay = copy.deepcopy(replay)
    broken_replay["native"]["forward"]["cases"][0]["facts"]["canonical_fingerprint"] ^= 1
    rejected("wrong_layout_twin_identity", lambda: regime_diagnostics(broken_replay),
             "native layout twin mismatch: canonical_fingerprint")
    original = read(directory / "analysis.json")
    with tempfile.TemporaryDirectory(prefix="kkt-unit-cost-check-") as temporary:
        folder = Path(temporary)
        broken = copy.deepcopy(original)
        broken["campaigns"][0]["cases"][0]["modes"]["observed"]["metrics"]["instructions_per_item"]["numerator"] += 1
        (folder / "analysis.json").write_text(json.dumps(broken))
        rejected("wrong_exported_exact_ratio", lambda: compare_analysis(study, folder, replay, native_only),
                 "exact rational mismatch: metric.instructions_per_item")
        broken = copy.deepcopy(original)
        broken["campaigns"][0]["cases"][0]["modes"]["observed"]["ranges"]["cpu_ns"]["min"] += 1
        (folder / "analysis.json").write_text(json.dumps(broken))
        rejected("wrong_exported_range", lambda: compare_analysis(study, folder, replay, native_only),
                 "numeric mismatch range.cpu_ns.min")
        broken = copy.deepcopy(original)
        broken["flatness_curves"][0]["passed"] = not broken["flatness_curves"][0]["passed"]
        (folder / "analysis.json").write_text(json.dumps(broken))
        rejected("wrong_flatness_decision", lambda: compare_analysis(study, folder, replay, native_only),
                 "flatness curve key/decision mismatch")
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=ROOT / "benchmark/results/unit-cost-regimes-2026-11-13")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--analysis", type=Path,
                        help="Primary analysis directory; defaults to STUDY/analysis01")
    parser.add_argument("--native-only", action="store_true")
    args = parser.parse_args()
    study = args.study.resolve()
    build, source, build_path = build_receipt(study)
    receipt = dict(status="pass", checker_sha256=digest(__file__), base_revision=BASE,
                   build_sha256=digest(build_path), source_files_checked=len(build["source_sha256"]),
                   host_idle_certified=False, native={}, work=None,
                   boundaries=["V6 task counters include kernel work and a wider envelope than inner clocks.",
                               "Ratios are arithmetic decompositions, not cache/TLB event attribution.",
                               "Cycles/CPU is a counted-rate ratio, not a physical-frequency measurement.",
                               "Binary digests bind receipts; replay does not rebuild or execute the solver."])
    identities = {}
    for order in ("forward", "reverse"):
        name = "native-" + order + "01"
        manifest, cases = capture(study, name, "native", order, build, source, build_path)
        changes = all_growth(cases)
        for case in cases:
            facts = case["facts"]
            key = facts["family"], facts["n"], facts["graph_seed"]
            identity = {k: v for k, v in facts.items() if k not in ("pid", "reverse")}
            require(key not in identities or identities[key] == identity, "opposite campaigns changed inputs/results")
            identities[key] = identity
            case["exact_factors"] = exact(case["computed"]["factors"])
        receipt["native"][order] = dict(capture_sha256=digest(study / name / "CAPTURE.json"),
                                          cases=cases, growth=changes,
                                          exact_growth=exact(changes), calls=32 * 14, noops=32 * 2)
    if not args.native_only:
        manifest, cases = capture(study, "work01", "work", "forward", build, source, build_path)
        for case in cases:
            facts = case["facts"]
            key = facts["family"], facts["n"], facts["graph_seed"]
            identity = {k: v for k, v in facts.items() if k not in ("pid", "reverse")}
            require(identities[key] == identity, "work/native input or ordered result mismatch")
        receipt["work"] = dict(capture_sha256=digest(study / "work01/CAPTURE.json"),
                               cases=cases)
    receipt.update(regime_diagnostics(receipt))
    analysis_directory = args.analysis if args.analysis is not None else study / "analysis01"
    if args.native_only and not (analysis_directory / "analysis.json").exists():
        receipt["analysis_comparison"] = dict(status="not_checked", reason="primary analysis not yet available")
    else:
        receipt["analysis_comparison"] = compare_analysis(study, analysis_directory, receipt, args.native_only)
        receipt["rejection_controls"] = rejection_controls(study, analysis_directory, receipt, args.native_only)
    receipt["overview"] = overview(receipt)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2, default=fraction_json) + "\n")
    print(json.dumps(dict(status="pass", cases=64, calls=896, noops=128,
                         work_cases=0 if args.native_only else 32,
                         qualified_families=[row["family"] for row in receipt["family_screen"] if row["qualified"]],
                         output=str(args.output))))


if __name__ == "__main__":
    main()
