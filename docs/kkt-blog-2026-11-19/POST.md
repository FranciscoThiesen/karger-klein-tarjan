# Maybe KKT is not galactic after all

In 2022 I fitted a curve to my minimum spanning tree benchmark. It put the crossover between my implementation of Karger–Klein–Tarjan and Borůvka at roughly **9 × 10¹⁵¹**. I took that number seriously enough to call KKT a galactic algorithm. On my M3 Max today, I can give you a graph with four million edges, run both algorithms in a fraction of a second, and watch KKT finish first. Kruskal and Prim finish behind it too. [My original experiment](https://chico.dev/Linear-Time-MST/)

Both observations started with code I could run. What changed my mind was learning to count three things separately. How many edges does an algorithm have to see again? How much work does my program do each time it sees one? How long does the processor take to do that work?

## How much is one path worth?

Draw a triangle. Give its edges weights 2, 3 and 9. You want to connect all three towns as cheaply as possible. Keep 2 and 3. Imagine someone hands you a larger map containing that same triangle. You can still throw away 9. Any spanning tree that used it could drop it, split into two pieces, and reconnect them using a cheaper edge on the 2–3 path.

This little exchange scales. Take an arbitrary forest F inside the graph. If the endpoints of an edge already have a path in F, and the edge weighs more than **the heaviest edge on that path**, cross it off the map. The path is a certificate you can check even if you know nothing about the rest of the map. Edges joining different trees in F stay. Use distinct weights for now.

![The path A–B–C has weights 2 and 3. Its heaviest edge costs 3, so it certifies discarding the direct edge of weight 9.](figures/triangle.svg)

The sample gives us a way to find such paths cheaply. KKT takes a random sample of the edges and solves that smaller problem. A path made of sampled edges can eliminate an edge that never made it into the sample. That's how solving a fraction of the graph can pay for examining the whole graph. The price is a batch of maximum-on-path queries. Performing those queries one slow walk at a time would spend the savings.

There is a second safe move. Imagine a town with just one bridge. That bridge must survive. More generally, the cheapest edge leaving any component is safe to keep, by the same exchange argument applied to a cut. Borůvka lets every component choose such an edge at once, then contracts the chosen edges. Every surviving component contains at least two previous vertices. Two rounds leave at most a quarter of the vertices. KKT does those two rounds **before** sampling. [Karger, Klein and Tarjan, §§2–4](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf)

## A twelve-edge problem and a million-edge bill

For the proof to work, a recursive call has to pay for the graph it receives. Suppose a child gets twelve edges, one of which still carries original ID 1,000,000. My code needs that ID so it can tell its caller which bridge to build. It needs twelve positions to mark which edges survived. Confusing those two jobs turned twelve positions into a million.

This bug entered in a **2026 bitmap change**, after my original post. Clearing those marks and scanning them again in recursive calls cost work proportional to the largest original ID. The repair was to index scratch space by position in the current graph and carry the original ID along as data. The vector API now returns the selected IDs directly. The older set-returning API adds a final hash conversion. On deliberate collision inputs that conversion alone has quadratic chain work. The choice of output API belongs in a complexity claim. [Implementation and collision witness](../kkt-blog-2026-10-15/downloads/OUTPUT_REFINEMENT.md)

![The twelve positions a child needs, beside the original-ID space an earlier bitmap cleared.](../kkt-blog-2026-10-15/assets/concept-id-budget.svg)

An older bug *could* affect my 2022 timings. The path verifier builds a table whose keys are bit masks. Its entry for a mask tells it which occupied depth is the median. For b bits there are 2ᵇ masks. Across the whole table each bit appears exactly half the time. Visiting every set bit to fill every row therefore visits **b × 2ᵇ⁻¹** bits. The depth table for a tree of height h uses b = h+1. A complete binary tree at that height has L = 2ʰ leaves, so that loop alone costs order L log L.

The shortcut is easiest to see in one row. In the ordered depths **1, 3, 4, 7, 9**, the median is 4. Remove 1 and 9. The median of **3, 4, 7** is still 4, and that smaller mask already has a table entry. The same trick preserves the upper median for an even number of depths, with direct base cases for small masks. The repaired code fills each row in constant word operations. The tree shape bounds the number of allocated slots by 2L. Together those facts pay for the entire table. [Checked median-table argument](../complexity-proof/MEDIAN_TABLE_PROOF.md)

The old sampler also restarted the same global random stream at every recursive call. I gave each solve one private generator and threaded it through recursion. This removes repeated stream prefixes. It matters because the expected-work argument needs fresh choices after seeing which child graph it got. Establishing that argument for a seeded Mersenne Twister is a separate mathematical question.

Some repairs changed the cost of a visit. The current experimental build packs minimum-edge comparisons, composes endpoint maps and fuses two contractions to avoid writing and rereading an intermediate edge vector. A sampled edge now carries its position in the parent graph, so recovering the sampled forest takes direct lookups instead of an ID hash and another scan. The build groups repeated verifier requests, retains parallel crossing edges, and samples one edge in eight. Its packed key uses fixed-width integer weights. The original paper allows arbitrary comparable weights and uses edge numbers to break ties. The measured vector API requires distinct numeric costs. Retention makes a contraction cheap and leaves more work for the filter. I gave the Borůvka competitors the same contraction kernels so that a win would have to survive that trade. [Eight-solver comparison protocol](../../benchmark/all_solver_frontier/PROTOCOL.md)

And some repairs changed what I could conclude. The parenthesization bug in the older verifier that I described in the original article had already been fixed in 2020. The original sweep kept **10,000 vertices fixed** and increased edge count from **1.25 million to 20 million**. Density and size moved together. Repeating a default graph seed gave fewer distinct graphs than the repetition count suggested. A type-definition conflict between Prim and KKT and a legacy 32-bit cost accumulator weakened correctness checks. The original timer even left out KKT’s input conversion, which favored it. The current eight-solver timing includes that conversion and checks the actual returned edges against a unique, independently certified MST. No one can recover how much of the 2022 runtime each defect caused from that old curve. [Historical implementation and benchmark audit](../kkt-blog-2026-10-15/POST.md#where-my-implementation-broke-the-argument)

## Build a graph a filter can win on

Give each vertex of a core graph three cheap leaves. Arrange the core on a line, keep the path connecting adjacent centers, and add many random chords. Put a box around each neighboring pair of centers. Put a bigger box around each neighboring pair of boxes. Keep going until one box covers the line. Give each core edge a weight according to the smallest box that contains both ends, breaking ties within a tier. Finally, shuffle all vertex labels and edge records.

![Nested blocks encourage sibling merges. Reordering the weights on the same topology can merge many blocks in a single round.](../kkt-blog-2026-10-15/assets/concept-weight-order.svg)

Now run Borůvka by hand. The first round swallows the leaves. Each remaining block has an edge to its sibling, supplied by the backbone. Every edge leaving their shared parent is more expensive. The next round therefore merges siblings, and so does the round after that. Consider a chord connecting the left half of the line to the right. Its two ends remain in different components until the last core round. A retained-edge Borůvka carries that chord along every time.

Roughly half the randomly chosen chords cross that final split. We can go further and count how many pairs cross at **every** block size. At 262,144 vertices and m = 16n, that calculation predicts that the fused Borůvka calls will receive **7.8857 edge records per original edge** in total. The trace gives **7.8861**. With proportionally many uniform random chords, this family makes even the fused retained implementation do Θ(m log n) expected scan work. The expectation here is over the choice of graph. [Counting argument and replay](DYADIC_VOLUME.md)

KKT gets something else from those first two rounds. At this size it has just **32,768 vertices** left, joined by **3,964,928 edges**. The sampling lemma says that on a q-vertex graph at most q/p edges survive filtering *in expectation* with sample probability p. Here p = 1/8, so the budget is **262,144 survivors**, about 6.6% of the remaining edges. A sampled path can cross several current Borůvka components and certify redundant chords between them. The sampling bound concerns a random sample on this fixed graph.

We tested Kruskal, Prim, the original Borůvka, a deduplicating compactor and three retained-edge compaction kernels alongside KKT. The initial search covered three sizes from 65,536 to 262,144 vertices at each of three densities, 16, 24 and 32 edges per vertex. KKT led all seven competitors in all nine ordered cases. Shuffle the core weights on exactly those inputs, preserving the topology, labels, edge order and weight multiset, and **zero of the nine** give KKT an all-competitor win. On the largest density-16 twin, the shuffle cuts retained Borůvka's logical rounds from 17 to eight.

![The worst KKT-to-competitor ratio at each size, comparing ordered and shuffled weights. Hollow points use fresh graph and sampling seeds.](../kkt-blog-2026-10-15/assets/current-frontier/crossover.svg)

A smaller-size search located the boundary. Then I changed both seeds and confirmed three density-16 points. At **4,096** vertices original Borůvka still wins. At **16,384**, KKT uses at least **12.78% less time** than each competitor, and at **262,144** at least **23.16% less**. Those margins take the least favorable paired median over both fresh seed pairs, both clocks and all seven competitors. At the largest point the absolute CPU medians were **198 ms** for KKT, **257 ms** for fused Borůvka, **265 ms** for Kruskal and **423 ms** for Prim. The laptop was shared. All 2,368 timed outputs and all 296 warmups passed their checks. The bracket between a confirmed loss and a confirmed win is (4,096, 16,384]. [Full timings, stronger controls and timing boundaries](../../benchmark/results/all-solver-frontier-2026-11-15/README.md)

## What would count as a proof of my program?

Let me go back to the triangle. How many bridges can survive the filter when we toss a coin for each edge? Imagine revealing edges from cheapest to most expensive. This is a thought experiment for the proof. The KKT executable can process its input in the order it arrived.

Keep a pencil mark beside each town telling you which sampled component it belongs to. When the next edge joins towns with the same mark, a cheaper sampled path already connects them. Cross that edge off. When the marks differ, count **one survivor**. If its coin comes up heads, keep the edge and merge the marks. Otherwise leave the marks alone. The decision to count a survivor is already settled when you uncover its coin.

Start with four disconnected towns, A through D. The last column counts components of the forest built so far.

| Edge in price order | What we know before the toss | Sample decision | Components left |
|---|---|---|---:|
| A–B | Different marks | Miss | 4 |
| B–C | Different marks | Hit, join B and C | 3 |
| A–C | Different marks | Hit, join A to B–C | 2 |
| A–D | Different marks | Miss | 2 |
| B–D | Different marks | Hit, join D | 1 |
| C–D | Cheaper path C–B–D exists | Either outcome | 1 |

Five edges were eligible. Three of their coins happened to hit. On any run, each eligible hit spends exactly one component. Average over independent coins with hit probability p and the accounting becomes exact:

$$
p\,\mathbb E[\text{survivors}] + \mathbb E[\text{components left}] = q.
$$

Start with q separate vertices and you have at most q/p expected survivors. An edge's eligibility *can depend on all the previous tosses*. Its own toss still has probability p. This is the sampling lemma I wanted a proof checker to make me earn.

Our new Lean development represents a component by a label and proves that equal labels mean the endpoints are connected by an undirected path. It exposes one input coin at a time, constructs the selected forest, and proves that the scan count equals the number of edges without a strictly cheaper path in that forest. The chosen forest also minimizes total sampled weight. At every weight threshold it has already accepted as many cheap edges as an acyclic competitor can. Lean uses that fact to compare the two weight sums. With strictly ordered weights the optimal choice is unique. The survivor bound thus applies to **any correct solver** for the sample. Lean checks the balance equation by induction over the remaining edges. Both the sample size and the survivor count come from **the same coin outcomes**. The second recursive input depends on the first one. Treating them as independent would describe a different algorithm. [Sampling proof](../../lean/kkt_recurrence/Sampling.lean) · [Minimum-weight proof](../../lean/kkt_recurrence/SamplingMinimality.lean)

There is a small check you can do in your head. In our 2–3–9 triangle the two cheap edges are always eligible. The 9 survives unless **both** cheap edges were sampled. Its own coin has no say in whether it is heavy. At p = 1/8, the expected survivor count is 3 − (1/8)² = **191/64**, which Lean checks exactly. Almost the entire triangle survives. This is why the big example first contracts to very few vertices per edge.

Now price a call on n vertices and m edges at c(n+m) local operations. Give the parent a budget of Am+Bn. Two contractions leave q ≤ n/4. At p = 1/8, the sample uses at most m/8 edges in expectation, the survivors at most 8q ≤ 2n, and the children have at most n/2 vertices between them. For the parent's budget to cover the call and both children, it suffices that

$$
c+A/8\le A,\qquad c+2A+B/2\le B.
$$

Set A = 8c/7 and B = 46c/7. That pays the bill at every recursive call. **The constants price abstract work.** Substituting nanoseconds for c would require an additional bound on the machine cost of those operations.

Lean now derives the expected edge budgets from the ideal scan. But what about the c in c(n+m)? This is exactly where my old median-table code hid a logarithm. We made two pieces of that price explicit. Building the modeled median tables costs at most **31 units per leaf** in the stated ledger. In the search that uses those tables, seven candidate depths shrink to three or four after one comparison. Two shrink to one. Lean proves those counts for the actual mask updates and either comparison outcome.

One search may still cost logarithmic time. Could we pay that logarithm at every vertex? Trace a request upward. A node combines requests by setting bits. Repeated requests for the same depth share a bit. The children of two different nodes at the same level carry requests from disjoint subtrees. High in the tree a node can accumulate many requests, but each node at that height needs many leaves underneath it. Lean sums the tradeoff over the levels, including the bitwise carry in the verifier’s `down` operation. The result bounds **all search-loop iterations together by 2L+2R**, where L counts leaves and R counts original request entries, duplicates included. The checked recurrence now charges both that search and the table that supplies its pivots. [Verifier ledger and recursive theorem](../../lean/kkt_recurrence/VerifierRecurrence.lean)

What would it take to put “this C++ implementation is expected linear” in the headline? For each call we still owe a correspondence between the contracted arrays and the modeled tree, **at most two registered requests per input edge**, valid word operations and array indices, and a bound on every remaining local operation. The proof allows arbitrary comparison outcomes in a search. That bounds the cost for every branch the weights can select. A refinement of the forest and the filter must also prove the answer right.

There is a separate randomness obligation. The finite model supplies independent coins conditional on the graph a call receives. A reproducible 32-bit seed generates at most 2³² streams. Even 33 binary decisions have 2³³ possible patterns under the ideal distribution. An exact distribution match for every pattern is impossible for that API. A weaker expected-work bound for those particular streams could still hold, or a sampler could be specified against a fresh-coin interface. The present C++ theorem remains conditional.

The next piece I would verify is the code registering endpoints with the compressed verifier. It is small enough to give a testable specification: count calls to register a depth, prove they hit the modeled tree at the right positions, then charge all array writes and temporary storage used to produce them. This is *cost-preserving refinement*. Two programs can return exactly the same edges while only one performs the right amount of work. For probabilistic code, an explicit interface between a random program and its source of bits also lets the algorithm proof and the sampler proof progress separately. SampCert is a working example of that proof architecture. [Proof map and reproduction](PROOF.md) · [SampCert, PLDI 2025](https://doi.org/10.1145/3729294)

## What does a memory access cost?

There is still an uncomfortable plot on my desk. I gave Google Benchmark the input size N = n+m. Its automatic fitter chose **N log N on all twelve historical KKT curves**. That campaign used the earlier set-returning build. The question for the current vector solver is one we can measure more directly. When the CPU spends extra time per edge, does it execute more instructions, or does each instruction take longer?

![Instructions and CPU time per input item across the measured sizes on the vector solver.](../kkt-blog-2026-10-15/assets/output-refinement/hardware-accounting.svg)

Count each edge and vertex once, so a graph has m+n input items. Sum cycles, instructions and CPU nanoseconds over the same calls. Their ratios obey this identity.

$$
\frac{\text{CPU ns}}{\text{item}}
= \frac{\text{instructions}}{\text{item}}
  \times \frac{\text{cycles}}{\text{instruction}}
  \div \frac{\text{counted cycles}}{\text{CPU ns}}.
$$

The sweep measured 16K, 64K, 256K and 1M vertices at m = 32n. **The first measured step, 16K to 64K**, already shows the split across three families, two seeds and both size orders. Instructions per item rise **0.11–1.24%**. Cycles per instruction rise **15.26–32.00%**. CPU time per item rises **16.27–33.69%**. The measurements bracket the change between those sizes. At one million vertices CPU time per item is 52–60% above the 16K baseline. The counted cycles per CPU nanosecond scarcely change over the full sweep. This ratio uses task counters and timing envelopes, so it only approximates a physical clock rate. [Current measurements and timing contract](../hardware-refresh/RESULTS.md)

Look at a line of C++ that might as well read `component = map[endpoint]`. Sequential edge records supply the addresses. The core vertices are popular, but shuffled labels scatter their entries. To isolate that lookup we replayed the endpoint stream from a real contraction. An earlier experiment showed that gathering popular entries together helped. It also moved them onto fewer pages. Which change mattered?

In the separate **hierarchical-backbone** fixture at 65,536 vertices, take the popular entries on **each** page and pack them at its start. This reduces the number of occupied hot lines from 2,048 to 520 or 521, depending on the fixture. The map still touches the same 16 hot pages. This first attempt gives **no speedup**. All those pages are now busiest at much the same offsets.

Now rotate the bundle by a different multiple of a quarter page on successive pages. Follow one endpoint through the loop. Its map lookup still lands on the same page within the allocation. Another endpoint that used to share its cache line still shares that line. We have changed *where that line sits within the page*. The popular lines now span all 128 line positions per page, up from 34.

![Mapped lookup cost falls when packed lines are spread across page offsets. The predecoded loop stays nearly flat.](../complexity-proof/figures/page-offset-frontier.svg)

The mapped loop takes **about 64% less CPU time** than the version packed at the page starts. Precompute the component values so the timed loop can skip the map read, and the two layouts come within half a percent on the same comparison. A cache model that cares only about capacity and the sequence of line reuses would predict the same map-only behavior for the two arrangements. A cache indexed by parts of the address can distinguish them. Set contention is one explanation to test. We have yet to measure which cache, bank or other address-sensitive effect supplies the extra cycles. The experiment times a prepared replay, so it also leaves open the cost of obtaining this layout in a complete solver. [Experiment, controls and raw evidence](../complexity-proof/UNIT_COST_FRONTIER.md)

This is the distinction that the original RAM model helped me see. Reading one word costs one abstract operation in either arrangement. The M3 Max charged two different prices for those reads. That matters over the sizes I can run. A bounded change in latency can bend a finite timing curve even when work remains linear. On a separate forest of fixed-size dense tiles whose active data stays local, a 64-fold increase in input raised CPU time per item by only **3–6%**. The graph layout is part of the empirical result. [Locality control](../kkt-blog-2026-10-15/downloads/OUTPUT_REFINEMENT.md)

## Why I'm taking KKT off my list

What would have changed my mind in 2022? A runnable graph, a competitive Borůvka, an independently checked answer, and a prediction that explains why shuffling the weights should reverse the result. I have those now. On two fresh instances with 262,144 vertices, KKT beat all seven alternatives we actually timed. Give its best contraction kernel to the competitor and the win survives. Take away the weight hierarchy and it disappears.

That's why I'm withdrawing my description of KKT as galactic. I can still be wrong about where someone should use it. These are constructed graphs and one laptop. But the question I can ask someone bringing me a new graph is much better than “how big is n?” It is **“after two contractions, how many edges are you still carrying, and how many of them could one sampled forest rule out?”**
