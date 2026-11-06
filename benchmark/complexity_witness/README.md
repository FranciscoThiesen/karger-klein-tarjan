# A real complexity failure at the public output boundary

This is an **untimed operation-count witness**, not a performance comparison.
It uses the unmodified KKT sources at research revision
`1bafb951d508ec43d309efe30159806fa3f0efdc`, with the default configuration and the
opt-in prefix/composed/packed/eighth/fused configuration. Both produce the exact
MST on every case.

Run on macOS with the matching Apple Clang and SDK:

```sh
python3 benchmark/complexity_witness/run_hash_collision.py \
  --output /tmp/kkt-hash-witness-new-run
```

The output directory must not already exist. The runner copies the installed
libc++ `__hash_table` into a temporary directory and inserts one counter
increment into each of its two unique-insertion bucket traversal loops. It
checks that each expected source fragment occurs exactly once and fails if the
SDK layout differs. It does not modify the installed SDK or production code.
The commands, compiler, source/header hashes, stdout, and stderr are retained.
The temporary header and binaries are deleted after execution.

## Construction

Let `k` be the number of star edges, so `n=k+1` and `m=k`. First call
`std::unordered_set<int>::reserve(k)` to observe the implementation's bucket
count `b`. Assign distinct positive edge weights and unique IDs
`0,b,2b,...,(k-1)b`. These graphs are connected, loop-free, and have distinct
weights and IDs. Their unique MST is the entire star. The dense-ID twin changes
only IDs to `0,1,...,k-1`.

The installed libc++ has identity integer hashing. All bucket-multiple IDs map
to bucket zero. The public `kkt()` wrapper reserves `k` elements and inserts the
selected IDs into a default `unordered_set<int>`. Its `j`th insertion walks
`j-1` existing nodes to establish uniqueness. The exact total is

\[
  \sum_{j=0}^{k-1}j = \frac{k(k-1)}2.
\]

The witness counts the actual instrumented library-loop iterations, not equality
calls: libc++ can skip equality checks when cached full hashes differ even when
the keys occupy the same bucket. Dense IDs occupy distinct buckets here and
cause zero existing-node visits.

## Retained result

[The machine-readable result](results/hash-collision-attempt02/RESULTS.json)
contains 16 successful cases. Both configurations gave exactly these results:

| Star edges `k` | Dense-ID node visits | Bucket-multiple-ID node visits | Contraction edge visits, either ID layout |
| ---: | ---: | ---: | ---: |
| 1,024 | 0 | 523,776 | 1,024 |
| 2,048 | 0 | 2,096,128 | 2,048 |
| 4,096 | 0 | 8,386,560 | 4,096 |
| 8,192 | 0 | 33,550,336 | 8,192 |

Each solve makes one contraction, no sampling calls, and no verifier calls.
Contraction vertex visits are `4k+4`; initialized slots are `2k+2`.
The witness compares the relevant contraction, materialization, and allocation
counters between ID layouts; it does not assert a bytewise comparison of all
65 counters. The earlier [attempt01](results/hash-collision-attempt01/RESULTS.json)
gave the same values; attempt02 adds binary hashes, explicit build/run statuses,
and all participating production header hashes to the receipt.
`hash_insert_items` reports only `k`, hiding the quadratic library work. The
existing counter documentation explicitly excludes collision probes; this
witness demonstrates why those counters are not a complete cost semantics.

## Scope

This establishes a concrete failure of a **generic arbitrary-ID linear-time
claim for the public hash-set wrapper**. The API header already qualifies its
complexity with constant-time hash-table operations; this family violates that
extra assumption. It is not a failure of KKT's graph sampling theorem and is not
specific to laptops. The finite tests stay within signed 32-bit IDs; in a
growing word-RAM family these IDs require only `O(log k)` bits, with a factor-two
larger bit length than dense IDs.

It **does not explain the observed `N log N` fit on the existing dense-ID graph
benchmarks**. Those IDs lie in a bounded dense range relative to the reserved
bucket count, so these huge collision chains cannot occur there. No wall time,
cache miss, TLB miss, or CPU-cycle claim is made by this witness.

The internal algorithm already produces a vector of selected edge IDs. A
separate vector-returning API would expose that result without the hash-table
assumption. Keeping the old set-returning wrapper would preserve compatibility,
but its stronger generic complexity claim would still need the qualification.
Changing benchmark return contracts must be reported separately from algorithm
improvements; this witness does not change any benchmark.
