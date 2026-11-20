# Packing within a page

At 65,536 vertices, a prior experiment on the first contraction's map loop
found that grouping its hot entries both reduced the number of lines and
reduced the number of pages used by those entries. Can grouping them within
each original page produce a speedup while preserving the original map
page-reference sequence?

Run the two original graph seeds 19000013 and 19000043, leaf_hierarchy4,
32 edges per vertex, on this M3 Max. Compare original labels, stable hot-first
packing within each map page, and stable hot-first packing across the whole map.
Use the existing map-checksum and predecoded stream kernels. Run six rotations
of the six conditions per child after a warmup of each. Reverse the base
condition order and seed order in a second process campaign. Include all
observations. Record monotonic-raw wall time, process CPU time, continuous-clock
interval and raw V6 task counters. Compute paired medians within each graph
seed and campaign. Compare all arms, both clocks and the no-map controls.

The prediction for the within-page placement is fewer hot occupied lines at
the same sequence of virtual map pages and lower mapped CPU time. We use a
20% median reduction in every seed/order and a no-map CPU ratio within 10% of
parity as a descriptive screen. A finding outside that screen is retained.
The within-page permutation is checked for every logical vertex and each
encoded edge is checked against the trace after each call. The edge buffer,
map allocation, function and value sequence are held fixed within the child.
Preparation is outside the timer. A positive result would identify sensitivity
to within-page placement. Attributing the benefit to a particular physical
cache or measuring production speedup requires other experiments.
