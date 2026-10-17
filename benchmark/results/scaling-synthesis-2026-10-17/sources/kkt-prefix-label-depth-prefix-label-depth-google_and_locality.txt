# Faster KKT, the same fitted curve—and a locality experiment

The new prefix-label implementation makes KKT faster across this experiment, but it has **not turned the Google Benchmark result into N**. All 24 actual library fits still select **N log N**. At the largest size, however, prefix labels win all 72 matched trial comparisons on each native clock. Their separate duration medians improve by **13.05–23.41% in wall time** across the twelve family/seed/order positions.

A second, deliberately narrower experiment answers a different question: can this implementation's constant-work LCA query become substantially slower when it accesses more labels? With the helper, query count and query branch held fixed, widening the accessed set produces **4.46–6.77×** target/anchor ratios. That is direct evidence of sensitivity to locality in this diagnostic. It does not establish how much of the whole solver's curve comes from that mechanism.

These are comparisons **within KKT**. Kruskal supplies a certified correctness oracle here; it is not a timed competitor. This campaign makes no new claim against Prim, Borůvka or compacting Borůvka.

The accepted prefix source is `031062b944b6d060b7549f2d1a0925c8343e5d20`, compared with its fresh composed/depth reference on parent `92ff6eb3e4cc33e1d082f0b05f1985465314aa23`. Both use native ARM64 AppleClang 15, `-O3 -march=native`, assertions enabled, no LTO and the same public tuple-input timing boundary. Only the verifier object changes between paired production builds. Loop-free undirected graphs have distinct weights in the represented integer domain. The earlier [four-size screen and correctness report](RESULTS.md) remains a separate historical experiment; its timings are not pooled here.

**What the full sweep measured.** Each of three families has eleven sizes, from 1,024 to 1,048,576 vertices, both graph seeds 19000013/19000043, and both ascending and descending size orders for each seed. Sampling seed 3001 is fixed. Hierarchy and shuffled hierarchy have `m=32n`; random has `m=16n`. Every fit and normalization uses **N=n+m**, while plots label their vertex axis explicitly.

Twenty-four fresh processes cover the two policies. At each size, three Google callbacks each execute one checked warmup and two timed calls. The archive retains all 2,376 native records, including 792 warmups, and 792 fixture certificates. Thus each native median contains six calls nested inside one process curve. Matching call ordinals do not reproduce machine state, and the calls are not independent process samples. Both orders remove the earlier seed/order confounding; the fixed campaign order still permits machine-history effects.

Every measured MST matches the independently certified reference IDs. The completed native/ASan+UBSan and focused-helper gates precede this sweep. The separate 66-graph full-work campaign checks all 65 counters: 63 remain identical, while prefix construction adds exactly `3V` initialized slots and `2V` LCA scan visits, summed over helper vertices. All 66 inputs satisfy the conservative word-path guarantee, whose largest bound is 34 bits. This is a sufficient guarantee derived from matched work, not a measured maximum label length or a new dispatch counter. [Capture and analysis](../../benchmark/results/prefix-label-depth-2026-10-16/google-analysis01/analysis.json), [independent arithmetic](../../benchmark/results/prefix-label-depth-2026-10-16/google-arithmetic01/review.json), [full work](../../benchmark/results/prefix-label-depth-2026-10-16/full-work01/capture.json).

**What “N log N” actually says.** Google Benchmark v1.5.2 selects among six through-origin models by normalized least-squares residual. Its choice here uses 33 library CPU observations per curve. The separately recorded native process-CPU and wall clocks remain distinct; the library's manual times reconcile to native elapsed intervals, but its exported RMS is CPU-only. This is model selection over a finite range, not a proof of asymptotic complexity. [Pinned fitting implementation](https://github.com/google/benchmark/blob/v1.5.2/src/complexity.cc).

The table shows normalized RMS percentages across the four seed/order curves in each row. N log N wins on every individual curve; ranges summarize those curves rather than pairing their extrema.

| Family | Policy | Linear N RMS | N log N RMS |
|---|---|---:|---:|
| Hierarchy | Reference | 9.29–13.68% | 4.45–9.64% |
| Hierarchy | Prefix | 6.73–8.90% | 1.92–6.07% |
| Shuffled hierarchy | Reference | 6.81–10.69% | 3.20–8.06% |
| Shuffled hierarchy | Prefix | 5.62–7.18% | 2.11–6.51% |
| Random | Reference | 9.03–15.14% | 4.07–11.56% |
| Random | Prefix | 7.36–10.78% | 3.59–6.21% |

Prefix improves the linear fit's error in these ranges, but the remaining curvature still favors N log N. The fitting menu does not test a memory hierarchy model, a changing per-event cost, or an affine model with an intercept. A selected name cannot distinguish those explanations. [All 24 choices and coefficients](../../benchmark/results/prefix-label-depth-2026-10-16/google-analysis01/actual-library-choices.csv) and [all 144 model scores](../../benchmark/results/prefix-label-depth-2026-10-16/google-analysis01/independent-library-fit-checks.csv) retain the full comparison.

A [separate mathematical illustration](bounded-cost-illustration/README.md) makes this limitation concrete: `T(N)=N+2 max(0,N−65,536)` is bounded between N and 3N for every positive N, yet the same fitting rule prefers N log N over its 1K–1M and 1K–2M samples. Expanding the synthetic range changes the winning fit to N. This is independently checked arithmetic, not a KKT measurement, an actual library run, or a prediction of a KKT crossover.

![Actual CPU model errors, ascending order; all four curves per family retained](../../benchmark/results/prefix-label-depth-2026-10-16/google-figures01/google-fit-menu-ascending.png)

**The improvement is broad, with explicit losses.** Prefix wins 130/132 separate-median comparisons on each native clock. Medians of paired ratios also win 130/132 wall positions and 131/132 CPU positions. Across individual trials, it wins 766/792 wall pairs and 769/792 CPU pairs; the remaining 26 and 23 are losses, with no ties. Every largest-input trial wins.

Here S means the ratio of separate medians, prefix/reference. Each range contains both seeds and both orders at 1,048,576 vertices.

| Family | Largest wall S | Largest CPU S | Wall-time reduction |
|---|---:|---:|---:|
| Hierarchy | 0.7659–0.7976 | 0.7663–0.7974 | 20.24–23.41% |
| Shuffled hierarchy | 0.8162–0.8280 | 0.8162–0.8285 | 17.20–18.38% |
| Random | 0.7948–0.8695 | 0.7975–0.8697 | 13.05–20.52% |

All median losses occur in shuffled hierarchy, G2, ascending order. P below is the median of six paired ratios; it is a different statistic from S.

| Vertices | Wall P | Wall S | CPU P | CPU S |
|---:|---:|---:|---:|---:|
| 1,024 | 1.01781 | 1.02468 | 0.99637 | 1.01742 |
| 8,192 | 1.00600 | 1.00810 | 1.00711 | 1.00917 |

The first row even changes sign with the CPU summary definition. Reporting one selected statistic would conceal that uncertainty. Every call and loss remains in [native pairs](../../benchmark/results/prefix-label-depth-2026-10-16/google-analysis01/native-pairs.csv); [all case summaries](../../benchmark/results/prefix-label-depth-2026-10-16/google-analysis01/native-cases.csv) and the separate [ascending](../../benchmark/results/prefix-label-depth-2026-10-16/google-figures01/google-ratios-ascending.png)/[descending](../../benchmark/results/prefix-label-depth-2026-10-16/google-figures01/google-ratios-descending.png) plots show both clocks and both median definitions.

**Faster at the endpoint is not the same as flat T/N.** Define normalized growth as `(T_hi/N_hi)/(T_lo/N_lo)`, using separate native medians. Relative growth divides prefix growth by reference growth; algebraically it equals `r_hi/r_lo`, where r is prefix/reference. A value below one means the advantage widened over that interval, even when both implementations became more expensive per N.

For the predeclared 16K→1M interval:

| Family | Prefix growth, wall | Prefix growth, CPU | Relative growth, wall | Relative growth, CPU |
|---|---:|---:|---:|---:|
| Hierarchy | 1.534–1.608× | 1.534–1.608× | 0.867–0.904 | 0.867–0.904 |
| Shuffled hierarchy | 1.515–1.542× | 1.515–1.542× | 0.909–0.923 | 0.909–0.924 |
| Random | 1.527–1.641× | 1.526–1.642× | 0.884–0.965 | 0.887–0.965 |

The advantage widens in every one of these seed/order/clock comparisons. Nevertheless, prefix cost per N still rises roughly 51–64%. The full 1K→1M interval is also retained: random G2 ascending starts anomalously slow in both policies, producing relative growth 1.182 wall and 1.212 CPU. Random G2 descending gives smaller relative increases, 1.00077 and 1.01205. Those are real exceptions to a universal widening claim. No starting point is removed. [All 48 endpoint comparisons](../../benchmark/results/prefix-label-depth-2026-10-16/google-arithmetic01/normalized-endpoints.csv) and [480 adjacent intervals](../../benchmark/results/prefix-label-depth-2026-10-16/google-adjacent01/adjacent-growth.csv) preserve both ranges and intermediate reversals.

**The counted work grows much less than elapsed time.** Over 16K→1M, the prefix work proxy per N rises only 0.80–2.20% across the six family/seed graphs. Verifier queries rise 1.04–3.23%, initialized slots 1.13–3.02%, and contraction edge visits 0.21–1.13%. Sparse-table cells are mixed; LCA block-scan visits per N fall in all six curves. These are finite observed counts, not an asymptotic proof. The proxy sums overlapping logical events: it is neither an instruction count nor bytes transferred. Its components have different costs.

![All prefix native time and logical-proxy curves normalized at 16K, retaining every size](../../benchmark/results/prefix-label-depth-2026-10-16/work-vs-time02/work-vs-time.png)

The figure keeps all timing orders and both work seeds. It makes a specific mismatch visible: modest growth in these event counts accompanies much larger growth in time per input unit. It does not identify an event's latency or measure cache misses. [Exact selected-work audit](../../benchmark/results/prefix-label-depth-2026-10-16/full-work-scaling01/note.md).

There is also a concrete branch-mix change. Hierarchy inputs increasingly enter the verifier's disconnected-forest partition path. At 1M, both seeds have five such calls out of 31. Their exclusive instrumented partition scopes occupy only 0.6415% and 0.7621% of total mean phase time. Shuffled G2/262K is an interior disconnected exception despite zero arc counts at its 16K/1M endpoints; two hierarchy inputs have empty-forest early returns. Thus logical work is not perfectly stationary. These scopes neither isolate the entire downstream effect of branch changes nor explain the complete native curvature. [Branch reconstruction and all exceptions](VERIFIER_BRANCHES.md).

A separate [source audit](ALGORITHM_AUDIT.md) also finds no mandatory uncancelled N log N loop on this selected path. The RMQ sparse table has approximately E/log E blocks, so its logarithmic number of levels does not imply E log E work. Compressed binary searches amortize over the verifier's equal-leaf-depth branching trees; treating every search as worst-case would overcount. Contraction uses constant-many linear passes. These arguments retain their sampling, integer-domain, library and RAM-model assumptions. They are source-level reasoning, not a formal machine-code proof or a guarantee that every event costs the same number of nanoseconds.

**A controlled query experiment.** Prefix queries use two 16-byte endpoint records containing a code and a boundary mask. The diagnostic constructs one perfect binary tree of height 22, with 8,388,607 vertices, and keeps the entire helper—including its legacy RMQ—alive. Its label allocation stays **128 MiB minus 16 bytes** at every width. Construction is outside the query timer.

Each call uses exactly 1,048,576 runtime endpoint pairs from a reused 8 MiB buffer. Two leaf windows expand from width 64 to 1,048,576. Every pair has LCA depth one, nonzero XOR and exactly two leading equal code bits. Actual production queries run through the same separately compiled wrapper; native and sanitizer gates, checksum checks and [emitted-code review](../../benchmark/results/prefix-working-set-2026-10-16/codegen01/INDEPENDENT_REVIEW.md) confirm that label loads and decoding remain inside the timed loop. The compiler hoists loop-invariant guards, so this measures the batched wrapper rather than isolated full-solver LCA latency. Each target is paired with an identical-seed width-64 anchor, with alternating order. Both seeds run both width orders in four fresh processes; each condition has one warmup and three timed calls.

At the largest window, target/anchor ratios are:

| Seed / order | Wall S | Wall P | CPU S | CPU P |
|---|---:|---:|---:|---:|
| G1 ascending | 6.2341 | 6.2226 | 6.2284 | 6.2169 |
| G1 descending | 5.0166 | 4.9874 | 5.0166 | 4.9874 |
| G2 descending | 6.7641 | 6.7510 | 6.7660 | 6.7529 |
| G2 ascending | 4.4653 | 4.5070 | 4.4630 | 4.5089 |

![Query cost and actual accessed label payload](../../benchmark/results/prefix-working-set-2026-10-16/figures01/query_cost.png)

Addressability reaches 32 MiB, but the actual distinct endpoint records occupy only 21,193,536–21,204,608 bytes, about 20.2 MiB. Requested 128-byte virtual line units and 16-KiB virtual pages are recorded separately; they are not physical addresses, measured misses or cache-capacity measurements. The width-64 control S ratios remain 0.9880–1.0049 wall and 0.9853–1.0049 CPU. Chronological anchor drift is also retained: one process has an intermediate wall anchor 9.50% above its first anchor. [All ratios](../../benchmark/results/prefix-working-set-2026-10-16/figures01/target_anchor_ratios.png), [all anchors](../../benchmark/results/prefix-working-set-2026-10-16/figures01/anchor_drift.png), and [exact tables](../../benchmark/results/prefix-working-set-2026-10-16/analysis01/analysis.json).

Widening the accessed label set and reducing reuse raises measured cost here, despite fixed query logic and total allocation. It changes cache reuse, translation and possible overlap together. Untimed coverage clearing/validation also varies with width; one warmup does not establish identical cache state. The fixed endpoint stream can interact with label loads. Four process curves and nested calls do not justify hundreds of independent samples or a cache-level attribution.

The scale difference is decisive for interpretation. In the full 66-graph solver campaign, the largest **cumulative** helper-vertex count in any invocation is 243,165 across 31 helpers. Therefore an individual observed helper's label payload is conservatively bounded above by **3.71 MiB**; that is not a measured maximum or peak. The diagnostic's 128-MiB allocation and largest 20.2-MiB accessed payload are much larger. Its slowdown cannot be inserted into a whole-KKT cost model as though these were the same workload.

The [Karger–Klein–Tarjan theorem](https://people.csail.mit.edu/karger/Papers/mst.pdf) concerns expected linear work under its computation model and randomized sampling. One fixed sampling seed, two graph seeds and finite machine timings cannot establish or refute that theorem. What this investigation now establishes is narrower and useful: a validated implementation improvement, persistent finite-range timing curvature, relatively stable counted work, some real branch changes, and a controlled example where the cost of the same query logic depends strongly on access locality. Further attribution must connect measured costs to the solver's actual helper sizes and other dominant phases.

All failures remain archived. The first work-vs-time figure attempt failed on a documentation path; the first working-set reporting test run reused a mutable mocked proof and failed before its intended corruption check. Narrow path/fixture fixes preserved the validators and data, and subsequent reporting passed. Earlier tiny correctness timings with a zero wall-clock interval were also rejected; the separately declared larger correctness fixture retained positive-duration requirements. None became accepted performance data. Root's recorded visual QA covers all thirteen final figures; no result was filtered to obtain the plots.
