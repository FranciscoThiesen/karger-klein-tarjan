"""Audit root filter decisions on the two archived discovery graphs at each size."""
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FRONTIER = ROOT / "benchmark/all_solver_frontier"
ARCHIVE = ROOT / "benchmark/results/all-solver-frontier-2026-11-15"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(temp, archive):
    receipt = json.load(archive.extractfile("trace-build01/BUILD.json"))
    for filename, expected in receipt["source_sha256"].items():
        if Path(filename).suffix in (".hpp", ".cpp") and digest(ROOT / filename) != expected:
            raise ValueError(f"Archived trace source changed: {filename}")
    text = (ROOT / "kkt/kkt.cpp").read_text()
    anchor = "    problem G_remaining = remove_isolated_vertices("
    if text.count(anchor) != 1:
        raise ValueError("Expected one instrumentation site")
    call = "    root_filter_audit::observe(G, H, kkt_h_result, heavy_marks, relevant_edges);\n"
    instrumented = temp / "kkt_root_filter.cpp"
    instrumented.write_text('#include "benchmark/all_solver_frontier/root_filter_audit.hpp"\n'
                            + text.replace(anchor, call + anchor))
    sources = [FRONTIER / "trace.cpp", instrumented, ROOT / "verifier/verifier_v2.cpp",
               ROOT / "lca/lca.cpp", ROOT / "union_find/union_find.cpp", ROOT / "kruskal/kruskal.cpp"]
    flags = [flag for flag in receipt["flags"] if not flag.startswith("-I")]
    flags += ["-I" + str(ROOT), "-I" + str(ROOT / "kkt")]
    expected_version = archive.extractfile("build01/compiler-version.stdout").readline().decode().strip()
    version = subprocess.check_output([*flags[:3], "--version"], text=True).splitlines()[0]
    if version != expected_version:
        raise ValueError(f"Expected {expected_version}, got {version}")
    sdk = subprocess.check_output(
        ["/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True).strip()
    flags[flags.index("-isysroot") + 1] = sdk
    binary = temp / "root-filter"
    subprocess.run([*flags, *sources, "-L" + sdk + "/usr/lib", "-Wl,-stack_size,0x20000000",
                    "-o", binary], check=True)
    return binary


def observe(binary, archive, n):
    member = "trace.jsonl" if n == 262144 else f"trace-n{n}.jsonl"
    baseline = [json.loads(line) for line in archive.extractfile(member)]
    capture = subprocess.check_output([binary, "--n", str(n)], text=True)
    rows = [json.loads(line) for line in capture.splitlines()]
    if [row for row in rows if row["type"] != "root_filter_audit"] != baseline:
        raise ValueError(f"Changed trace, input identity, sampled work, or certified output at n={n}")
    cases = []
    for i, row in enumerate(rows):
        if row["type"] != "root_filter_audit":
            continue
        complete = rows[i + 1]
        if complete["type"] != "kkt_complete" or not complete["oracle"]:
            raise ValueError("Root audit must precede a certified KKT result")
        work = complete["work"]
        if (row["post_contraction_vertices"], row["post_contraction_edges"]) != (
                work["root_after_two_vertices"], work["root_after_two_edges"]):
            raise ValueError("Root dimensions differ from the timed algorithm's companion trace")
        keys = ("family", "n", "density", "graph_seed", "solver_seed", "graph_fingerprint",
                "mst_fingerprint")
        cases.append({**{key: complete[key] for key in keys},
                      **{key: value for key, value in row.items() if key != "type"}})
    if [case["family"] for case in cases] != ["leaf_distance4", "leaf_shuffled4"]:
        raise ValueError("Expected one root audit for each twin")
    return cases


def main():
    bundle = ARCHIVE / "evidence.tar.gz"
    if digest(bundle) != json.loads((ARCHIVE / "EVIDENCE.json").read_text())["sha256"]:
        raise ValueError("Archive digest differs from tracked evidence manifest")
    with tarfile.open(bundle) as archive, tempfile.TemporaryDirectory() as directory:
        binary = build(Path(directory), archive)
        cases = [row for n in (4096, 16384, 65536, 262144) for row in observe(binary, archive, n)]
    print(json.dumps({"schema": "kkt_root_filter_audit_v1", "timed": False,
                      "all_original_trace_rows_match": True, "cases": cases}, indent=2))


if __name__ == "__main__":
    main()
