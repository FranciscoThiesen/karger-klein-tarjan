# Unmeasured follow-ups

## Map-width eligibility is not a profitability condition

Having at most 65,536 components establishes that labels fit in 16 bits. It
does not establish that converting all `n` original-vertex labels is worthwhile.
Conversion adds an `O(n)` pass; the opportunity to recover that cost depends on
subsequent edge scans. The measured dense 32K window improves modestly, while
sparse controls offer little benefit. A large pair of stars joined by one
heavier edge can leave two first components and then terminate after the next
round. Its end-to-end response to conversion is unmeasured. This is a useful
future sparse control, not a demonstrated regression or a reason to alter the
current benchmark matrix after seeing results.

Any density/work-based dispatch policy must be compared as a new complete
policy with its own overhead, across retained wins and losses. The present
candidate stays opt-in; representation safety alone is not enough to make it
the default.

## Sampling capacity still assumes half sampling

In the inspected research source, `sample_edges` reserves `m/2` edge records
before selecting the opt-in probability. The selected policy accepts each edge
with probability `1/8`, so that capacity is four times the ideal expected sample
size. This is a possible constant-factor improvement, not an additional
logarithmic operation count.

A policy-aware `m/4` reservation would halve capacity while retaining twice the
mean for eighth sampling. Reserving only `m/8` instead can trigger growth when
the sample exceeds its mean, an event with probability near one half for large
ideal binomial samples. Capacity growth remains amortized linear, but an
additional allocation and record copy could erase a memory saving. These are
model observations; no alternative reservation policy was measured here.

Reserved capacity is not the same as touched or resident memory. `vector::reserve`
does not construct its unused elements. The allocator, virtual-memory backing
and subsequent writes determine how many pages become resident. A smaller
reservation therefore does not automatically reduce cache misses, resident
memory or elapsed time. Merely multiplying capacity by `sizeof(Edge)` would
not establish any of those effects.

A useful comparison would preserve graph order, sampling draws, seed schedule,
solver configuration and output contract; include every allocation, growth copy
and destruction; record actual size/capacity and growth counts; and measure
full-solver time and peak resident memory under the same lifecycle controls.
Both policies need the existing exact-MSF correctness gates. Retain cases where
smaller capacity regresses. This candidate remains unimplemented and unmeasured.
