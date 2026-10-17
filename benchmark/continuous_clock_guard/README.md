# Continuous elapsed deadlines and suspend rejection

This is a new, opt-in owner adapter and launch entrypoint. Historical owners, recipes, receipts and raw results remain unchanged. Importing the module reads no clocks and starts no child. Independent source review and 16 fake-clock/process tests passed. Three immediate clock reads confirmed backend availability. A single owned `/usr/bin/true` command also passed through the installed entrypoint, including verified group exit. No real-suspension or graph-performance run has been performed with this guard. See the [validation report](../../docs/continuous-clock-guard/RESULTS.md).

The completed [clock-domain audit](../results/fused-boruvka-rusage-2026-10-17/clock-domain-audit01/NOTE.md) explains the concrete failure: a thermal sleep recorded by `pmset` lay inside a native warmup, while the old Python uptime watchdog excluded most of that interval. The new receipt distinguishes `validation` (owned lifecycle/guard result) from `timing_quality`. `timing_quality_rejected` never rewrites an older arithmetic or ownership PASS.

## Defined clocks and limits

`continuous_guard.py` reads Darwin `CLOCK_UPTIME_RAW` (8), then `CLOCK_MONOTONIC_RAW` (4), then UPTIME_RAW again. RAW includes sleep; UPTIME_RAW excludes it. UTC is context only. There is no fallback to Python monotonic, UTC, an unrecognized platform or a missing clock. Partial failures are retained.

For a sample `(U_before,C,U_after)`, the sleep-offset interval is `[C−U_after,C−U_before]`. The current-minus-initial interval bounds changes without interpreting ordinary read scheduling as sleep. The operational suspend tolerance is **1 ms**. If the lower growth bound exceeds 1 ms, the sample reports `suspend_detected`. If the interval straddles that threshold, it reports `suspend_classification_unknown`. A bracket wider than **100 microseconds**, invalid types, unavailable reads or clock regression also rejects the campaign. The width limit is one tenth of the tolerance, leaving comparison margin; neither number is a hardware guarantee. These conservative choices may reject a heavily scheduled observer. They do not establish that no sub-tolerance sleep occurred.

Every child deadline and campaign deadline comparison uses RAW nanoseconds. The owner checks before launch, before/after each wait (at most two awake seconds), after each resource observation, at observed native exit, after cleanup and before receipt publication. The sequence also checks its final campaign boundary. Deadlines use `elapsed >= budget` as rejection. A zero exit first observed after expiry is rejected. A shared guard spans gaps between children, so a sleep between two processes prevents the second launch. Clock rejection is sticky; any child failure also stops the new sequence.

A userspace observer cannot run while the machine sleeps. The guarantee is rejection and owned cleanup **after execution resumes**, plus a final check for a child that exited before the observer ran again. The inherited libproc sampler/TERM/KILL cleanup keeps its original short awake-time waits and ownership checks; its elapsed time is included in the new final continuous check. Those internal waits are not advertised as suspend-inclusive guarantees. Unknown group exit still sets the inherited launch-block flag. A known exited child with rejected timing is not falsely called a still-running native process.

This guard does not prove host quietness, fixed frequency/core placement, no thermal throttling, continuous RSS coverage, or valid solver results. It changes no power, QoS, pinning, sleep assertion or thermal-control policy. No previous CPI growth or counted-rate change is explained merely by the discovered sleep.

## Effective new recipe use

`guarded_recipe.py` is the explicit new launch entrypoint. It verifies a root-reviewed recipe digest, guard/entrypoint/owner hashes, canonical native-input hashes, finite commands and the existing owner import closure. It uses one `ClockGuard` through `run_sequence`; it never calls the old `run_owned` or monkeypatches its clocks. Defaults and hard entrypoint caps are at most 48 children, 300 seconds/12 GiB per child, 7200 continuous seconds per campaign. Each command has its own explicit timeout/RSS cap. Source/input hashes are rechecked before and after each child.

`HELD_RECIPE.json` is deliberately **not executable**: `released:false`, no commands or native hashes. For a future reviewed use, copy it to a new recipe, declare the complete finite command inventory and all executable/input hashes, set `released:true` only after root review, then use the exact SHA below. Preserve the held template. This entrypoint validates ownership and timing quality only; a benchmark-specific caller must retain its workload, certificate, raw-row and correctness gates, and adopt the **new** receipt schema rather than feeding it to an old validator.

```sh
/usr/local/opt/python@3.14/bin/python3.14 benchmark/continuous_clock_guard/guarded_recipe.py --recipe /absolute/reviewed-new-recipe.json --recipe-sha256 <exact-reviewed-sha256> --output /absolute/fresh-output
```

Run that future command from the repository root. It is not a release or a command executed here. The entrypoint's owner path and pins bind the recorded fusion worktree; moving it requires a newly reviewed binding. A future campaign may call `run_sequence(base, commands, new_output, campaign_seconds)` directly after its existing source/build/certificate admission; all children must share that one call/guard. The standalone entrypoint runs in a fresh interpreter, avoiding prior bare-module import identity collisions.

To run the pure tests from the repository root:

```sh
cd benchmark/continuous_clock_guard
/usr/local/opt/python@3.14/bin/python3.14 -B -m unittest -v test_continuous_guard.py
```

Those fixtures fake clock reads, Popen, signals, resource observations and cleanup. They cover suspend/unknown stickiness, bracket ambiguity, partial/malformed/regressing clocks, UTC adjustment independence, exact continuous child/campaign expiry, zero late exit, cleanup/publication rejection, all-unknown summaries, unknown ownership, nonzero exit, between-child suspension preventing launch, and late campaign publication after a successful child. No solver or real child is required.

The resulting child receipts contain exact clock samples, continuous boundaries, the campaign origin, policy thresholds, owned cleanup, raw stdout/stderr hashes and resource observations. `continuous-campaign.json` retains the entire clock stream and final status even if every clock read is unavailable. Failed attempts and their outputs are retained; no row filtering or time subtraction occurs. Sample acceptance ends at the final pre-publication observation; archive/file-write latency after that observation is not a newly claimed monitored native interval.
