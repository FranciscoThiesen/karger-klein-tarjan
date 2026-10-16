# Ideas from other graph implementations

These readings inform hypotheses; none supplies measurements of this repository
or this M3 Max. The packed experiment was already frozen before these papers
were consulted. Its graph matrix and acceptance criteria are unchanged.

## Locality is a separate resource from operation count

Cong and Sbaraglia's *A Study on the Locality Behavior of Minimum Spanning Tree
Algorithms* analyzes reuse distances and cache behavior in Prim, Kruskal and
Borůvka implementations. Their Borůvka analysis distinguishes the footprint of
per-vertex auxiliary state from the larger graph footprint. It also cautions
against treating temporal locality alone as a sufficient predictor: spatial
locality and the number of accesses matter too.
([Paper, sections 3.1–3.3](https://static.aminer.org/pdf/PDF/000/251/215/a_study_on_the_locality_behavior_of_minimum_spanning_tree.pdf))

Our inference is to distinguish three quantities in the minimum scan: total
allocated state, the state read on every comparison, and the scattered old-edge
records reached through indices. Packing removes the last access but enlarges
the first comparison array. A future split cost/index representation could
reduce the comparison-read footprint while keeping total bytes unchanged.
Whether index-update traffic defeats that benefit requires measurement.

## Topology reconstruction can be expensive

MASTIFF studies parallel MSF on graphs with skewed degree distributions. It
avoids repeated topology rewriting and exempts a large component from
minimum-edge processing. Its measurements and design are specific to that
algorithm, workload and parallel setting.
([Authors' paper](https://blogs.qub.ac.uk/wp-content/uploads/sites/52/2022/06/MASTIFF-Authors-Copy.pdf))

The transferable question is how much of our time constructs or retains graph
representations, rather than deciding which edges survive. Releasing dead
vectors is a narrow test of representation lifetime. Adopting component
exemption would change contractions and random trajectories and needs a
separate algorithm experiment; it is not part of this patch.

## Sampling must be studied together with contraction

Brodal and coauthors experimentally tune KKT-style sampling in an external-memory
**connected-components** implementation. They examine contraction choices,
sampling probabilities and recursion balance, finding useful tuned cases.
This is a different problem and memory model; it is not an MST result or
evidence of a crossover for this code.
([SEA 2021 paper](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SEA.2021.23))

The useful methodological connection is to inspect the whole recursion tree
and root work, while keeping the sampling policy fixed during a representation
experiment. Changing the sampling rate while changing minima would obscure
which intervention helped. The present experiment therefore preserves every
random draw and checks the existing work trajectory.

## Constant-time queries have more than one implementation

Schieber and Vishkin give a different LCA data structure with linear time and
space preprocessing and constant-time queries. Its existence matters here:
the current Euler-tour/RMQ representation is an implementation choice, not a
requirement of KKT's expected-linear bound.
([Original paper](https://doi.org/10.1137/0217079))

This is a possible later algorithm-level comparison, not a measured improvement
or an implemented replacement. The immediate, narrower experiments keep the
current RMQ algorithm and change its data layout. That lets us test whether
dependent loads and the active table footprint are expensive before replacing
the query algorithm itself. Any replacement would need independent ancestor
oracles, complete verifier checks, and its own accounting of preprocessing
work; an O(1) query bound alone does not predict the faster implementation.
