# Maybe KKT is not galactic after all

In 2022 I calculated how big a graph my implementation of Karger–Klein–Tarjan (KKT) would need to beat Borůvka. My answer was **9 × 10¹⁵¹ edges and vertices**. I added KKT to Wikipedia’s list of *galactic algorithms*. With the repaired code, KKT beat Borůvka, Kruskal and Prim on my laptop. The graph had **four million edges**. KKT took **198 milliseconds**. [My original calculation](https://chico.dev/Linear-Time-MST/)

I found a real logarithm hiding in my old code. What puzzled me was that even after fixing it, bigger graphs still took longer *per edge*. You can see one reason in two lines of C++. For a from-scratch introduction to KKT itself, I like chapter 7 of Jason Eisner’s MST tutorial. [Eisner’s walkthrough](https://www.cs.jhu.edu/~jason/papers/eisner.mst-tutorial.pdf#page=48)

## What does it cost to read two integers?

A minimum spanning tree connects every vertex at the lowest total edge weight, without a cycle. My solver builds one by joining vertices into groups. For each edge it looks up the group at either end.

```cpp
a = group[edge.u];
b = group[edge.v];
```

Imagine that vertex 37 belongs to group 5. Reading `group[37]` gives me 5. Move that entry to slot 81, change every reference to vertex 37 accordingly, and `group[81]` gives me 5. I’ve changed an address. How much faster should the loop be?

The KKT paper counts operations on a *unit-cost random-access machine*. Reading any addressed word costs one operation. Moving the entry saves exactly zero. The theorem bounds how many such operations the algorithm performs on a fixed graph, averaged over its random choices. Turning that count into seconds requires knowing what the operations cost.

On my M3 Max I replayed the lookups from one contraction on a separate **65,536-vertex graph**. Two reads per edge, about two million edges. With one layout the loop took **2.12 ms**. With another it took **0.76 ms**. [The paper’s model](https://www.cs.cmu.edu/~guyb/paralg/papers/KargerKleinTarjan95.pdf)

The processor can keep recently used pieces of an array close to the core. It brings in a stretch of neighboring bytes at a time, called a *cache line*. The operating system groups addresses into larger chunks called *pages*. On this machine one 16 KiB page holds 128 lines. Suppose four pages each have a line I read often.

![Each row is a page. Moving a frequently read line sideways keeps it on that page. The drawing uses eight lines per page so the move is visible. The times come from the real lookup loop.](figures/lookup-page-offsets.svg)

I first tried putting the popular entries together at the start of **each** page. On one graph that packed them into **520 lines instead of 2,048**, all on the same 16 pages. I expected a win. It got slightly slower.

Now rotate the lines *within* successive pages by different amounts. Every popular entry stays on its page. Any two entries that shared a line still share it. Come back to an entry ten edges later and you’ve reused exactly the same line as before, under a new address. Across **4,194,304 lookups** the loop produced precisely the same sequence of answers. That move took it from 2.12 to 0.76 ms.

Why might sideways matter? A cache can use bits from the address to decide which slots a line can occupy. The same offsets on different pages may then compete for the same few slots. Fetch one, evict another, need it back a moment later. Spreading the lines out could relieve that competition. I could test one prediction immediately. If the lookup matters, skipping it should erase the difference.

I put the group numbers directly into the edge records before timing. With the lookup gone, the two layouts came within **half a percent** in each of four seed/order comparisons. With it present, rotation saved **about 64%** in all four. [The replay, disassembly and address checks](../complexity-proof/UNIT_COST_FRONTIER.md)

This isolates a cost of address placement. The particular cache or bank responsible is still unknown. So is the share of whole-solver time I could save. A separate hot-vertex layout missed its speedup target on every family once I charged for building it. [Whole-solver packing experiment](../kkt-blog-2026-10-15/downloads/OUTPUT_REFINEMENT.md#full-cost-locality-controls)

## Does the whole program do more work per edge?

Suppose a loop reads each item once. A read costs one cycle while the data is close, ten when it’s farther away. As more reads take the slow path, time per item rises. Even if *every* read costs ten, the whole loop costs at most ten cycles per item. That bent timing curve is compatible with linear work.

I ran the complete solver on graphs with a hierarchical backbone and 32 edges per vertex. Count each vertex and edge as one input item. Compare the first two rows.

| Vertices | Instructions per item | CPU nanoseconds per item |
|---:|---:|---:|
| 16,384 | 487.35 | 24.27 |
| 65,536 | 487.90 | 32.44 |
| 262,144 | 489.91 | 35.51 |
| 1,048,576 | 491.30 | 38.88 |

Quadrupling the input added about **half an instruction per item** and **eight nanoseconds per item**. By the last row each item took 60% longer. Average cycles per instruction rose from 0.186 to 0.295. Modern cores can finish several instructions per cycle. The counted cycles per CPU nanosecond hardly changed. [Counter records and timing method](../hardware-refresh/RESULTS.md)

![CPU time and instructions per input item, relative to each curve’s smallest input. The dots follow the table. The lighter lines show all other graph, seed and run-order combinations.](figures/time-and-instructions.svg)

All three graph families show the split at the **first larger size measured**. From 16K to 64K vertices, instructions per item rose **0.1–1.2%** across seeds and run orders. CPU time per item rose **16–34%**. Those two sizes bracket the observation. The counters cover every allocation, branch and array in the solver. They can’t pinpoint the size at which a particular cache filled.

Try growing a graph another way. Store each 256-vertex component contiguously, then add more such components. One call still solves the whole forest, including sampling and filtering. Across a **64-fold** increase in total input, CPU time per item rose only **3–6%**. [Local-component experiment and shuffled controls](../kkt-blog-2026-10-15/downloads/OUTPUT_REFINEMENT.md#a-locality-preserving-control)

## The logarithm I put in the code

What would a genuine extra logarithm look like? My original program had one. To find it, follow the edge KKT wants to throw away.

Give a triangle edges of weight 2, 3 and 9. Why discard the 9? Removing it from a tree splits the tree in two. At least one edge of the 2–3 path crosses that split and can reconnect it more cheaply. KKT builds a minimum spanning forest on a random sample. Its paths can rule out expensive edges anywhere in the graph. So its verifier needs to answer the same question many times. What’s the heaviest edge on this path?

The verifier searches candidate depths in an auxiliary tree. A bit at position 4 means depth 4 is a candidate. To split a search in half it wants the middle marked depth. My old code precomputed that answer for every possible mask by visiting every marked bit.

Write out the three-bit masks. `000 001 010 011 100 101 110 111`. Each bit is set in four of the eight rows. The loop makes **12 visits**. With four bits there are 16 rows and **32 visits**. With *T* rows there are log₂ *T* bit positions and each is set in half the rows. On a complete binary verifier tree with *L* leaves, *T* is twice *L*. That table fill alone cost **order L log L**, even on a perfect unit-cost machine.

Now take the marked depths **1, 3, 4, 7, 9**. Erase 1 and 9. The middle of **3, 4, 7** is still 4. The smaller mask has a smaller integer value, so its answer is already in the table. My repair uses constant word operations per row, with direct answers for one or two marks. Equal-depth leaves and at least two children per internal node give at most **two slots per leaf**. That pays for the entire table. [Code and checked proof](../complexity-proof/MEDIAN_TABLE_PROOF.md)

Two other details mattered.

- **Random choices.** My old sampler called `srand(seed)` inside recursion. A child could replay its parent’s first tosses. The proof needs a fresh sample given the graph the child received. Each solve now passes one private generator down the recursion. The old restart’s speed penalty was never isolated.
- **Edge IDs.** A later bitmap rewrite let a twelve-edge child inherit an edge named 1,000,000 and clear a million slots to mark its answers. Now it uses twelve local positions and carries the original IDs out as data. This regression came in 2026, years after the original timings. Even handing back the answer could be expensive. On an 8,192-edge star with deliberately colliding IDs, inserting the results into a hash set took the set-returning call to **47 ms**. Returning the vector already in hand took **24 µs**. [Collision experiment and API contracts](../kkt-blog-2026-10-15/downloads/OUTPUT_REFINEMENT.md#remove-the-unnecessary-output-hash-table)

I also made visits cheaper. Sampled edges now carry their position in the parent, saving a hash lookup to find them again. Two contraction rounds share one pass over data that previously had to be written out and read back. I gave the strongest Borůvka competitor the same contraction code. [Implementation changes and controls](../../benchmark/results/all-solver-frontier-2026-11-15/README.md)

Where did 9 × 10¹⁵¹ come from? In 2022 Google Benchmark fitted **2357 N** to KKT and **4.67 N log₂ N** to Borůvka. Set them equal, cancel *N* and you get log₂ *N* ≈ 505. A **1% change** in that coefficient ratio moves the predicted crossing by a factor of about **32**. My “size” sweep held the vertex count at 10,000 and varied the edge count. Some repetitions reused the same graph. Extrapolating those coefficients across 150 orders of magnitude was my mistake. [Original fits](https://chico.dev/Linear-Time-MST/)

The old benchmark also excluded KKT’s input conversion, risked overflowing a 32-bit cost total, and linked incompatible C++ edge definitions. The current comparison times the conversion and checks the returned edges. A later Google Benchmark campaign fitted *N log N* on all twelve curves of the then-current set-returning build. Neither fit tells us that the verifier was walking every bit in every row. [Implementation and benchmark audit](../kkt-blog-2026-10-15/POST.md#where-my-implementation-broke-the-argument)

## What I could get Lean to check

Both versions of my table can return exactly the same answers. A correctness proof would happily accept the slow one. With Lean, a proof assistant, I could also specify a price for each word operation and ask it to check the bill. It now checks the repaired bit trick, the earlier index each row reads, and a linear bound including initialization.

Lean also checks why the sample works. Imagine examining edges in increasing weight order. If cheaper sampled edges already connect the ends, discard the edge. Otherwise count one survivor, then reveal its coin. A hit joins two groups. Starting with *q* vertices, there can be at most *q* such hits. Since eligibility is settled **before** the toss, sampling with probability *p* gives *p* times the expected survivor count in expected hits. So **expected survivors ≤ q/p**. Sorting is a thought experiment here. The solver never has to sort the graph for this argument.

For the verifier, each non-loop edge inside one sampled tree sends two requests, one per endpoint. An edge between trees sends none. Lean counts even duplicate requests and bounds the total search iterations that service them. An independent path calculation agreed with the C++ request counts and heavy-edge decisions on **all 3,272 labeled forests with up to six vertices**. [Registration proof and executable check](PROOF.md)

Together these pieces give **expected O(edges + vertices)** for the model, conditional on linear remaining work and the stated recursion and sampling conditions. For the C++ I still owe a correspondence between arrays and trees, filter correctness in general, and a bound for the remaining operations. Randomness poses its own puzzle. A 32-bit seed can select at most 2³² streams. Even 33 independent binary decisions have 2³³ possible patterns. A proof about the actual generator needs a weaker property than exact agreement with ideal coins. [Full theorem and open assumptions](PROOF.md)

## How many times will Borůvka read A–H?

Start with eight vertices on a line, A through H. Make the edges A–B, C–D, E–F and G–H the cheapest connections. Make joining neighboring pairs a little more expensive. Make joining the two halves more expensive still. Include a long edge from A to H. In each round Borůvka picks the cheapest way out of every group and merges the groups it has joined.

![Follow A–H. Its endpoints are in different groups at the start of every round, so a Borůvka that retains crossing edges carries it all the way to the final merge.](figures/one-chord.svg)

After A pairs with B, A and H still belong to different groups. A Borůvka that retains crossing edges puts A–H on the list for the next round. It does it again after forming ABCD. KKT can discard A–H as soon as its sample supplies a cheaper path across those groups. That’s the triangle with the 9-edge again, stretched out along the line.

To build the benchmark I added random chords to a much larger core of this shape, priced each by the smallest block containing its ends, and attached three cheap leaves to every core vertex. The first contraction absorbs the leaves. The second pairs the centers. That leaves just **32,768 groups** but **3,964,928 crossing edges**. With a one-in-eight sample the budget is **262,144 survivors in expectation**. I checked the actual first filter edge by edge. **260,517 survived.** [Independent filter replay](../../benchmark/results/root-filter-2026-11-21/README.md)

Roughly half the random chords cross between the left and right halves. They survive to the last core round. Counting surviving chords at every level predicts **7.8857** edge records entering fused Borůvka calls per original edge. The trace gives **7.8861**. At fixed density this gives the retained-edge implementation Θ(*m* log *n*) expected scan work on this idealized family. The comparisons to Prim and Kruskal come from timing. [Counting the chords](DYADIC_VOLUME.md)

Now for a test that surprised me. Keep the topology, vertex labels and input order exactly the same. Shuffle which core edge gets which weight. Which graph should be easier for KKT to filter?

| On the same pair of graphs | Ordered weights | Shuffled weights |
|---|---:|---:|
| First filter discarded | 93.43% | **96.69%** |
| Borůvka contraction rounds | 17 | **8** |
| KKT CPU time | 208 ms | **181 ms** |
| Fused Borůvka CPU time | 269 ms | **147 ms** |

KKT threw away a **larger fraction** after the shuffle, and its CPU time fell by about **28 ms**. It lost because Borůvka saved **122 ms**. The ordered weights exposed what it cost Borůvka to carry edges from round to round. In nine large size-and-density cases, KKT led all seven competitors on all nine ordered graphs and none of their shuffled twins. The table gives eight-call medians on this pair. I checked filter decisions outside the timer. [Paired timings and edge counts](../../benchmark/results/root-filter-2026-11-21/README.md)

![KKT’s time relative to its strongest competitor at each point. Below the parity line KKT leads all seven. The hollow markers use fresh graph and sampling seeds.](../kkt-blog-2026-10-15/assets/current-frontier/crossover.svg)

With two fresh graph and sampler seed pairs at 16 edges per vertex, original Borůvka still won at **4,096 vertices**. At **16,384** KKT took at least **12.78% less time** than every rival. At **262,144** its margin was at least **23.16%**, taking the least favorable paired median across seven competitors, both clocks and both seed pairs. Absolute CPU medians at that last size were **198 ms for KKT, 257 for fused Borůvka, 265 for Kruskal and 423 for Prim**. All 2,368 timed outputs across the campaign matched an independently certified MST. This was the opt-in build, distinct integer weights, one shared M3 Max. [All eight solvers and correctness checks](../../benchmark/results/all-solver-frontier-2026-11-15/README.md)

## Does a made-up graph count?

Richard Lipton introduced *galactic algorithm* to describe the distance between a beautiful asymptotic result and something anyone would actually run. Ken Regan supplied the name. Lipton includes both a crossover too large for terrestrial inputs and the possibility that simpler rivals keep winning on realistic data. Those are different claims. [Lipton’s original essay](https://rjlipton.com/2010/10/23/galactic-algorithms/)

For the claim I carried away from my 2022 experiment, the made-up graph counts. I had taken one binary and one generator as grounds to dismiss KKT. The repaired implementation beats even the competitor that shares its fast contraction code, on a graph that fits on my laptop. That’s why I’m withdrawing the galactic label. For deployment I’d still want an application whose weights organize themselves this way. And size alone can never guarantee a win. Give Borůvka a star. It finishes in one round however many leaves you add.

There’s also a useful distinction between an algorithm and an idea that survives it. Katriel, Sanders and Träff built a simpler algorithm using KKT’s filtering idea and beat Prim on difficult dense inputs. Filtering had earned its keep well before I ran this experiment. [Engineering a filtering MST algorithm](https://ae.iti.kit.edu/documents/people/sanders/papers/filter.pdf)

A slow load raises a different question. I can implement a word read on a laptop. I can’t make every address equally cheap to read. The bound is **model-dependent**. Variable memory latency doesn’t put MST into a new complexity class. A useful next model counts cache misses alongside operations. An ideal cache lets any line occupy any slot. For the map alone, renaming the lines in my replay preserves every reuse, so even that model sees two equivalent layouts. A real cache can restrict which slots a line may occupy. [Frigo and colleagues on the ideal-cache model](https://www.cs.cornell.edu/courses/cs612/2006sp/papers/frigo99.pdf)

In 2022 I thought I needed a bigger graph to learn anything more. Two of the most revealing experiments left the graph exactly the same size. Moving a table changed the price of a read. Shuffling the weights changed the winner.
