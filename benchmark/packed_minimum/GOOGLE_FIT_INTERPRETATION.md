# Interpreting the pending packed Google fits

Source-only review while the 24-curve capture runs. This note proposes language
for the completed report; it contains no partial timing results and changes no
frozen source, protocol or analysis file.

## Exact fit semantics

The actual driver sets `SetComplexityN(n + graph.size())` at
`benchmark/current_complexity/current_complexity.cpp:106`. Thus N=n+m, not n
and not a work counter. Here N=33n for the leaf families and 17n for random.
Within each family, switching between n and N cannot change the shape of a
pure linear fit: its coefficient just rescales. It can change a finite
one-parameter logarithmic fit, since `kn log(kn) = k n log(n) + k log(k) n`.
The declared N axis must therefore remain fixed.

Registration at `current_complexity.cpp:182` specifies two iterations and
three repetitions, process CPU measurement, manual time and `oAuto`. Each
curve supplies 33 repetition means: three at each of eleven sizes. Google
does not fit eleven medians or all 66 individual calls. The separately checked
warmups are outside this fit. `benchmark_runner.cc:343` appends each ordinary
report to the complexity accumulator; `complexity.cc:174` divides accumulated
time by the two iterations.

The pinned local source is
`/Users/random_person/Desktop/kkt-benchmark-dependencies/google-benchmark-v1.5.2-attempt04/src/`.
Its `complexity.cc:82` fits each basis g using

```text
c = sum(t_i g(N_i)) / sum(g(N_i)^2)
RMS = sqrt(sum((t_i - c g(N_i))^2) / 33) / mean(t_i)
```

There is one coefficient and no intercept. The candidates, in tie-breaking
order, are 1, log2 N, N, N log2 N, N² and N³ (`complexity.cc:136`). Strictly
smaller RMS replaces the current winner. This minimizes squared absolute
duration residuals; normalization by the common mean happens afterward. The
source comment saying “relative error” is imprecise: the implementation does
not minimize per-point percentage error or log-space error. Large durations
can dominate the objective. RMS is neither R² nor a confidence interval.

`complexity.cc:185` chooses the model from library process CPU time, then fits
the manual/real coefficient using that same selected model. The JSON reporter
exports only CPU RMS (`json_reporter.cc:237`). `benchmark_runner.cc:85` puts
manual times in the field named `real_time` when manual timing is enabled.
The manual interval here is the native steady elapsed interval around the
public solver boundary (`current_complexity.cpp:116` and `:133`). Library CPU
has its own loop/timer envelope and is distinct from the separately recorded
native process-CPU interval. A Google N label is not independently a wall-time
model choice. Coefficient ratios are meaningful only for matching bases.

The independent reconstruction in `analyze_google.py:78` through `:125`
matches these formulas and uses the actual declared N. It preserves all six
CPU model scores. Its native medians/paired ratios describe separate data
summaries and must not be substituted for the library's actual result.

## Adjacent-size slopes answer a different question

For two adjacent sizes, the descriptive exponent is

```text
alpha = log(T_upper / T_lower) / log(N_upper / N_lower).
```

These inputs double N, so this is log2 of the time ratio. Linear time has
alpha=1; an exact N log2 N curve has
`alpha = 1 + log2(1 + 1/log2(N_lower))`, which approaches one. A label NlgN
therefore does not mean exponent two, and it does not estimate a free power-law
exponent. An observed slope can differ substantially while NlgN remains the
closest choice in Google's six-model menu. Adjacent slopes are sensitive to
both endpoint measurements and would be descriptive supporting diagnostics,
not built-in Google output. The current packed analyzer does not export them;
do not imply they have been computed for this campaign.

Likewise a fixed positive setup term alone, `T=aN+b` with b>0, makes T/N
decrease as N grows. It cannot alone explain sustained increasing T/N. A
changing operation mix or cost per operation can do so without an unbounded
logarithmic factor. The earlier scaling report's bounded-cost example remains
an illustration, not a fitted hardware model for this run.

## Audit of the apparent implementation logarithms

The current active paths retain the local-work arguments in
`docs/scaling-investigation/source-audit.md`; packed minimum changes only the
per-vertex representation in the contraction scan.

| Apparent source of a logarithm | Current source and bound |
|---|---|
| KKT recursion depth | `kkt.cpp:314`: two contractions reduce each child to at most a quarter of the parent's vertices. The two children have geometrically shrinking total vertex volume, at most 2n. O(log n) depth alone does not multiply root work by log n. Recursive edge volume still needs the sampling argument. |
| Contraction loops and successor walks | `experimental_multigraph_contraction.hpp:71`, `:114`, `:147`, `:172`: bounded full edge passes; each vertex is marked/finalized at most once per walk stage. O(v+e) per call, with no comparison sort or union-find. |
| Branching-tree rounds | `verifier_v2.cpp:105`: the active input is a tree, not the full query graph. Both vertices and edges shrink geometrically. Every old component gets a new parent each round, making original leaves equal-depth and all internal nodes have at least two children. |
| Exponential median table | `median_table.hpp:15`: 2^(h+1) entries, constant work per entry. Equal-depth branching implies 2^h≤L original leaves, hence at most 2L entries. |
| Hagerup binary search | `experimental_compressed_queries.hpp:54`: a real search loop, with O(log h) worst cost for one vertex. The existing request-charging argument gives O(L+Q) aggregate work on the equal-depth branching tree; charging the worst search to every vertex overstates the bound. The raw validator checks `steps <= 4*fbt_input_vertices + 3*verifier_queries` at `benchmark/scaling_investigation/run.py:290`. |
| LCA sparse table | `experimental_depth_queries.hpp:47`: B=ceil(E/b), b=max(1,floor(log2 E)/2); the nested loop builds B(log2 B+1) cells, which is O(E), since B=O(E/log E). It is not a sparse table over every Euler position. |
| LCA microtables | `experimental_depth_queries.hpp:73`: at most 2^(b−1) shapes, O(b²) cells each, or O(sqrt(E) log²E)=O(E), with small cases handled separately. Only encountered shapes are built. Floors and shape mix still change finite constants. |
| LCA and compressed endpoint lookup | `experimental_depth_queries.hpp:114` and `experimental_compressed_queries.hpp:172`: a bounded number of word operations and indexed accesses, no logarithmic search per queried edge. Same-, adjacent- and middle-block paths have different bounded costs. |

At the six largest completed work-screen inputs, the recorded maximum path
height is only 6 or 7; total median-table entries across all recursive calls
are 274–1,045. Binary-search steps/N are about 0.0020–0.00494. These counts do
not establish their CPU cost, but rule out a large uncounted depth search in
those particular paths. No unconditional N log N local loop was found.

This is not a deterministic linear guarantee for every seeded execution.
The valid-input sampling argument gives expected linear recursive edge volume
under its probabilistic assumptions; a deterministic O((m+n) log n) upper
bound is also possible without expectation. An upper bound is not a lower
bound or an explanation of the measured fit. Current work counters establish
what these executions counted, not a census of instructions, vector moves,
allocator internals, branch outcomes, cache/TLB traffic or stalls.

Exact equality of all 65 fields across packed/reference proves preservation
of counted work on each screen input. It does not say that each field divided
by N is constant across sizes. Earlier all-counter analysis found changing
query/initialization mixtures, and current diagnostic phase rates rise too.
Those observations support investigating operation mix and per-event cost;
they do not uniquely identify hardware or establish that the timing curve has
been fully explained.

## Proposed concise report language after complete results

> Google Benchmark selected **[insert complete result]** over N=n+m from
> 1,024 to 1,048,576 vertices. This is the closest of six zero-intercept curves
> to 33 library-CPU repetition means per configuration, not an asymptotic
> complexity determination. The manual elapsed coefficient uses the CPU-selected
> curve, and the exported RMS is CPU-only. All sizes and alternative scores
> remain available.
>
> We found no remaining unconditional N log N loop in this measured path.
> The conspicuous logarithmic structures have linear aggregate work under
> their caller invariants. Counts and diagnostic rates instead show that
> operation mix and cost per event matter over this range. The packed change
> removes a verified dependency while preserving all 65 counted fields; its
> measured speedup and its fitted curve are separate findings. Neither one
> alone identifies cache effects or proves expected linear running time.

Keep each family, graph seed, size order and policy separate. Both size orders
reuse the same deterministic graph/sampler identities; they are execution-order
replications, not new random graphs. There are two graph seeds and one sampling
seed, and three callbacks are nested within each curve process. All ascending
curves precede descending curves, so crossing seed and order does not randomize
machine history. No population expectation, independent 66-sample interpretation
or thermal causal claim follows from these repetitions.
