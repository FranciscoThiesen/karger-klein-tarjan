# Reporting-only corrections, prepared and unexecuted

The first section changes exactly one documentation binding path in the installed work-vs-time plotter: `README.md` becomes the actual installed `WORK_VS_TIME_PLOT.md`. No data, arithmetic, plot selection, or rendering code changes. The failed `work-vs-time01` and `reporting-queue01` remain untouched.

The second section changes exactly two mock declarations in the working-set arithmetic tests from a shared mutable return tuple to a callable returning a fresh proof dictionary on every call. The analyzer legitimately extends that dictionary during reload; reusing it made a later corruption test fail at the earlier proof/matrix check. The negative corruption and expected `CSV cells` rejection remain unchanged. Production analyzer, data, and validators remain byte-identical; failed `reporting-queue02` is retained.

Root installs each `after.py` only after verifying the exact installed before hash, retaining this complete package in provenance. Root then reruns the existing eight working-set arithmetic groups and creates a fresh exclusive figure/analysis attempt. This package has not imported source modules, executed tests, rendered figures, or launched native work. The original preparation packages and installed files are unchanged by preparation.
