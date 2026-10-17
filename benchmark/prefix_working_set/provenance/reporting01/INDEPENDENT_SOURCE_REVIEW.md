# Independent working-set reporting source review

**SOURCE PASS; no operational imports, tests, analysis execution, rendering or
native jobs.** This review binds all six held operational/document files via
PREPARATION.json SHA-256 `7f1ab61441df1e793743e5a599e31cf88ebe59f3a13e3d761c9c5f13833875c3`. Prepared and frozen installed-source hashes
match, and all six intended destinations are absent at review time. Installation
must recheck that absence and preserve the complete preparation/review without
overwriting the frozen controller, parser, protocol or C++ sources.

The CLI explicitly selects one completed capture. inspect_capture delegates to
the installed strict run.load, which checks the original build/release, native/
sanitizer and actual codegen gates, four owned child receipts and every raw row.
The analyzer then recomputes directly from the returned integers rather than
using a prior timing summary. Source/protocol/input hashes are rebound and
rechecked; reload recomputes the entire matrix and checks exact CSV columns and
cells plus hashes. Synthetic tests mock only this prerequisite boundary and do
not purport to establish native provenance.

The independent schedule reconstruction matches the installed fixed capture:
four seed/order processes,15 positions, two condition groups and repetitions0..3.
It checks typed seed/order/rotation/position/condition identities and exact Q,
checksum and geometry. There are480 original rows,120 warmups and360 timed calls.
Both clocks yield960 call rows; every original field remains in raw.csv. The
exports reconcile as240 condition rows,360 ordinal pair ratios,120 comparisons,
120 anchor summaries,120 footprints,4 process rows and8 endpoint summaries.
No width, slower call, tie, clock or warmup is dropped.

Fractions are constructed from integer clocks. Ratio of separate medians and
median of the three ordinal ratios are computed separately and need not agree;
minimum/maximum ordinal ratios and all outcome counts are retained. Three timed
calls ensure the condition median_ns integer conversion is exact. Synthetic
[2,30,8]/[1,10,20] correctly distinguishes4/5 from2, with full2/5..3 range.
The pair labels denote matching ordinals in sequential condition groups, not
simultaneous or independently randomized measurements. All four processes and
the nested dependence remain explicit; there is no bootstrap or pooled CI.

High/low endpoints always mean widths2^20/2^6. Their exact identity is
ratio_growth=target_growth/anchor_at_high_over_low. Chronological first/last
anchor summaries are computed in capture position order, so a descending
process does not reverse that interpretation. All15 anchor positions, both
clocks, every timed call and every warmup remain available. Stream signatures
join equal seed/width across ascending/descending processes; allocation-dependent
virtual line/page counts are intentionally not equated across processes.

Footprints distinguish addressable32W bytes, actual16*unique endpoint bytes,
whole label allocation, fixed query/coverage buffers and requested virtual
line/page units. Unit-count*unit-size exports describe those address units,
not physical addresses, cache capacity, misses, transfers or resident memory.
The documents explicitly retain width-dependent untimed preconditioning, valid
batch hoisting in the emitted loop and the inability to identify cache/core or
full-solver causality from this diagnostic.

The plotter strictly reloads analysis before rendering. All three four-panel
figures retain every process, width and both clocks: target/anchor ns per query
with full timed ranges, both median ratio definitions with full ordinal ranges,
and chronological anchors including every warmup. The footprint axis uses actual
unique payload, not the addressable window; anchors share the target's x only
for display, with that convention spelled out. Global scales include all plotted
extremes, including warmups in the anchor plot. Fixed seed words imply unique
coverage cannot decrease as the power-of-two mask widens; ascending x therefore
does not conceal a dropped measurement. Exact source tables are copied alongside
three PNG/SVG pairs and output hashes. Render success is not visual QA; root must
still inspect the actual output for layout and clipping.

All eight arithmetic and three plot-data test groups were reviewed source-only.
They cover the two medians, complete matrices/clock separation, chronology and
endpoint algebra, typed/stream corruption, payload distinctions, CSV duplicate/
reordered headers, hash-updated semantic corruption and input drift. Figure-data
tests exercise all curve/clock/width points and ranges, duplicate/missing keys,
actual footprint units and all anchor calls. No test pass or figure quality is
claimed. No blocker was found; full capture completion, released tests and actual
root visual QA remain future execution steps.
