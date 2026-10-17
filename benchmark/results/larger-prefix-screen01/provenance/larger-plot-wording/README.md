# Larger figure wording correction

Source-only text patch against the installed reporting source. No worktree file was changed, and no plot or experiment module was imported or rendered.

The output manifest now identifies the selected experimental prefix implementation and states that host quietness was not verified. Each of the three figure footers includes that same caveat. The first footer replaces “accepted” with “selected experimental.” The other interpretation text is retained.

Only six literal string substitutions are made. Reversing those substitutions reproduces the before source byte for byte. There is no arithmetic, data, validation, input selection, plot geometry, or native-inventory change. The extra footer lines require visual inspection on root's next render; this source review does not assert a visual pass.

Before installation, require the installed source hash to equal the recorded before hash. Preserve this whole preparation directory, apply wording.patch to that exact source, and verify the after hash. Root owns installation, rendering, and visual review.
