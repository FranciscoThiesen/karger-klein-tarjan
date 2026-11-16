#!/usr/bin/env python3
"""Build current frontier solvers with provenance; never run solver binaries."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
COMPILER = "/usr/bin/clang++"
SANITIZER_COMPILER = "/opt/homebrew/opt/llvm/bin/clang++"
MACROS = [
    "KKT_EXPERIMENT_RETAIN_PARALLEL",
    "KKT_EXPERIMENT_PACKED_MINIMUM",
    "KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP",
    "KKT_EXPERIMENT_EIGHTH_SAMPLING",
    "KKT_EXPERIMENT_COMPRESSED_QUERIES",
    "KKT_EXPERIMENT_DEPTH_QUERIES",
    "KKT_EXPERIMENT_PREFIX_LABEL_DEPTH",
    "KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS",
]
SOURCES = [
    "benchmark/all_solver_frontier/main.cpp",
    "kkt/kkt.cpp",
    "verifier/verifier_v2.cpp",
    "lca/lca.cpp",
    "union_find/union_find.cpp",
    "kruskal/kruskal.cpp",
    "prim/prim.cpp",
    "boruvka/boruvka.cpp",
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_manifest():
    """Hash local includes, including inactive conditional branches."""
    paths = set()

    def visit(path):
        path = path.resolve()
        path.relative_to(ROOT)  # Reject a local include outside the checkout.
        if path in paths:
            return
        data = path.read_text()
        paths.add(path)
        for include in re.findall(r'^\s*#\s*include\s*"([^\"]+)"', data, re.MULTILINE):
            target = path.parent / include
            if not target.is_file():
                target = ROOT / include
            visit(target)

    for source in SOURCES:
        visit(ROOT / source)
    paths.add(Path(__file__).resolve())
    return {str(path.relative_to(ROOT)): sha(path) for path in sorted(paths)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--products", type=Path, default=ROOT / ".build/all_solver_frontier")
    parser.add_argument("--receipt", type=Path, required=True,
                        help="New directory for BUILD.json and compiler/linker logs")
    parser.add_argument("--kinds", nargs="+", choices=("native", "sanitizer"),
                        default=["native", "sanitizer"])
    args = parser.parse_args()
    products, receipt = args.products.resolve(), args.receipt.resolve()
    if products == receipt or products in receipt.parents or receipt in products.parents:
        parser.error("products and receipt must be separate, non-nested directories")
    if products.exists() or receipt.exists():
        parser.error("products and receipt directories must both be new")
    if len(set(args.kinds)) != len(args.kinds):
        parser.error("build kinds must be distinct")
    inputs = source_manifest()  # Fail before creating outputs if sources are missing.
    products.mkdir(parents=True)
    receipt.mkdir(parents=True)
    metadata = {
        "schema": "kkt_all_solver_frontier_build_v1",
        "status": "incomplete",
        "source_root": str(ROOT),
        "source_snapshot": False,
        "source_sha256": inputs,
        "sources": SOURCES,
        "macros": MACROS,
        "assertions_enabled": True,
        "linked_main_thread_stack_bytes": 512 * 1024 * 1024,
        "solver_validation": "not_run_by_build_script",
        "builds": {},
    }

    def save():
        (receipt / "BUILD.json").write_text(json.dumps(metadata, indent=2) + "\n")

    def unchanged():
        if source_manifest() != inputs:
            raise RuntimeError("build inputs changed; discard this build for measurement")

    def run_logged(command, stem, record):
        entry = {"command": command, "cwd": str(ROOT)}
        record.setdefault("commands", []).append(entry)
        save()
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        out, err = receipt / (stem + ".stdout"), receipt / (stem + ".stderr")
        out.write_text(result.stdout)
        err.write_text(result.stderr)
        entry.update(exit_code=result.returncode, stdout=out.name, stderr=err.name,
                     stdout_sha256=sha(out), stderr_sha256=sha(err))
        save()
        if result.returncode:
            raise RuntimeError(f"{stem} failed with exit {result.returncode}; see {err}")
        return result.stdout.strip()

    save()
    try:
        metadata["git_revision"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        metadata["git_status"] = subprocess.check_output(
            ["git", "status", "--porcelain=v1"], cwd=ROOT, text=True).splitlines()
        metadata["sdk"] = run_logged(["/usr/bin/xcrun", "--show-sdk-path"], "sdk", metadata)
        metadata["compiler_version"] = run_logged(
            ["/usr/bin/arch", "-arm64", COMPILER, "--version"], "compiler-version", metadata)
        common = ["/usr/bin/arch", "-arm64", COMPILER, "--driver-mode=g++",
                  "-std=c++17", "-Wall", "-Wextra", "-UNDEBUG", "-isysroot", metadata["sdk"],
                  "-I" + str(ROOT), "-I" + str(ROOT / "kkt")]
        common += ["-D" + macro for macro in MACROS]
        for kind in args.kinds:
            unchanged()
            directory = products / kind
            directory.mkdir()
            flags = list(common)
            if kind == "sanitizer":
                flags[2] = SANITIZER_COMPILER
                flags += ["-O1", "-g", "-fsanitize=address,undefined",
                          "-fno-sanitize-recover=all", "-fno-omit-frame-pointer"]
            else:
                flags += ["-O3", "-march=native"]
            record = {"status": "incomplete", "flags": flags,
                      "timing_eligible": kind == "native", "objects": {}}
            metadata["builds"][kind] = record
            record["compiler_version"] = run_logged(
                flags[:3] + ["--version"], kind + "-compiler-version", record)
            objects = []
            for index, source in enumerate(SOURCES):
                unchanged()
                obj = directory / (str(index) + ".o")
                dep = directory / (str(index) + ".d")
                command = flags + ["-MMD", "-MF", str(dep), "-c", str(ROOT / source), "-o", str(obj)]
                run_logged(command, f"{kind}-{index:02d}-compile", record)
                dep_copy = receipt / f"{kind}-{index:02d}.d"
                dep_copy.write_bytes(dep.read_bytes())
                record["objects"][source] = {
                    "path": str(obj), "sha256": sha(obj),
                    "dependencies": dep_copy.name, "dependencies_sha256": sha(dep_copy),
                }
                objects.append(obj)
            binary = directory / "all-solver-frontier"
            link = flags + [str(obj) for obj in objects] + [
                "-L" + metadata["sdk"] + "/usr/lib", "-Wl,-stack_size,0x20000000",
                "-o", str(binary)]
            run_logged(link, kind + "-link", record)
            file_format = run_logged(["/usr/bin/file", str(binary)], kind + "-file", record)
            if "arm64" not in file_format or "x86_64" in file_format:
                raise RuntimeError(f"unexpected binary architecture: {file_format}")
            record.update(status="built", binary=str(binary), binary_sha256=sha(binary),
                          binary_format=file_format)
            unchanged()
            save()
            print(f"{kind}: built {binary}; solver validation not run", flush=True)
        unchanged()
        metadata["status"] = "pass"
        metadata["scope"] = "Build and source identity only; correctness gates and measurements are separate."
        save()
    except BaseException as error:
        metadata["status"] = "failed"
        metadata["error"] = f"{type(error).__name__}: {error}"
        save()
        raise


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
