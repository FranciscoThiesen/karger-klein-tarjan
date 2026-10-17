# Capture01 counted-rate and wall-ratio companion

One standalone two-panel scientific figure: all 48 child coherent counted cycles/original CPU ns in launch order, with P-total equality versus non-equality markers; all 24 paired wall ratios, including the 1.93× loss. Exact 72-row plot CSV plus PNG/SVG/PDF/render hashes. Counter rate is not a direct frequency observation; P equality does not mean pinned execution. No data are filtered. Original paired plot is unchanged.

Root only, after capture02 closes:

```sh
/Users/random_person/.venvs/py314/bin/python /private/tmp/kkt-fused-boruvka-rate-wall-plot-prep/plot.py --output /private/tmp/kkt-fused-boruvka-rate-wall-figures01
```

Root must inspect the original-resolution PNG and write ROOT_VISUAL_REVIEW.json binding render_sha256 and png_sha256. Source-only preparation; no imports, tests, rendering or native work.

Capture02 has a separate timing-quality rejection: the bounded root pmset log records a Dark Wake Thermal Emergency sleep at 2026-10-17 08:01:06 -0700, duration 942 seconds, ending with DarkWake at 08:16:48. Original raw data and validator PASS are unchanged. The figure explicitly discloses this and hash-binds the log/provenance. No certified runtime or physical-frequency claim is made.
