# Capture01 counted-rate and wall-ratio companion

One standalone two-panel scientific figure: all 48 child coherent counted cycles/original CPU ns in launch order, with P-total equality versus non-equality markers; all 24 paired wall ratios, including the 1.93× loss. Exact 72-row plot CSV plus PNG/SVG/PDF/render hashes. Counter rate is not a direct frequency observation; P equality does not mean pinned execution. No data are filtered. Original paired plot is unchanged.

Root only, after capture02 closes:

```sh
/Users/random_person/.venvs/py314/bin/python /private/tmp/kkt-fused-boruvka-rate-wall-plot-prep/plot.py --output /private/tmp/kkt-fused-boruvka-rate-wall-figures01
```

Root must inspect the original-resolution PNG and write ROOT_VISUAL_REVIEW.json binding render_sha256 and png_sha256. Source-only preparation; no imports, tests, rendering or native work.
