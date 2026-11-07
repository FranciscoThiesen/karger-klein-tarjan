# Output representation is an explicit API experiment

Declared before timing, 7 November 2026. This experiment leaves every existing
MST comparison unchanged. A new vector API and the compatible hash-set wrapper
have different return contracts; all names and plots identify that distinction.

The input is a star with k=512..32768 edges, doubling at each point. Every edge
is required in its unique MST. Positive weights are distinct. Dense IDs are
0..k-1; collision IDs are multiples of the bucket count from reserve(k), all
within signed 32-bit range. This is the previous exact-count witness, extended
to timing. It exercises one contraction and no sampling or verification, so
cannot establish the full recursive solver's scaling on general graph families.

The pinned actual Google Benchmark 1.5.2 library uses Complexity(oAuto), five
repetitions, MinTime(0.04), process CPU time, and N=vertices+edges. A second
campaign reverses variant registration and size order. The full solver call
and output destruction are timed; graph construction, exact-oracle comparison,
and one warmup of each API are outside timing. Both APIs see the same input.
Every registered callback checks both outputs against the exact tree oracle.

Keep all measurements, fits, noise, and host observations. No hardware counters,
cache-flushing guarantees, CPU affinity, or certified idle-machine claim. The
predicted quadratic wrapper cost comes from the independently instrumented
library loops; a fitted label alone is not a complexity proof. Vector output is
predicted to remove that cost without allocating by the maximum ID. No timing
threshold controls correctness or inclusion.
