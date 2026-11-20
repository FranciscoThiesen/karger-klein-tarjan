"""Exact mean edge volume for uniform chords in the ordered leaf_distance4 generator.

Run with Python 3, using the tracked evidence archive. No timed solver calls.
"""
from fractions import Fraction
from itertools import combinations
from math import comb
from pathlib import Path
import json
import tarfile

RESULTS = Path(__file__).resolve().parents[1] / "results/all-solver-frontier-2026-11-15"


def expected_rounds(core_size, chords):
    """Return input edge counts after the stars contract, one per dyadic core round."""
    assert core_size >= 4 and core_size.bit_count() == 1
    pool = comb(core_size, 2) - (core_size - 1)
    assert 0 <= chords <= pool
    inclusion = Fraction(chords, pool)
    result = []
    width = 1
    while width < core_size:
        backbone = core_size // width - 1
        crossing_pairs = core_size * (core_size - width) // 2
        result.append(backbone + inclusion * (crossing_pairs - backbone))
        width *= 2
    return result


def check_small_example():
    q = 8
    path = [(i, i + 1) for i in range(q - 1)]
    pool = [edge for edge in combinations(range(q), 2) if edge not in path]
    counts = [0, 0, 0]
    for chords in combinations(pool, 3):
        edges = path + list(chords)
        for level in range(len(counts)):
            counts[level] += sum(u >> level != v >> level for u, v in edges)
    assert [Fraction(x, comb(len(pool), 3)) for x in counts] == expected_rounds(q, 3)


def main():
    check_small_example()
    print("vertices,logical_expected_per_edge,logical_observed_per_edge,"
          "fused_expected_per_edge,fused_observed_per_edge")
    with tarfile.open(RESULTS / "evidence.tar.gz") as archive:
        for n in [4096, 16384, 65536, 262144]:
            name = "trace.jsonl" if n == 262144 else f"trace-n{n}.jsonl"
            rows = [json.loads(line) for line in archive.extractfile(name)]
            assert rows[-1]["type"] == "trace_complete"
            result = next(row for row in rows if row["type"] == "continuation_complete"
                          and row["family"] == "leaf_distance4" and row["arm"] == "retained_fused")
            m = 16 * n
            core = expected_rounds(n // 4, m - n + 1)
            assert len(core) + 1 == result["logical_rounds"]
            values = [(m + sum(core)) / m, result["logical_round_input_edges_sum"] / m,
                      (m + sum(core[1::2])) / m, result["explicit_call_input_edges_sum"] / m]
            print(n, *(format(float(value), ".6f") for value in values), sep=",")


if __name__ == "__main__":
    main()
