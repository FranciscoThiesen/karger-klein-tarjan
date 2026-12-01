#!/bin/sh
# Fetch the third-party reference implementations used as external baselines
# by fkkt_bench. Nothing is vendored: sources land in .build/external (ignored
# by Git) at pinned revisions.
#
#   PBBS (Problem Based Benchmark Suite), MIT licence
#     benchmarks/minSpanningForest/bench/serialMST.C   serial filter-Kruskal
#   ParlayLib (PBBS's pinned submodule), MIT licence
#     examples/filter_kruskal.h                        filter-Kruskal example
set -eu
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
DEST="$ROOT/.build/external/pbbsbench"
PBBS_REV=3932578095bb73a2b5dbf8102ed5ebe3f5041b19
if [ ! -d "$DEST/.git" ]; then
    mkdir -p "$DEST"
    git -C "$DEST" init -q
    git -C "$DEST" remote add origin https://github.com/cmuparlay/pbbsbench.git
fi
git -C "$DEST" fetch -q --depth 1 origin "$PBBS_REV"
git -C "$DEST" checkout -q FETCH_HEAD
git -C "$DEST" submodule update -q --init --depth 1 parlaylib
echo "pbbsbench $(git -C "$DEST" rev-parse HEAD)"
echo "parlaylib $(git -C "$DEST/parlaylib" rev-parse HEAD)"
