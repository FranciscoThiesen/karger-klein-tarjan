# Darwin clocks and the interrupted fusion campaign

Darwin's two raw monotonic clock families differ during **system sleep**. The saved fusion02 evidence therefore cannot support an elapsed-wall deadline claim merely because its Python monotonic receipts passed. Arithmetic validation and successful process cleanup remain recorded; timing quality is rejected separately. No historical receipt or measurement was modified.

| Interface | Darwin source behavior |
|---|---|
| `mach_absolute_time()` / `CLOCK_UPTIME_RAW` | Monotonic uptime ticks; excludes system sleep. |
| `mach_continuous_time()` / `CLOCK_MONOTONIC_RAW` | Monotonic elapsed ticks including system sleep. |
| `CLOCK_REALTIME` / `gettimeofday` | Calendar time; may be set or adjusted. |
| `CLOCK_PROCESS_CPUTIME_ID` | CPU time charged to the process, not elapsed waiting or sleep. |

Apple's [clock_gettime implementation](https://github.com/apple-oss-distributions/Libc/blob/main/gen/clock_gettime.c), lines 107–115, directly maps the two raw clocks to continuous and absolute Mach time. Its [manual](https://github.com/apple-oss-distributions/Libc/blob/main/gen/clock_gettime.3), lines 61–93, distinguishes calendar, raw, uptime and CPU clocks; the raw monotonic clock is unaffected by clock frequency/time adjustments. “Frequency adjustment” here concerns clock discipline, not CPU core operating frequency. Absolute origins must not be compared across clock domains.

Apple's [Mach header](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/mach/mach_time.h), lines 51–70, explicitly distinguishes the sleep behavior. The [XNU implementation](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/kern/clock.c), lines 1608–1627, uses the continuous hardware clock where available or adds accumulated sleep time to absolute time. Its wake accounting at lines 1115–1128 reconciles these domains. These sources support the API semantics; they are not an attestation of every build option in the running kernel.

The [CPython 3.14 source](https://github.com/python/cpython/blob/v3.14.0/Python/pytime.c), lines 1068–1080, uses `mach_absolute_time()` on Apple. Root's saved `PROVENANCE.json` independently records the actual interpreter reporting that backend for both monotonic and performance clocks. Current [libc++ chrono.cpp](https://github.com/llvm/llvm-project/blob/main/libcxx/src/chrono.cpp), lines 154–166, uses `CLOCK_MONOTONIC_RAW` for Apple `steady_clock`. The deliberate switch to include sleep is documented in [LLVM D74341](https://reviews.llvm.org/D74341). This review did not probe or disassemble the installed libc++ implementation; the local binary/source join remains a separate check.

The bound `CLOCK_DOMAIN_ARITHMETIC.json` independently recomputes the following from complete saved capture02 data:

| Recorded interval | Seconds |
|---|---:|
| Campaign Python monotonic | 404.568640833 |
| First solver UTC start through last solver UTC end | 1344.022227000 |
| Child24 owner monotonic | 51.442282250 |
| Child24 owner UTC | 991.600149000 |
| Child24 three solver calls' UTC span | 948.251424000 |
| Child24 warmup C++ steady wall | 943.891080291 |
| Child24 warmup process CPU | 3.583852000 |

These are deliberately different boundaries, not interchangeable duration estimates. Within the *same* child24 owner observations, UTC advances from 15:01:07.754129 to 15:16:49.912638, or 942.158509000 seconds, while monotonic advances only 2.003775500 seconds. Their difference is 940.154733500 seconds. The warmup's UTC duration is 943.892736000 seconds, closely tracking its continuous steady duration rather than the owner's uptime interval.

The retained, filtered root `pmset` output independently records entry into sleep at **08:01:06 −0700 (15:01:06 UTC)** with reason **Dark Wake Thermal Emergency**, a stated duration of **942 seconds**, and DarkWake at **08:16:48 −0700 (15:16:48 UTC)**. Those events fall inside the warmup. This establishes an actual sleep episode overlapping the anomalous call, beyond a clock-only inference. The log timestamps and duration are coarse; their approximately two-second difference from the clock-gap arithmetic is not a calibrated estimate of sleep accounting. No unrecorded power or thermal state is inferred.

An ordinary calendar-clock correction alone cannot explain a corresponding jump in correctly implemented `CLOCK_MONOTONIC_RAW`. Process descheduling or a process-only stop while the system stays awake also does not pause the system uptime clock. The observed sleep-domain split explains why a 300-second uptime child limit could accept a roughly 992-second calendar interval. It does **not** turn 944 seconds into native CPU work, establish processor frequency, or explain every measured post-wake cycle/CPU change.

Future elapsed-time guards need a sleep-inclusive monotonic clock, and any observed sleep must reject timing quality for the retained campaign. A userspace supervisor cannot execute cleanup while the system itself is asleep; it can recognize deadline expiry and stop further work on resumption. A separate absolute/continuous gap check can classify interruption; UTC is supporting chronology, not the sole monotonic deadline clock. Do not subtract estimated sleep from old rows, discard the warmup, pool campaigns, or present campaign02's all-24 measured clock reductions as validated speedups. Root has held further timing releases.

Scope: primary-source web inspection plus saved-file stdlib arithmetic only. A direct local source-download attempt failed at DNS resolution; it produced no source snapshots. `SOURCES.json` records the actual web-reviewed URLs and ranges, not invented fetched-byte hashes. No native command, runtime probe, benchmark import, test or render was performed by this review.
