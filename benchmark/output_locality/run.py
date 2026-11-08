#!/usr/bin/env python3
"""Run frozen whole-solver locality matrix sequentially, retaining every case."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = ["leaf_hierarchy4", "leaf_shuffled4", "random_32", "grid2d_random",
            "star", "hierarchical_path"]
SIZES = [16384, 65536, 262144, 1048576]
SEEDS = [19000013, 19000043]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def host():
    return {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "platform": platform.platform(), "machine": platform.machine(),
            "load": os.getloadavg(), "logical_cpus": os.cpu_count(),
            "process_cpu": subprocess.check_output(["ps", "-A", "-o", "pid,pcpu,comm"], text=True),
            "memory": subprocess.check_output(["vm_stat"], text=True)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--order", choices=["forward", "reverse"], required=True)
    parser.add_argument("--config", choices=["default", "selected"], required=True)
    parser.add_argument("--work", action="store_true")
    args = parser.parse_args()
    build = json.loads(args.build.read_text())
    assert build["status"] == "pass", "build not fully checked"
    for rel, digest in build["source_sha256"].items():
        assert sha(ROOT / rel) == digest, "source changed: " + rel
    kind = "work" if args.work else "native"
    executable = build["builds"][args.config + "-" + kind]
    assert sha(executable["binary"]) == executable["binary_sha256"]
    sizes = SIZES if args.config == "selected" else [65536]
    matrix = [(f, n, s) for f in FAMILIES for n in sizes for s in SEEDS]
    random.Random(20261107).shuffle(matrix)
    if args.order == "reverse":
        matrix.reverse()
    args.output.mkdir(parents=True, exist_ok=False)
    metadata = {"status": "incomplete", "order": args.order, "config": args.config,
                "kind": kind, "build_sha256": sha(args.build), "source_sha256": build["source_sha256"],
                "binary_sha256": executable["binary_sha256"], "cases": [], "host_before": host()}
    def save():
        (args.output / "CAPTURE.json").write_text(json.dumps(metadata, indent=2) + "\n")
    save()
    for ordinal, (family, n, seed) in enumerate(matrix):
        name = f"{ordinal:02d}-{family}-{n}-{seed}"
        command = [executable["binary"], family, str(n), str(seed), "42", args.order]
        started = time.monotonic()
        record = {"name": name, "command": command, "family": family, "n": n, "graph_seed": seed}
        metadata["cases"].append(record)
        save()
        try:
            completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=900)
        except subprocess.TimeoutExpired as error:
            (args.output / (name + ".stdout.jsonl")).write_bytes(error.stdout or b"")
            (args.output / (name + ".stderr.txt")).write_bytes(error.stderr or b"")
            record["status"] = "timeout"; save()
            raise
        record.update({"exit": completed.returncode, "elapsed_seconds": time.monotonic() - started})
        stdout = args.output / (name + ".stdout.jsonl")
        stderr = args.output / (name + ".stderr.txt")
        stdout.write_text(completed.stdout); stderr.write_text(completed.stderr)
        record.update({"stdout_sha256": sha(stdout), "stderr_sha256": sha(stderr)})
        save()
        if completed.returncode:
            raise RuntimeError("native child failed: " + name)
        rows = [json.loads(line) for line in completed.stdout.splitlines()]
        assert rows[-1]["type"] == "complete" and rows[-1]["status"] == "pass"
        assert rows[0]["result_contract"] == "vector"
        expected = 3 if args.work else 21
        assert rows[-1]["calls"] == expected
        record["status"] = "pass"
        save()
        print(f"{ordinal+1}/{len(matrix)} {name}: pass ({record['elapsed_seconds']:.1f}s)", flush=True)
    for rel, digest in build["source_sha256"].items():
        assert sha(ROOT / rel) == digest, "source changed during campaign: " + rel
    metadata["host_after"] = host()
    metadata["status"] = "pass"
    save()


if __name__ == "__main__":
    main()
