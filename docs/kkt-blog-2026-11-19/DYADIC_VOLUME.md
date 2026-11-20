# How long does a chord live?

In the ordered benchmark, write q = n/4 for the number of core vertices and m for the original number of edges. After the three leaves around each center disappear, every component is a dyadic interval. For two neighboring sibling intervals the backbone supplies a connecting edge. Every edge to a different parent interval has a strictly higher weight tier. Each interval therefore selects an edge to its sibling. Induction gives equal-sized blocks of width s = 1, 2, 4, …, q/2 at the start of the successive core rounds.

Consider the retained-edge implementation. A chord is present precisely while its endpoints occupy different blocks. There are q(q−s)/2 unordered vertex pairs of this kind. Exactly B = q/s−1 of them are backbone edges. Of the P = q(q−1)/2−(q−1) possible non-backbone pairs, the generator chooses H = m−n+1 different chords. In the ideal uniform subset model, each pair has inclusion probability H/P. Linearity of expectation gives the exact mean round input

$$
E[m_s] = B + (H/P)\big(q(q-s)/2 - B\big).
$$

The generator uses seeded rejection sampling, so a fixed executable run yields one specific graph. The expectation here describes the idealized generator. It requires equal marginal probabilities for chords and allows dependence among their inclusions.

Sum over s to predict single-round input volume, adding the original m for star contraction. The fused helper starts its first call on the original graph and its remaining calls at s = 2, 8, 32, … . Summing only those inputs predicts its call-input volume. A fused call scans its input multiple times, so these counts measure records presented to calls.

| Vertices at m = 16n | Single rounds, prediction / trace per original edge | Fused calls, prediction / trace per original edge |
|---:|---:|---:|
| 4,096 | 9.491 / 9.486 | 5.084 / 5.082 |
| 16,384 | 11.351 / 11.351 | 6.014 / 6.015 |
| 65,536 | 13.221 / 13.221 | 6.949 / 6.949 |
| 262,144 | 15.094 / 15.095 | 7.886 / 7.886 |

The top-level split alone explains the growth. There are q²/4−1 eligible chords between the left and right halves. Their expected count is H(q²/4−1)/P, asymptotically H/2. Each survives every core round up to and including the final merge's input. At fixed m/n > 1, H is proportional to m. With log₂ q levels, retained Borůvka therefore has **Θ(m log n) expected scan work** on this idealized family, including with two-round fusion. The expectation here is over graph topology. KKT's theoretical expectation, by contrast, concerns its choices on a fixed graph. This argument gives no analogous lower bound for deduplicating Borůvka or Prim. Timings for all seven competitors remain empirical.

The [calculation and replay](../../benchmark/all_solver_frontier/dyadic_volume.py) enumerate every three-chord choice for an eight-center example as a cross-check and read the [four archived traces](../../benchmark/results/all-solver-frontier-2026-11-15/README.md).
