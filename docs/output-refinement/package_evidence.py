#!/usr/bin/env python3
"""Package replayable records and authoring material; never publish or include HTML."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BLOG = ROOT/'docs/kkt-blog-2026-10-15'
ALLOWED = {'.py','.md','.hpp','.cpp','.json','.jsonl','.csv','.txt','.svg','.png',
           '.stdout','.stderr','.diff'}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    for name in ('LOCALITY_CHECKS.json','MAP_WIDTH_CHECKS.json'):
        assert json.loads((HERE/name).read_text())['status']=='pass'
    assert json.loads((ROOT/'docs/hardware-refresh/CHECKS.json').read_text())['status']=='pass'
    assert json.loads((ROOT/'docs/unit-cost-regimes/CHECKS.json').read_text())['status']=='pass'
    for order in ('forward','reverse'):
        capture=ROOT/f'benchmark/results/map-width-2026-11-07/capture-{order}01/CAPTURE.json'
        assert json.loads(capture.read_text())['status']=='pass'
    assets=BLOG/'assets/output-refinement'
    assets.mkdir(parents=True,exist_ok=True)
    for name in ('output-contract','tie-regime','map-width'):
        for variant in ('','-mobile'):
            for extension in ('.svg','.png'):
                source=HERE/'figures'/(name+variant+extension)
                shutil.copy2(source,assets/source.name)
    for variant in ('','-mobile'):
        for extension in ('.svg','.png'):
            source=ROOT/'docs/hardware-refresh/figures'/('hardware-accounting'+variant+extension)
            shutil.copy2(source,assets/source.name)
    for variant in ('','-mobile'):
        for extension in ('.svg','.png'):
            source=ROOT/'docs/unit-cost-regimes/figures'/('unit-cost-regimes'+variant+extension)
            shutil.copy2(source,assets/source.name)
    directories=[
        'benchmark/output_contract','benchmark/results/output-contract-2026-11-07',
        'benchmark/tied_weight_regime',
        'benchmark/output_locality','benchmark/results/output-locality-2026-11-07',
        'benchmark/map_width','benchmark/results/map-width-2026-11-07',
        'benchmark/hardware_refresh','benchmark/results/hardware-refresh-2026-11-09',
        'docs/hardware-refresh',
        'benchmark/unit_cost_regimes','benchmark/results/unit-cost-regimes-2026-11-13',
        'docs/unit-cost-regimes',
        'docs/output-api','docs/output-refinement',
    ]
    files={p for directory in directories for p in (ROOT/directory).rglob('*')
           if p.is_file() and p.suffix in ALLOWED and '__pycache__' not in p.parts
           and p.name not in {'PACKAGE.json','VALIDATION.json'}}
    files.update(ROOT/'kkt'/name for name in (
        'experimental_weight_ranks.hpp','experimental_vertex_layout.hpp',
        'experimental_narrow_contraction.hpp'))
    # The archive manifests the data needed to replay arithmetic/plots. Absolute
    # build paths in historical receipts are evidence, not portable executable paths.
    manifest={str(p.relative_to(ROOT)):sha(p) for p in sorted(files)}
    readme='''# November output, representation and whole-solver accounting experiments

Start with `docs/output-refinement/RESULTS.md`. Raw observations, failed attempts,
separate controls, exact source/build bindings, arithmetic checks and plot sources
are retained. No HTML, native executable, dependency library or old ZIP is included.

From the extracted root, run the independent checkers with Python 3:

    python3 docs/output-refinement/check_locality.py
    python3 docs/output-refinement/check_map_width.py
    python3 benchmark/hardware_refresh/check.py --output /tmp/kkt-hardware-checks.json
    python3 benchmark/unit_cost_regimes/check.py --output /tmp/kkt-unit-cost-checks.json

The November 9 current-vector refresh is described in
`docs/hardware-refresh/RESULTS.md`. Its raw task-counter snapshots, opposite
campaign orders, separate logical-work capture and exact rational decomposition
are included. The checker reconstructs them without running a native benchmark.

The November 13 locality-preserving control is in `docs/unit-cost-regimes/RESULTS.md`.
Its complete matrix, including failed flatness controls, is independently replayable.
The restricted tiled-family result does not prove the general implementation bound.

The plotting script uses Matplotlib 3.10.7. It reads the retained analyses without
refitting observations. It generates desktop/mobile SVG and PNG figures.

Native replay additionally needs the pinned research revisions, source overlays,
toolchains and external Google Benchmark library named in each protocol/receipt.
This download is not a self-contained native build environment. The focused public
vector and weight-ranking branches do not contain the full research history.
Historical cross-references in the full report also require that research checkout.
Recorded absolute paths identify the original captures; they are not instructions
to overwrite those locations on another machine.

The controls use different explicitly documented result contracts across studies.
Only comparisons within a study share its measurement interval. These are busy-host
measurements, not confidence intervals or hardware-miss-counter attributions.
'''
    target=BLOG/'downloads/output-refinement-data.zip'
    with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        archive.writestr('README.md',readme)
        archive.writestr('MANIFEST.json',json.dumps(manifest,indent=2)+'\n')
        for path in sorted(files):
            archive.write(path,str(path.relative_to(ROOT)))
    with zipfile.ZipFile(target) as archive:
        assert archive.testzip() is None
        assert not any(name.endswith(('.html','.zip')) for name in archive.namelist())
        for name,digest in manifest.items():
            assert hashlib.sha256(archive.read(name)).hexdigest()==digest
    result=dict(status='pass',files=len(manifest),archive=str(target.relative_to(ROOT)),
                archive_sha256=sha(target),bytes=target.stat().st_size,published=False)
    (HERE/'PACKAGE.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':
    main()
