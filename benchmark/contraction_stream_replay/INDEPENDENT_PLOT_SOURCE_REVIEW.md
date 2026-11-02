# Independent stream-plot source review

SOURCE PASS for held plot `6fb0c87d6fe6159858603fc7072f3bca09dd7a89ab8b3a0b4715302e0f622fbf`. Exact origin delta and all preparation/dependency hashes match. No source edits, experiment imports or rendering were performed for this review.

The loader requires one complete accepted 42-child analysis, the exact analyzer hash, all 840 calls (including 168 warmups), 168 aggregates, all 168 coherent contrasts and 840 round contrasts. It independently reconstructs each plotted four-call CPU total divided by 4m and each observed single-call range. Placement ratios are padded/dense coherent totals; whiskers are the four paired-round extrema, not confidence intervals. The whole contrast matrix is checked even though these two figures display only the placement contrasts.

Each figure preserves all 84 points: 3 families, 2 kernels, 2 seeds and 7 dyadic sizes, as 12 curves. Both use a shared linear y-axis from zero through the maximum observed range. The ratio plot retains parity at one and labels stream as a no-map control. Kernel colors and seed styles agree. Top-axis transforms use 16m / 2^20 bytes, with the family-specific m/n; the labels describe one Edge payload, not live memory or transfers. Dense map labels 64–4096 KiB and the approximately 1–64 MiB padded span are correct. No fits, size exclusion, seed pooling or campaign pooling is introduced.

The geometry reserves separate space for the upper payload axes, family titles, legend and four-line footer. Pixel readability remains root's actual-render review; this source review does not claim rendered-image QA or certified runtime causality.
