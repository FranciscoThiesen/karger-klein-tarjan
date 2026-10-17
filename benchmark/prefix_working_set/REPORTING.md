# Reporting the fixed-helper working-set diagnostic

Prepared source only. No imports, tests, analysis execution or rendering have
been performed for this package. It adds reporting files beside the frozen
native runner, without altering that runner, its parser or C++ sources.

The CLI requires an explicit **completed capture.json path**. `analyze.py`
calls the installed working-set `run.load`, which replays all 480 original
records, four child receipts, build, native/sanitizer gate, codegen review and
accepted-parent evidence. Arithmetic is then recomputed directly from the raw
integers with `Fraction`. No previously exported timing summaries are inputs.
Both the source/protocol and every input binding are rechecked after arithmetic.

The declared matrix is fixed: four fresh seed/order processes, 15 target widths,
two conditions, one warmup plus three timed calls. Every call returns/checks
Q=1,048,576. There are 120 warmups and 360 timed calls, each with wall and process
CPU clocks. These two clocks remain separate. Ordinal pairing means target
repetition j divided by anchor repetition j; the two conditions run in
sequential groups, so these pairs are not simultaneous measurements.

For each process, width and clock, preserve both statistics:

```
ratio_of_medians = median(target[1:4]) / median(anchor[1:4])
median_of_paired_ratios = median(target[j] / anchor[j], j=1,2,3)
```

They need not agree. Values above one mean the target took longer. Keep all
three ordinal ratios, their minimum/maximum, every faster/slower/tied call and
both case-level classifications. None is an independent repeated-process
confidence interval; no bootstrap or pooling of the nested calls is used.

## Complete tables

| Table | Rows | Content |
|---|---:|---|
| raw | 480 | Every original field and row, with its process index |
| calls | 960 | Both clocks, warmups included, and exact ns/query |
| conditions | 240 | Each condition's warmup, three-call median and observed range |
| pairs | 360 | Every timed ordinal target/anchor ratio, separately by clock |
| comparisons | 120 | Both median definitions, all ranges and outcome counts |
| anchors | 120 | All chronological anchor medians and ratios to the first anchor |
| footprints | 120 | Both conditions at every width, including repeated anchors |
| curves | 4 | Exact fixed process metadata, allocation addresses and setup times |
| endpoints | 8 | Width 2^20 versus 2^6 and chronological anchor-drift summaries |

Each derived rational has an `_exact` fraction string plus a floating display
column. CSVs retain the original clock integers; floats never drive arithmetic.
The endpoint identity is checked exactly:

```
(target/anchor at W=2^20) / (target/anchor at W=2^6)
  = (target high/low median) / (anchor-at-high/low median).
```

The separate chronological last/first anchor ratio follows process order; it
is not confused with high/low width order on descending curves. These are
predeclared endpoint descriptions of one fixed helper, not scaling fits.

## Address terminology and figures

Addressable label bytes are 32W. Actual distinct requested label payload is
16 times the counted unique endpoints. Preserve both, along with actual native
line/page granules and requested virtual unit counts. The exported
`requested_*_capacity_bytes` fields are unit count times unit size: they describe
the byte capacity of those virtual units, not hardware cache capacity, measured
transfers, misses, resident bytes or a peak working set. Full label allocation, pair buffer and coverage
scratch remain distinct metadata. No cache level or core placement is inferred.

Three figures, each with four process panels, are prepared:

1. Query ns versus actual target touched-label bytes: both clocks, target and
   its local W64 anchor, medians and full timed-call minimum–maximum ranges.
   The repeated anchor points are indexed by the **target's** footprint; the
   anchor's own footprint stays small and unchanged.
2. Target/anchor ratios: both clocks and both median definitions, plus every
   observed ordinal-ratio range and a reference line at one.
3. Anchor drift in chronological order: every warmup and timed call, with
   medians. Small x offsets separate clocks/repetitions without changing order.

Both clocks use the same panel scales, with all plotted extremes included.
Bands are observed ranges, not confidence intervals. Every source table is
also copied to the figure directory, and PNG/SVG/table output hashes are
recorded. Matplotlib imports only when rendering is explicitly requested.
Root must visually inspect the actual PNGs for clipping, legends and captions;
source review and pure tests cannot establish rendered quality.

`load_analysis` replays the native capture again, recomputes all tables, checks
exact CSV headers/cells (including duplicate/reordered-column rejection), and
rechecks all input/output hashes. The plotter uses this strict loader rather
than trusting CSVs alone. Outputs use exclusive directories and retained failed
manifests for work begun inside those directories. A failure in prerequisite
replay before rendering does not create a figure directory.

The eight arithmetic and three figure-data test groups are synthetic and
unexecuted during preparation. They cover exact medians, all matrices, separate
clocks, warmups, endpoint identities, all anchor positions, payload distinctions,
typed/corrupt records, strict CSV headers/cells, refreshed-hash export corruption,
input drift and complete plot selection. The serialization replay test mocks
only the prerequisite loader; it is not evidence of a real native capture or an
end-to-end ownership proof. Those remain mandatory in the actual CLI.

The useful interpretation is limited: broadening the accessed label set and
reducing reuse can change measured query cost for one fixed tree and emitted
loop. Actual emitted code may hoist batch-invariant guards; source-level method
calls do not imply those guards execute per pair. Width-dependent untimed preparation and one warmup do not prove identical
cache/clock/core state. Anchor drift and reversed orders expose some variation;
they do not isolate cache versus translation/memory overlap or prove the cause
of KKT's whole-solver curve. This is not Google Benchmark, an MST ranking or an
asymptotic-complexity estimate. Preserve flat, mixed or adverse observations.
