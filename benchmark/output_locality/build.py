#!/usr/bin/env python3
"""Build and check all whole-solver locality binaries; does not time them."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SELECTED = ["KKT_EXPERIMENT_RETAIN_PARALLEL", "KKT_EXPERIMENT_PACKED_MINIMUM",
            "KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP", "KKT_EXPERIMENT_EIGHTH_SAMPLING",
            "KKT_EXPERIMENT_COMPRESSED_QUERIES", "KKT_EXPERIMENT_DEPTH_QUERIES",
            "KKT_EXPERIMENT_PREFIX_LABEL_DEPTH", "KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS"]
SOURCES = ["benchmark/output_locality/main.cpp", "kkt/kkt.cpp",
           "verifier/verifier_v2.cpp", "lca/lca.cpp", "union_find/union_find.cpp"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bindings():
    files = set(SOURCES)
    for directory in ("kkt", "verifier", "lca", "union_find", "common", "benchmark"):
        files.update(str(p.relative_to(ROOT)) for p in (ROOT / directory).glob("*.hpp"))
    files.update(str(p.relative_to(ROOT)) for p in (ROOT / "benchmark/output_locality").glob("*.py"))
    files.add("benchmark/output_locality/PROTOCOL.md")
    return {p: sha(ROOT / p) for p in sorted(files)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binaries", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    assert "kkt_edge_ids" in (ROOT / "kkt/kkt.hpp").read_text(), "vector API not integrated yet"
    args.binaries.mkdir(parents=True, exist_ok=False)
    args.receipt.mkdir(parents=True, exist_ok=False)
    sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
    result = {"status": "incomplete", "source_sha256": bindings(), "builds": {},
              "sdk": sdk, "root": str(ROOT), "selected_macros": SELECTED,
              "compiler": subprocess.check_output(["/usr/bin/clang++", "--version"], text=True)}
    def save():
        (args.receipt / "BUILD.json").write_text(json.dumps(result, indent=2) + "\n")
    save()
    for config in ("default", "selected"):
        for kind in ("native", "work", "sanitizer"):
            name = config + "-" + kind
            binary = (args.binaries / name).resolve()
            compiler = "/opt/homebrew/opt/llvm/bin/clang++" if kind == "sanitizer" else "/usr/bin/clang++"
            command = ["/usr/bin/arch", "-arm64", compiler, "-std=c++17", "-Wall", "-Wextra", "-UNDEBUG",
                       "-isysroot", sdk, "-L" + sdk + "/usr/lib", "-I" + str(ROOT),
                       "-DKKT_LOCALITY_VECTOR_API", '-DKKT_LOCALITY_CONFIG="' + config + '"']
            if kind == "sanitizer":
                command += ["--driver-mode=g++", "-O1", "-g", "-fsanitize=address,undefined",
                            "-fno-sanitize-recover=all", "-fno-omit-frame-pointer"]
            else:
                command += ["-O3", "-march=native"]
            if kind == "work":
                command += ["-DKKT_ENABLE_WORK_STATS"]
            if config == "selected":
                command += ["-D" + macro for macro in SELECTED]
            command += [str(ROOT / p) for p in SOURCES] + ["-o", str(binary)]
            build = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
            (args.receipt / (name + ".build.stdout")).write_text(build.stdout)
            (args.receipt / (name + ".build.stderr")).write_text(build.stderr)
            record = {"command": command, "build_exit": build.returncode, "binary": str(binary)}
            result["builds"][name] = record
            save()
            if build.returncode:
                raise RuntimeError("build failed: " + name)
            record["binary_sha256"] = sha(binary)
            check = subprocess.run([str(binary), "--self-test"], cwd=ROOT, text=True, capture_output=True)
            (args.receipt / (name + ".self-test.stdout")).write_text(check.stdout)
            (args.receipt / (name + ".self-test.stderr")).write_text(check.stderr)
            record["self_test_exit"] = check.returncode
            save()
            if check.returncode:
                raise RuntimeError("self test failed: " + name)
            print(name + ": self-test passed", flush=True)
    assert bindings() == result["source_sha256"], "sources changed during build"
    result["status"] = "pass"
    save()


if __name__ == "__main__":
    main()
