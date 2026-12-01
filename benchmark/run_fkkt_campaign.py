#!/usr/bin/env python3
"""Run the Filter-KKT benchmark campaign.

Each suite is a list of fkkt_bench invocations. Every invocation generates one
graph, runs all listed algorithms on it with rotating order, validates every
result, and appends one CSV row per timed repetition.

    make -j8 fkkt-bench fkkt-bench-external
    python3 benchmark/run_fkkt_campaign.py --out benchmark/results/<dir>
    python3 benchmark/analyze_fkkt_campaign.py benchmark/results/<dir>

Suites
    families   one million vertices, many topologies and weight models
    scale      up to 16 million vertices and 128 million edges
    small      ten thousand to a quarter million vertices
    external   third-party codes (PBBS serial MST, ParlayLib filter-Kruskal)
    repo       this repository's original solvers on its certified fixtures
    ablation   Filter-KKT with parts switched off, including uniform sampling
"""
import argparse
import datetime
import json
import os
import platform
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TUNED = "fkkt,fkkt_core,kruskal_radix,filter_kruskal_radix,filter_kruskal,kruskal_std,prim,boruvka"
LARGE = "fkkt,fkkt_core,kruskal_radix,filter_kruskal_radix,boruvka"
EXTERNAL = "fkkt,kruskal_radix,pbbs_serial,parlay_filter,filter_kruskal,kruskal_std"
REPO = "fkkt,kruskal_radix,repo_kkt,repo_kruskal,repo_prim,repo_boruvka"
REPO_NO_BORUVKA = "fkkt,kruskal_radix,repo_kkt,repo_kruskal,repo_prim"  # recursive Boruvka overflows its stack
ABLATION = "fkkt,fkkt_core,fkkt_noreserve,fkkt_sampling,kruskal_radix"

M = 1_000_000


def gnm(n, ratio, weights="u31", order="shuffled"):
    return ["--family", "gnm", "--n", str(n), "--ratio", str(ratio), "--weights", weights, "--order", order]


def rmat(n, ratio, weights="u31"):
    return ["--family", "rmat", "--n", str(n), "--ratio", str(ratio), "--weights", weights]


def grid(n, family="grid", weights="u31", natural=False):
    args = ["--family", family, "--n", str(n), "--weights", weights]
    return args + (["--no-relabel", "--order", "asis"] if natural else [])


def knn(n, k, clusters=0, weights="distance"):
    return ["--family", "knn", "--n", str(n), "--k", str(k), "--clusters", str(clusters), "--weights", weights]


def fixture(name, n):
    return ["--family", "fixture", "--fixture", name, "--n", str(n)]


def suites():
    families = [
        ("gnm_r2", gnm(M, 2)), ("gnm_r4", gnm(M, 4)), ("gnm_r8", gnm(M, 8)), ("gnm_r16", gnm(M, 16)),
        ("gnm_r32", gnm(M, 32)), ("gnm_r64", gnm(M, 64)),
        ("rmat_r8", rmat(M, 8)), ("rmat_r16", rmat(M, 16)), ("rmat_r32", rmat(M, 32)),
        ("grid4", grid(M)), ("grid4_natural_order", grid(M, natural=True)), ("grid8", grid(M, "grid8")),
        ("knn10_distance", knn(M, 10)), ("knn32_distance", knn(M, 32)),
        ("knn16_clustered_distance", knn(M, 16, clusters=200)),
        ("gnm_r8_permutation_weights", gnm(M, 8, "perm")),
        ("gnm_r16_tied_weights", gnm(M, 16, "small")),
        ("gnm_r16_heavy_tailed_weights", gnm(M, 16, "exp")),
        ("gnm_r16_vertexmax_weights", gnm(M, 16, "vertexmax")),
        ("gnm_r16_sorted_by_weight", gnm(M, 16, order="byweight")),
        ("gnm_r16_sorted_by_weight_descending", gnm(M, 16, order="byweightdesc")),
        ("gnm_r16_sorted_by_source", gnm(M, 16, order="bysource")),
    ]
    scale = [
        ("gnm_n16M_r2", gnm(16 * M, 2)), ("gnm_n16M_r8", gnm(16 * M, 8)), ("gnm_n4M_r32", gnm(4 * M, 32)),
        ("rmat_n16M_r8", rmat(16 * M, 8)), ("grid4_n16M", grid(16 * M)),
    ]
    small = [
        ("gnm_n10K_r8", gnm(10_000, 8)), ("gnm_n100K_r8", gnm(100_000, 8)), ("gnm_n250K_r32", gnm(250_000, 32)),
        ("gnm_n100K_r2", gnm(100_000, 2)),
    ]
    external = [
        ("gnm_r2_u24", gnm(M, 2, "u24")), ("gnm_r8_u24", gnm(M, 8, "u24")), ("gnm_r32_u24", gnm(M, 32, "u24")),
        ("rmat_r16_u24", rmat(M, 16, "u24")), ("grid4_u24", grid(M, weights="u24")),
        ("knn16_u24", knn(M, 16, weights="u24")),
    ]
    repo = [
        ("random_4", fixture("random_4", 262144), REPO), ("random_32", fixture("random_32", 262144), REPO),
        ("random_128", fixture("random_128", 65536), REPO), ("hub", fixture("hub", 262144), REPO),
        ("grid", fixture("grid", 262144), REPO), ("geometric_grid", fixture("geometric_grid", 262144), REPO),
        ("clustered", fixture("clustered", 65536), REPO), ("complete", fixture("complete", 4096), REPO),
        ("planted_tree", fixture("planted_tree", 262144), REPO),
        ("preferential_attachment", fixture("preferential_attachment", 65536), REPO),
        ("small_world", fixture("small_world", 65536), REPO),
        ("random_tree", fixture("random_tree", 262144), REPO_NO_BORUVKA),
        ("hierarchical_path", fixture("hierarchical_path", 262144), REPO_NO_BORUVKA),
    ]
    ablation = [
        ("gnm_r8", gnm(M, 8)), ("gnm_r32", gnm(M, 32)), ("gnm_r128_n250K", gnm(250_000, 128)),
        ("rmat_r32", rmat(M, 32)), ("knn16_clustered_distance", knn(M, 16, clusters=200)),
        ("knn64_clustered_distance_n500K", knn(500_000, 64, clusters=100)),
        ("gnm_r16_vertexmax_weights", gnm(M, 16, "vertexmax")),
        ("gnm_r256_vertexmax_weights_n250K", gnm(250_000, 256, "vertexmax")),
    ]
    return {
        "families": ("fkkt_bench", 7, [(label, args, TUNED) for label, args in families]),
        "scale": ("fkkt_bench", 5, [(label, args, LARGE) for label, args in scale]),
        "small": ("fkkt_bench", 15, [(label, args, TUNED) for label, args in small]),
        "external": ("fkkt_bench_ext", 5, [(label, args, EXTERNAL) for label, args in external]),
        "repo": ("fkkt_bench", 5, repo),
        "ablation": ("fkkt_bench", 7, [(label, args, ABLATION) for label, args in ablation]),
    }


def capture(command):
    try:
        return subprocess.run(command, capture_output=True, text=True, check=False).stdout.strip()
    except OSError:
        return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, help="results directory (created if missing)")
    parser.add_argument("--suites", default="families,scale,small,external,repo,ablation")
    parser.add_argument("--bin", default=os.path.join(ROOT, "bin"))
    parser.add_argument("--reps", type=int, default=0, help="override every suite's repetition count (smoke runs)")
    args = parser.parse_args()
    os.makedirs(args.out, exist_ok=True)
    table = suites()
    chosen = [s for s in args.suites.split(",") if s]
    for name in chosen:
        if name not in table:
            sys.exit(f"unknown suite: {name}")

    metadata = {
        "started": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "revision": capture(["git", "-C", ROOT, "rev-parse", "HEAD"]),
        "working_tree_dirty": bool(capture(["git", "-C", ROOT, "status", "--porcelain"])),
        "machine": capture(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor(),
        "memory_bytes": capture(["sysctl", "-n", "hw.memsize"]),
        "os": platform.platform(),
        "compiler": capture(["/usr/bin/clang++", "--version"]).splitlines()[:1],
        "flags": "-std=c++17 -O3 -march=native (Makefile CXXFLAGS)",
        "suites": {},
    }
    for name in chosen:
        binary, reps, cases = table[name]
        reps = args.reps or reps
        csv_path = os.path.join(args.out, f"{name}.csv")
        log_path = os.path.join(args.out, f"{name}.log")
        for stale in (csv_path, log_path):
            if os.path.exists(stale):
                os.remove(stale)
        commands = []
        began = time.time()
        with open(log_path, "w") as log:
            for label, case_args, algos in cases:
                command = [os.path.join(args.bin, binary), *case_args, "--algos", algos, "--reps", str(reps),
                           "--label", label, "--csv", csv_path, "--stats"]
                commands.append(" ".join(os.path.relpath(c, ROOT) if c.startswith(ROOT) else c for c in command))
                print(f"[{name}] {label}", flush=True)
                result = subprocess.run(command, capture_output=True, text=True)
                log.write(result.stdout)
                log.write(result.stderr)
                log.flush()
                if result.returncode != 0:
                    sys.exit(f"{label} failed with status {result.returncode}: {result.stderr.strip()}")
        metadata["suites"][name] = {"binary": binary, "repetitions": reps, "seconds": round(time.time() - began, 1),
                                    "commands": commands}
    metadata["finished"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(os.path.join(args.out, "metadata.json"), "w") as handle:
        json.dump(metadata, handle, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
