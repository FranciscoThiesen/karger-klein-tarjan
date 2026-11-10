# Current-vector whole-solver hardware refresh

Declared before native campaign release, 9 November 2026. This closes the bounded
refresh proposed in `docs/output-refinement/COMPLETION_CRITERIA.md`. It is an
execution-cost diagnosis of one fixed implementation, not an optimization or a
new competition among MST algorithms. No result depends on obtaining a particular
Google Benchmark fit.

## Frozen computation

Production revision: `5e0f009166cddae3f6bbecfc43c71ac0c6850725`. Use the current
`kkt_edge_ids` vector API with solver seed 42. The selected macros are retained
parallel edges, packed minima, composed maps, eighth sampling, compressed queries,
depth queries, prefix-label depth and fused two-round contraction, exactly the
baseline policy in the preceding map-width experiment. No narrow-map policy,
degree preprocessor or edge-view macro is enabled. Assertions remain enabled.

Inputs are `leaf_hierarchy4`, `leaf_shuffled4` and `random_32`, each at 16,384,
65,536, 262,144 and 1,048,576 vertices, with graph seeds 19000013 and 19000043.
All have `m=32n`, distinct weights and dense unique IDs. They are the existing
fixture generators, not application datasets. The matrix has 24 distinct inputs.
Report `N=n+m`. Different historical configurations, densities, sampler seeds and
output contracts remain separate evidence.

Native Apple Clang arm64, separately instrumented work, and native LLVM
ASan/UBSan builds use a frozen source snapshot. Record compiler/SDK identity,
effective flags, source hashes, executable architecture and hashes. Native
timing requires passing exact independent Kruskal/DSU checks, input-preservation
checks, signed-ID/weight and disconnected/sparse correctness fixtures. No old
object or binary is reused. Production code itself is not modified.

## One solver, two observation modes

Each native child owns one input and runs the same solver in `observed` and
`plain` modes. The solver, result contract and inner clock interval are identical.
Only observed calls take raw `proc_pid_rusage(..., RUSAGE_INFO_V6, ...)` snapshots
outside that interval. There is no work/phase instrumentation or allocation hook
in this binary. Input generation, oracle construction and validation are outside
timing. Internal allocation, copying and temporary destruction are included;
returned-vector destruction is excluded equally, matching the preceding study.

Per case: one warmup in each mode, then six paired rounds, three observed/plain
and three plain/observed. The opposite campaign reverses the case schedule and
mode order. Retain every observation and each mode's raw range. There are 14
recorded solves per case, 672 across both campaigns: 96 warmups and 576 measured
solves. Warmups are reported but excluded from aggregates. Identical same-envelope
no-op observations before and after each case provide additional context about
observation cost. They are not subtracted and are not asserted to be an upper
bound on observer effects or hardware-state changes.

Timing calls retain process CPU, steady wall and continuous-clock endpoints.
Reject clock discrepancies exceeding 10 ms plus 1% of wall elapsed time. Record
the child PID and match it with every counter observation. Retain failed or
partial captures with their failure reason; never silently retry, trim or replace
observations. Use new output directories for distinct attempts.

## Counter validity and meaning

Verify current native V6 availability before campaign release. Do not substitute
a lower counter flavor, synthetic count or guessed event on failure. Preserve
return status/errno, process UUID/start/exit identity, Mach timebase and both raw
snapshots. Check monotonicity within and between observations and P-subset bounds
on both cumulative fields and deltas. Substantive solves require positive total
instruction and cycle deltas. No-ops may have zero deltas; they still require
identity, monotonicity, timebase and subset checks.

These are task/all-thread counters, including counted kernel execution. P fields
are subsets, not proof of affinity or exclusive cache ownership. Time fields are
Mach ticks and require the recorded timebase conversion. The counter envelope
contains the inner clocks and small surrounding work. Report that scope and the
snapshot-call durations; do not claim globally simultaneous event/time samples.
Do not interpret cycles/CPU-nanoseconds as a measured physical clock frequency.

Record host model, architecture, CPU/memory geometry, load and available activity
observations before/after each campaign. Caffeinate prevents idle sleep but does
not establish quietness, frequency, placement or thermal control. Other sessions
are not stopped. This is not a certified idle-host experiment. No cache/TLB miss
rate, stall percentage or bandwidth-saturation claim follows from V6 counts.

## Analysis declared before results

For each input, campaign and mode, retain all six measured calls and summarize
their sums, medians and full ranges. For observed calls, compute coherent ratios
from the SAME summed measurements: instructions/N, cycles/instruction, cycles/N,
CPU/N, wall/N and cycles/CPU. Normalize per-call quantities by the number of calls.
Also report P instruction/cycle/time fractions and kernel-time fraction.

The accounting identity is

`CPU/N = (instructions/N) * (cycles/instruction) / (cycles/CPU)`.

It is an arithmetic identity for these observations, not evidence that any one
factor is a physical cause. Do not multiply separately aggregated medians. Export
exact rational values and readable decimals. Apply the same coherent construction
to adjacent-size and 16K-to-1M growth factors for every family/seed, keeping the
two campaigns separate. Report observed/plain clock ratios as an observer-effect
control, without corrections or an assumed overhead-free measurement.

For the bounded follow-up decision, a repeatable endpoint instruction increase
means instructions/N rises by MORE THAN 5% from 16K to 1M for the same family/seed
in BOTH campaign orders. Five percent is a predeclared diagnostic tolerance, not
a significance test or a proof of asymptotic linearity. All intermediate growth,
decreases, order disagreements and raw ranges remain visible. If this trigger
fires, inspect the corresponding logical-work fields in one bounded follow-up;
do not begin an unrestricted optimization search or select a favorable fit range.
If clocks/counter validity fails, repair the measurement boundary and retain the
failed attempt before interpreting results.

A separate 24-input work run records all existing logical counters with no timing
claim. Match inputs, ordered results and production-source identity to the native
run. Where applicable, independently compare these fields with the preceding
map-width baseline on the same generator, graph seed and solver seed. This is
an equivalence check, not permission to pool historical timing observations.

An independent checker must reconstruct raw schedules, hashes, counter deltas,
coherent ratios, growth, observer comparisons and all declared screens without
importing the primary analyzer. Completion is that checked decomposition plus
an explicit interpretation of unassigned costs and applicability. The current
Lean proof and the original paper are not changed by this experiment.
