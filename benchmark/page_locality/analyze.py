"""Replay current KKT growth factors and the within-page map intervention."""
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "benchmark/results"
METRICS = ("instructions_per_item", "cycles_per_instruction", "cpu_ns_per_item",
           "cycles_per_cpu_ns", "plain_cpu_ns_per_item")

def read_rows(path):
    return [json.loads(s) for s in path.read_text().splitlines()]

def delta(row, field):
    obs = row["observation"]
    assert obs["validation"] == "pass"
    value = obs["after"][field] - obs["before"][field]
    assert value > 0
    return value

def whole_solver():
    """Normalize each graph-family, seed and order to its own 16K baseline."""
    curves = defaultdict(dict)
    base = RESULTS / "hardware-refresh-2026-11-09"
    for order in ("forward", "reverse"):
        for path in (base / f"native-{order}01").glob("*.stdout.jsonl"):
            case, *rows = read_rows(path)
            assert rows[-1]["type"] == "complete" and rows[-1]["status"] == "pass"
            calls = [r for r in rows if r["type"] == "call" and not r["warmup"]]
            assert all(r["oracle"] == "pass" and r["input_unchanged"] and
                       r["clock_guard"] == "pass" and r["cpu_ns"] == r["cpu_after_ns"] - r["cpu_before_ns"]
                       for r in calls)
            observed = [r for r in calls if r["mode"] == "observed"]
            plain = [r for r in calls if r["mode"] == "plain"]
            assert sorted(r["round"] for r in observed) == sorted(r["round"] for r in plain) == list(range(6))
            items = 6 * (case["n"] + case["m"])
            instructions = sum(delta(r, "instructions") for r in observed)
            cycles = sum(delta(r, "cycles") for r in observed)
            time = sum(r["cpu_ns"] for r in observed)
            values = dict(zip(METRICS, [Fraction(instructions, items), Fraction(cycles, instructions),
                                        Fraction(time, items), Fraction(cycles, time),
                                        Fraction(sum(r["cpu_ns"] for r in plain), items)]))
            assert values[METRICS[0]] * values[METRICS[1]] / values[METRICS[3]] == values[METRICS[2]]
            key = (case["family"], case["graph_seed"], order)
            assert case["n"] not in curves[key]
            curves[key][case["n"]] = values
    sizes = [2**p for p in (14,16,18,20)]
    assert len(curves) == 12 and all(sorted(c) == sizes for c in curves.values())
    normalized = {key: {n: {m: vals[m] / curve[sizes[0]][m] for m in METRICS}
                        for n, vals in curve.items()} for key, curve in curves.items()}
    output = {}
    for n in sizes:
        output[n] = {}
        for m in METRICS:
            values = [curve[n][m] for curve in normalized.values()]
            output[n][m] = [float(min(values)), float(max(values))]
    cutoff = {}
    for percent in (5,10,15,20,25,30,35,40,45,50):
        threshold = 1 + Fraction(percent,100)
        def qualifies(vals):
            return (all(vals[m] > threshold for m in
                        ("cycles_per_instruction", "cpu_ns_per_item", "plain_cpu_ns_per_item"))
                    and abs(vals["instructions_per_item"] - 1) <= Fraction(5,100))
        cutoff[percent] = next((n for n in sizes[1:] if all(qualifies(c[j]) for c in normalized.values()
                                for j in sizes if j >= n)), None)
    return {"sizes_relative_to_16384":output, "first_sustained_all_curves":cutoff}

def page_locality(name):
    capture = RESULTS / "page-locality-2026-11-19" / name
    receipt = json.loads((capture/"RECEIPT.json").read_text())
    assert receipt["status"]=="complete" and len(receipt["records"])==4
    layouts = ["original", "within_page", "global"] + (["rotated"] if name == "capture02" else [])
    reps = 2 * len(layouts)
    conditions = [(kernel, layout) for kernel in ("map_only","stream")
                  for layout in layouts]
    cases = []
    for record in receipt["records"]:
        path = capture / record["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest()==record["sha256"]
        case, *calls, complete = read_rows(path)
        assert complete == {"type":"complete","calls":reps*(reps+1)} and len(calls)==reps*(reps+1)
        rounds = defaultdict(dict)
        for row in calls:
            assert row["guard"] and row["observation"]["validation"]=="pass"
            key = (row["kernel"],row["layout"])
            assert key not in rounds[row["rep"]]
            rounds[row["rep"]][key]=row
        assert sorted(rounds)==list(range(-1,reps))
        assert all(set(rows)==set(conditions) for rows in rounds.values())
        assert all({rounds[r][k]["pos"] for r in range(reps)}==set(range(reps)) for k in conditions)
        placement = {}
        for layout in layouts:
            footprint = {(row["hot_lines"], row["hot_pages"]) for row in calls if row["layout"] == layout}
            assert len(footprint)==1
            placement[layout] = list(footprint)[0]
        assert placement["original"][1] == placement["within_page"][1]
        if "rotated" in layouts:
            assert placement["rotated"] == placement["within_page"]
        offsets = {l: sorted({(row["hot_offsets"],row["peak_lines_per_hot_offset"])
                   for row in calls if row["layout"]==l}) for l in layouts} if "rotated" in layouts else {}
        ratios = {}
        for kernel, layout in conditions:
            if layout=="original":
                continue
            metrics = {}
            for field in ("cpu_ns","wall_ns","instructions","cycles"):
                paired = []
                for r in range(reps):
                    base, change = rounds[r][kernel,"original"],rounds[r][kernel,layout]
                    if field in ("cpu_ns","wall_ns"):
                        paired.append(Fraction(change[field], base[field]))
                    else:
                        paired.append(Fraction(delta(change,field), delta(base,field)))
                metrics[field] = [float(median(paired)),float(min(paired)),float(max(paired))]
            ratios[f"{kernel}/{layout}"]=metrics
        direct = {}
        if "rotated" in layouts:
            for kernel in ("map_only", "stream"):
                direct[kernel] = {}
                for field in ("cpu_ns","wall_ns","instructions","cycles"):
                    def value(row):
                        return row[field] if field in ("cpu_ns","wall_ns") else delta(row,field)
                    paired = [Fraction(value(rounds[r][kernel,"rotated"]), value(rounds[r][kernel,"within_page"]))
                              for r in range(reps)]
                    direct[kernel][field] = [float(median(paired)),float(min(paired)),float(max(paired))]
        cases.append({"seed":case["seed"],"reverse":case["reverse"],"load1":case["load1"],
                      "footprint_lines_pages":placement,"hot_offsets_and_peak":offsets,
                      "rotated_vs_within_page":direct,"paired_median_min_max":ratios})
    return cases

if __name__ == "__main__":
    print(json.dumps({"whole_solver":whole_solver(),"first_capture":page_locality("capture01"),
                      "followup_capture":page_locality("capture02")},indent=2))
