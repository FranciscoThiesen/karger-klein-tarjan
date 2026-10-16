# Build metadata archive

`archive_build_metadata.py` is a standalone stdlib utility outside the frozen build/capture inventory. It imports no experiment module and launches no processes. Prepared during Google timing and executed after the completed campaign. All four synthetic test groups passed. The actual build-metadata01 archive reports metadata-copy-pass for 240 files totaling 893,206 bytes before its manifest; no native artifacts were copied.

Run only after timing is complete, in the quiet window. Inspect the plan, then copy into a new result directory:

```sh
python3 benchmark/packed_minimum/archive_build_metadata.py plan \
  --build .build/packed-minimum/build01 \
  --google-build .build/packed-minimum/google-build01

python3 benchmark/packed_minimum/archive_build_metadata.py copy \
  --build .build/packed-minimum/build01 \
  --google-build .build/packed-minimum/google-build01 \
  --output benchmark/results/packed-minimum-2026-10-16/build-metadata01
```

The archive preserves exact `build.json` bytes and original SHA256, all compile/link receipt JSON and stdout/stderr, and the small parent C++ source/header snapshot. The manifest records the original paths, exclusions, copied sizes/hashes and declared native references. The Google record must refer to the selected candidate record with its exact hash. Every copied owned receipt must report success, known exit and an empty process group; receipt/log hashes and recorded command lists must agree. Parent source snapshots must match their declared hashes. These checks concern copied metadata; they are not a substitute for either experiment build validator.

Object files, executables, library archives, caches and dSYM are not copied or read. Other files outside the explicit allowlist are also omitted. Individual selected files are limited to 16 MiB and each source directory's total selected bytes to 64 MiB. Symlink directories are skipped without traversal; selected metadata files that are symlinks or executable fail closed. Sources must stay unchanged during copying. A copy is complete only when its archive manifest says `metadata-copy-pass`; ordinary exceptions retain a failed manifest. A retry uses a new destination.

Absolute references in the original records are deliberately unchanged. The committed copy **cannot replace original build verification**: those validators still need ignored local native artifacts and external dependency provenance. `archive.json` calls its successful state `metadata-copy-pass` to preserve that distinction.

Directory-entry/stat inspection during the active campaign found 230 selected candidate files (645,860 bytes: 193 receipt/log/build files plus 37 parent source files) and 10 selected Google files (247,346 bytes). Combined copies should occupy 893,206 bytes before the archive manifest. These counts and sizes are provisional and should be checked against the eventual plan. No native artifact was read for this estimate.

For the eventual commit, retain production delta and focused test; frozen runners/protocols and pure test sources; all raw timing/work/phase/control/Google records and certificates, ownership receipts and environment/release records; independent arithmetic/codegen review; compact report/figures; and these archived build metadata. Keep generated objects/binaries/dSYM/cache outside the commit. The correctness raw stdout is approximately 9.23 MB and should be kept because it carries the differential evidence; its native objects/binaries add approximately 37.64 MB and should be excluded. Avoid a broad `git add` before checking staged filenames and sizes.
