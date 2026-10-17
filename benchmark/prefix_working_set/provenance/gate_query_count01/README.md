# Increase only the tiny correctness fixture's query count

The preserved second attempt reported:

```
working_set: timed checksum/clock invariant: checksum=256 expected=256 wall_ns=0 cpu_ns=1000
```

The checksum was correct, but the observed wall duration was zero. The failed
measurement remains failed. This prospective fixture correction changes only
the H2 correctness case from Q=2^8 (256) to Q=2^16 (65,536), so the checked call
does more work before reading the end clock. It does not accept zero durations
or predict a successful rerun.

The H10 correctness fixture remains Q=4,096. The full H22 timing campaign stays
Q=1,048,576 with all four seed/order processes and all 15 window widths. The
gate still runs four native/sanitizer children and retains 32 rows; each H2 row
now checks the larger checksum. Actual positive clock and checksum requirements,
production headers, standalone diagnostic, timed query loop, controller and
raw validators are unchanged. Only the declared smoke fixture changes.

The three-file diff updates `parser.py`'s smoke declaration, its protocol text,
and two explicit assertions in the existing pure test group that pin the new
H2 count, unchanged H10 count, and unchanged H22 timing dimensions. It neither
removes a negative test nor weakens a validator.

Full before/after copies, a unified patch, hashes of unchanged sources, and
both original failed-gate artifact sets are preserved. No import, test,
installation, build or native execution occurred during preparation. Root
owns the fresh build and complete gate after independent source review.
