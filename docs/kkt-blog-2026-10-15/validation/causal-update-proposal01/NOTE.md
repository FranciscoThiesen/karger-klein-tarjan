# Proposed prose-only causal and Lean update

Prepared against the bound POST.md below; the post, builder and publication kit are unchanged. The stream experiment is pending and supplies no result to this proposal.

## Recommended insertion

Insert these two paragraphs immediately after “There are three different claims here: ... None substitutes for the others.” Keep the existing accounting paragraph that follows.

> A later controlled replay made one representation cost visible. I kept the component values, edge order and scalar contraction kernel fixed, but spaced component-map entries 64 bytes apart instead of 4. Across the same 18 inputs, cycles per edge increased by 1.38–2.75 times in one campaign and 1.43–2.71 times with the input order reversed. A control that predecoded the component IDs and performed no map reads stayed within about 0.6% of cycle parity at the largest size. An eight-edge scheduling tile was slower there in both campaigns. These are effects of particular emitted code and address layouts, not a measurement of one cache level or an additive decomposition of contraction time. The full rounds, smaller-case exceptions and both clocks remain in the evidence.
>
> Formal proof would answer a different question. I prepared Lean source for the conditional recurrence arithmetic: if two contractions shrink each child to at most a quarter of the vertices, the ideal sampling lemma holds, and local work is linear, suitable linear coefficients close the bound. That source has not yet been checked by Lean. Proving the sampling lemma, verifier cost, termination and correspondence to the C++ implementation remains separate work; fixed-seed PRNG measurements do not establish the ideal independent-coin assumptions.

These are two concise ordinary paragraphs, and adds no figure, table or heading to the article. It retains the distinction between the historical headline solver and this later isolated selected-source diagnostic. It does not update the historical Google-model paragraph or claim a full-solver speedup from replay results.

## Shorter option

If the article should stay closer to its original scope, insert only the Lean paragraph after the accounting paragraph and put the causal paragraph in the materials/evidence download. The recommended option gives the reader a concrete explanation for why constant logical work need not imply constant runtime.

## Packaging constraint

The builder requires exactly eight figures and two tables in source, preview and publish output. Ordinary paragraph insertion meets that structure. It also only rewrites `downloads/` links and figure paths for publication; direct `../causal-scaling/...` links would fail the published `/assets/` target check. When approved, copy a concise byte-bound evidence note and the Lean source to `downloads/` and link those packaged names, or use a verified public permalink after publication. Do not add an unverified remote link or claim the prepared Lean file compiles. The builder, not this proposal, will regenerate the publication kit and validate links. Root remains owner of rendering and visual review.

Evidence for the proposed ranges is the separately audited forward/reverse dependency replay. The no-map figure is the 1M C/edge padded/dense range 0.995647–1.005370 across the two separately reported campaigns; it is not a confidence interval. The continuous guard establishes checked timing/ownership conditions, not quietness. No result from the new seven-size stream experiment is included.
