# Darwin clock-domain mismatch in completed fusion capture02

The original owner enforces **awake uptime**, while the native elapsed timer and V6 observation brackets include system sleep. The completed records expose that mismatch directly. Their historical PASS statuses remain unchanged: they passed the checks implemented at the time, but do not establish a 300-second suspend-inclusive elapsed deadline.

| Completed observation | Seconds |
| --- | ---: |
| Whole capture: Python monotonic duration | 404.568641 |
| First-to-last raw solver UTC span | 1,344.022227 |
| First-to-last explicit V6 raw-clock span, inner bound | 1,344.003400 |
| Child24 owner monotonic duration | 51.442282 |
| Child24 owner UTC duration | 991.600149 |
| Child24 first-to-last solver UTC span | 948.251424 |
| Child24 reference Hierarchy G2/1M warmup C++ steady elapsed | 943.891080 |
| Same warmup process CPU time | 3.583852 |
| Same warmup V6 raw-clock envelope | 943.891088–943.891109 |

`CLOCK_ARITHMETIC.json` independently reconstructs all 48 child and 144 call clock entries from closed raw output/receipts, binding all inputs. No experiment module was imported. The owner UTC-minus-uptime excess for child24 is 940.157867 seconds; this differs from the native warmup interval because launch/setup/cleanup and boundary positions differ.

## Exact source paths

The local diagnostic aliases `Clock=std::chrono::steady_clock` and leaves its original solver boundary unchanged. The **exact local observer itself calls `clock_gettime(CLOCK_MONOTONIC_RAW)`** before and after each V6 syscall. This second, explicit clock proves the long elapsed interval does not depend solely on assuming a particular libc++ implementation. CPU time is separately read with `CLOCK_PROCESS_CPUTIME_ID`; its small value is not an elapsed wall duration.

The installed SDK's `clock_gettime(3)` says `CLOCK_MONOTONIC_RAW` follows the sleep-including monotonic clock without frequency/time adjustments, while `CLOCK_UPTIME_RAW` excludes sleep and equals converted `mach_absolute_time`. The local `mach_time.h` states that `mach_continuous_time` advances during sleep. Apple's Libc source maps RAW to `mach_continuous_time` and UPTIME_RAW to `mach_absolute_time`. [Apple clock mapping](https://github.com/apple-oss-distributions/Libc/blob/main/gen/clock_gettime.c#L106).

The installed Python path resolves to Homebrew CPython3.14.5. Its matching upstream Apple branch implements monotonic with `mach_absolute_time` and timebase conversion, agreeing with root's observed `get_clock_info` string. The Python owner uses that domain at launch, each remaining-budget computation, native-exit check and final receipt; the paired controller also uses it for campaign duration/budget. `subprocess.wait` does not make the enclosing duration sleep-inclusive. [CPython3.14.5 clock implementation](https://github.com/python/cpython/blob/v3.14.5/Python/pytime.c#L1057).

The SDK libc++ header declares an out-of-line `steady_clock::now`; it does not contain the running dylib implementation. LLVM's Apple libc++ implementation uses `CLOCK_MONOTONIC_RAW`, explicitly selecting the sleep-including clock. This is implementation-source support, not a hash attestation of the host's dynamically loaded libc++. The exact observer RAW readings and their agreement with C++ elapsed independently establish the relevant behavior here. [LLVM libc++ Apple clock](https://github.com/llvm/llvm-project/blob/release/17.x/libcxx/src/chrono.cpp#L152).

## What explains the discrepancy

A UTC clock correction alone cannot produce the approximately944-second **raw continuous** interval, because RAW is not CLOCK_REALTIME and is unaffected by those adjustments. Ordinary process preemption, SIGSTOP or another busy process while the machine stays awake also leaves Mach absolute uptime advancing; those alone do not explain the roughly940-second UTC/uptime difference. System suspend is the source-supported explanation. Root additionally found a power log entry at08:01:06−0700 for `Dark Wake Thermal Emergency` sleep and08:16:48 DarkWake; that independently confirms a system sleep overlapping this warmup. The retained [power-log subset](/private/tmp/kkt-fused-boruvka-sleep-evidence01/pmset-sleep-events.txt) and its [read-only command provenance](/private/tmp/kkt-fused-boruvka-sleep-evidence01/PROVENANCE.json) are now hash-bound in EVIDENCE.json. The log records the stated sleep reason; it does not establish a temperature, hardware overheating cause, or cause of the earlier counted-rate change.

This does not explain the earlier counted-cycle/CPU-time regime discontinuity, nor prove that every clock anomaly has the same cause. The 48/144 solver outputs, certificates and raw counters remain retained evidence. They are not a clean continuous-timing campaign, and the original receipt cannot be advertised as a suspend-inclusive300-second bound. Do not subtract inferred sleep, replace the warmup, pool campaigns or rewrite historical statuses.

## Narrow forward repair

Use a separate, versioned owner adapter, preserving the old controllers and receipts. Read Darwin `CLOCK_MONOTONIC_RAW` for child **and campaign** deadlines. Preserve awake uptime as a separately named diagnostic, not `elapsed` interchangeably. Sample UPTIME_RAW before/after the continuous read: the interval `[C−U_after, C−U_before]` bounds the sleep-offset despite ordinary read scheduling. Compare successive offset bounds to the initial bound; a sufficiently separated increase means suspend, while a failed or overly wide bracket is unknown. Both conditions become sticky rejection with all raw samples retained.

Check before every launch, after every short owned wait, at observed native exit and again before success publication. Deadline expiry or detected suspend fails the child/campaign even if the child has already exited0. Cleanup still targets only the owned process group. A suspended machine cannot execute its watchdog: the truthful guarantee is rejection/owned cleanup when execution resumes, never a claim that a user process can act during thermal suspend. Final elapsed validation catches a process that runs/exits before the controller is rescheduled. Do not disable thermal controls or silently alter QoS/power policy.

The prepared module/tests will declare their sampling uncertainty/tolerance and use fake clocks/processes only for source fixtures. Existing frozen gates remain replayable under their original schema; new receipts must name the continuous backend and carry the additional samples/status. Root reviews before any capability check or execution.
