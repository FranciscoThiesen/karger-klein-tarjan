# Independent tiny-gate query-count review

**SOURCE PASS; no imports, tests, builds, native runs or installation.**
PREPARATION.json SHA-256
`6a965c79d716fa93362f3f6d889f598a6c408289a812571f7e1c2f8db1095a98`.
All eight prepared-file hashes, three installed-before hashes, four unchanged
source hashes and eight preserved failed-attempt hashes were rechecked.

The observed second attempt has checksum256 equal to expected256, wall_ns0,
and cpu_ns1000. The original strict predicate correctly rejected it. This
establishes the failing value, not a specific underlying clock/hardware cause.
Both original failures remain failed and preserved.

The complete change is exactly: H2 smoke qbits8 to16; its matching protocol
count256 to65536; and two test assertions pinning H2/H10 gate dimensions and
all full H22 dimensions. The rest of parser.py, including all raw-row validators,
is byte-identical. The standalone C++ diagnostic, actual query loop, controller,
production header and success predicate are unchanged. No test or rejected
condition is removed. The larger checksum and fixed pair-buffer size are already
derived from qbits by the producer/parser;65536 is within the existing8..20
query-bit domain. H2 still uses two distinct leaf endpoints and the same query
path. Native/sanitizer stream joins remain required for the new count.

H10 remainsQ4096 and the full H22 campaign remainsQ1048576, four seed/order
processes,15 widths and480 rows. The correctness gate still has four children
and32 records; only the number of actual queries per H2 record increases.
Gate timing remains excluded from performance claims. Increasing this tiny
correctness workload is a sound response to its measured zero interval and
does not weaken the benchmark or permit zero duration. A positive rerun is not
assumed. Root must bind the new source inventory, fresh-build and rerun the
complete gate, retaining any subsequent failure.
