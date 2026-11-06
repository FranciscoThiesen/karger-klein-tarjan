#!/usr/bin/env python3
"""Count actual libc++ unique-insertion bucket visits; no timing measurement.

The installed SDK header is copied into a temporary include directory. Only
the two explicitly matched unique-insertion loop bodies receive an increment.
The installed SDK and the production algorithm files are never modified.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    args.output.mkdir(parents=True, exist_ok=False)
    sdk = Path(subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip())
    header = sdk / "usr/include/c++/v1/__hash_table"
    original = header.read_text()
    modified = original
    targets = [
        """            {\n                if ((__ndptr->__hash() == __hash) &&\n                    key_eq()(__ndptr->__upcast()->__value_, __value))""",
        """            {\n                if ((__nd->__hash() == __hash) &&\n                    key_eq()(__nd->__upcast()->__value_, __k))""",
    ]
    for target in targets:
        if modified.count(target) != 1:
            raise RuntimeError("SDK unique-insertion loop differs; review instrumentation before proceeding")
        modified = modified.replace(target, target.replace(
            "            {\n", "            {\n                ++::kkt_hash_probe::unique_insert_visits;\n", 1))
    sources = ["benchmark/complexity_witness/hash_collision.cpp", "kkt/kkt.cpp",
               "verifier/verifier_v2.cpp", "lca/lca.cpp", "union_find/union_find.cpp"]
    bound_sources = set(sources + ["benchmark/complexity_witness/run_hash_collision.py"])
    for directory in ("common", "kkt", "verifier", "lca", "union_find"):
        bound_sources.update(str(p.relative_to(root)) for p in (root / directory).glob("*.hpp"))
    configurations = {
        "default": [],
        "prefix_composed_packed_eighth_fused": [
            "KKT_EXPERIMENT_RETAIN_PARALLEL", "KKT_EXPERIMENT_PACKED_MINIMUM",
            "KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP", "KKT_EXPERIMENT_EIGHTH_SAMPLING",
            "KKT_EXPERIMENT_COMPRESSED_QUERIES", "KKT_EXPERIMENT_DEPTH_QUERIES",
            "KKT_EXPERIMENT_PREFIX_LABEL_DEPTH", "KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS"],
    }
    metadata = {"purpose": "Untimed full-kkt correctness and exact public output bucket-node visits",
                "not_measured": ["wall time", "cache misses", "TLB misses"],
                "sdk": str(sdk), "original_header": str(header),
                "original_header_sha256": sha(header),
                "modified_header_sha256": hashlib.sha256(modified.encode()).hexdigest(),
                "instrumentation": "One increment in each of two unique-insertion bucket traversal loops",
                "source_sha256": {p: sha(root / p) for p in sorted(bound_sources)},
                "configurations": configurations, "commands": [], "executions": {},
                "records": [], "status": "incomplete"}
    metadata["compiler"] = subprocess.check_output(["/usr/bin/clang++", "--version"], text=True)
    def save_metadata():
        (args.output / "RESULTS.json").write_text(json.dumps(metadata, indent=2) + "\n")
    save_metadata()
    with tempfile.TemporaryDirectory(prefix="kkt-hash-witness-") as temporary:
        temp = Path(temporary)
        include = temp / "include"; include.mkdir()
        (include / "__hash_table").write_text(modified)
        counter = temp / "counter.hpp"
        counter.write_text("#pragma once\nnamespace kkt_hash_probe { inline unsigned long long unique_insert_visits = 0; }\n")
        for name, flags in configurations.items():
            binary = temp / name
            command = ["/usr/bin/clang++", "-std=c++17", "-O2", "-Wall", "-Wextra",
                       "-isysroot", str(sdk), "-I" + str(include), "-I" + str(root),
                       "-include", str(counter), "-DKKT_ENABLE_WORK_STATS",
                       '-DKKT_HASH_WITNESS_CONFIG="' + name + '"']
            command += ["-D" + flag for flag in flags]
            command += [str(root / p) for p in sources] + ["-o", str(binary)]
            metadata["commands"].append(command)
            build = subprocess.run(command, capture_output=True, text=True)
            (args.output / (name + ".build.stdout")).write_text(build.stdout)
            (args.output / (name + ".build.stderr")).write_text(build.stderr)
            metadata["executions"][name] = {"build_exit_code": build.returncode}
            if build.returncode:
                metadata["status"] = "build_failed"
            save_metadata()
            build.check_returncode()
            metadata["executions"][name]["binary_sha256"] = sha(binary)
            run = subprocess.run([str(binary)], capture_output=True, text=True)
            (args.output / (name + ".stdout.jsonl")).write_text(run.stdout)
            (args.output / (name + ".stderr")).write_text(run.stderr)
            metadata["executions"][name]["run_exit_code"] = run.returncode
            if run.returncode:
                metadata["status"] = "run_failed"
            save_metadata()
            run.check_returncode()
            records = [json.loads(line) for line in run.stdout.splitlines()]
            assert len(records) == 8
            metadata["records"].extend(records)
    metadata["status"] = "pass"
    save_metadata()
    print(json.dumps({"status": "pass", "cases": len(metadata["records"]),
                      "output": str(args.output)}))


if __name__ == "__main__":
    main()
