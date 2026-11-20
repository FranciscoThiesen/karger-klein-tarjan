# Maybe KKT is not galactic after all

**Current reading draft.** [The November 19 article](../kkt-blog-2026-11-19/POST.md) follows one example from the sampling lemma to the verified work bound and the measured crossover. This directory preserves the longer prior edition and its evidence.

A focused article for chico.dev, with fourteen figures and separately composed mobile versions. The eight original figures retain their historical data. The follow-ups show repeated hot-entry placement, actual Google Benchmark output-contract fits, a tied-weight work-count witness, full-cost component-map narrowing, current instruction/cycle measurements and a locality-preserving scaling regime. The text distinguishes checked conditional Lean theorems, implementation defects, input assumptions and locality transitions.

The November 9 clarification checks the published paper's explicit support for
equal weights through consistent edge-number tie-breaking. The tied-weight
witness concerns the scalar implementation's omitted ordering, not a limitation
of KKT. Radix ranking is an implementation choice, not a theoretical requirement.

The November 15 extension verifies the median-table algorithm model and its
linear word-RAM ledger, derives a conditional linear aggregate search budget,
and clarifies which recorded families beat Kruskal. All 43 reported declarations
pass the pinned Lean build. The C++ and sampling correspondence remain open.

- [Read the Markdown](POST.md).
- [Build the offline HTML preview locally](#rebuild-the-article-package). Generated HTML is excluded from Git. It follows the site's narrow monospace layout and dark/light color palettes; color scheme follows the reader's system setting.
- [Copy-ready Jekyll package](chico-dev-kkt-post.zip), containing `_posts/` and `assets/`. Extract into a separate directory, then copy those two directories into the blog repository. The date is October 15, 2026; adjust it if publishing later.
- [Publication source](publish/_posts/2026-10-15-Maybe-KKT-Is-Not-Galactic-After-All.md).
- [November causal follow-up](downloads/CAUSAL_FOLLOWUP.md) and [checked Lean model](downloads/LEAN_CHECKED.md).
- [Expanded Lean project, source references and compiler receipts](downloads/lean-implementation-proof.zip).
- [Exact complexity findings](downloads/COMPLEXITY_FINDINGS.md), including the hash-table witness and repeated placement experiment.
- [Output and representation follow-up](downloads/OUTPUT_REFINEMENT.md) and [raw evidence, independent checks and plot sources](downloads/output-refinement-data.zip). Rejected degree packing and forced-wide controls remain included.
- [Evidence and methods](downloads/EVIDENCE.md), [quantitative chart reproduction](downloads/kkt-blog-data.zip), and [checked concept diagrams](downloads/kkt-concepts.zip).

The article gives the strongest result early, explains KKT through a checked eight-vertex example, separates the original defects from later constant reductions, and uses the weight-shuffled twins to explain the crossover. Kruskal's wins, the lower-density reversal, and Google's N log N fits remain visible. The original 2022 code and January 2026 bitmap regression are explicitly distinguished.

## Publication and validation status

The site has not been changed or published. No PR was created. The [standalone checked Lean project](https://github.com/FranciscoThiesen/karger-klein-tarjan/tree/016534527d8d2606c06e7ff205ae05330d018299/lean/kkt_recurrence) is published at commit `01653452` on `codex/kkt-checked-cost-model`. The focused vector API is at `039a8d8e` on `codex/kkt-vector-api`; the rank adapter is at `0473d5b4` on `codex/kkt-weight-ranks`. These separate publication branches exclude the accumulated research archives and generated HTML; they have not been merged into master by this work. The complete new experiment and article remain local on `codex/kkt-output-locality`. Full native experiment reproduction requires the pinned research revisions; the chart downloads and Lean project have their separately documented reproduction scopes.

The article and evidence notes received an independent factual/source review. The original eight desktop/mobile figure layouts were visually reviewed. The added placement figure was also inspected in both layouts, with all per-call ranges and large-input regressions retained. Independent numerical checks recomputed the ratios and chart summaries from archived records. Isolated portable regeneration reproduced all 16 PNGs byte for byte; quantitative SVGs differed only in generated timestamps.

The three November 7 additions and the supplemental rejected-packing figure were
also inspected in desktop and mobile layouts. Separate checkers replay the new
packing and map-width schedules, hashes, timing summaries and work equivalences;
the new evidence ZIP retains raw measurements, not only the exported chart data.
The earlier 16-PNG regeneration claim applies to the original eight figures,
not to the newly added layouts or a new native benchmark campaign.

The Markdown was rendered with Kramdown 2.5.2 and its GFM parser. The builder checks fourteen figures, fourteen responsive sources, nonempty alt text, two tables, unique anchors, local links, publication-path rewrites, and ZIP hashes. The publication kit contains only accepted figures, scoped CSS, the post, and its evidence downloads; rejected figure layouts stay outside it.

The full HTML page has **not** received browser visual QA. Earlier local-file browser navigation was rejected by automatic approval review. No localhost, remote upload, alternate browser, or headless-browser workaround was used. The static page, generated figure pixels, and package structure were checked; those are distinct from a live Jekyll browser review.

## Rebuild the article package

From the repository root:

```sh
/usr/bin/python3 docs/kkt-blog-2026-10-15/scripts/build_blog.py
```

Requires Ruby with `kramdown` and `kramdown-parser-gfm`. This rebuilds `preview.html`, `publish/`, the publication ZIP, and `validation/build.json`; it does not run native solvers, fetch remote data, publish, or change benchmark records. It expects the accepted assets and portable downloads already present. Edit `POST.md`, then rebuild, rather than editing the generated Jekyll copy.

Chart generation from archived native evidence is in `scripts/plot_results.py`. The smaller downloaded replot command intentionally operates on the already exported tables. Its README explains the narrower scope. Concept checks and rendering are in `scripts/draw_concepts.py`.

The November 7 figures use `docs/output-refinement/plot_results.py` with Matplotlib
3.10.7. After the two independent record checkers pass,
`docs/output-refinement/package_evidence.py` copies those accepted figures and
builds the new evidence download. Run the article builder last. These operations
read retained measurements and perform no native timing or publication.

The validation directory records exact hashes and scopes for factual, numerical, visual, and package checks. A passing chart replot is not evidence of a new benchmark run or a native rebuild.
