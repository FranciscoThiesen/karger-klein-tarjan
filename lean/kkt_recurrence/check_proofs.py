#!/usr/bin/env python3
"""Build the pinned Lean project and record checked-source/axiom provenance.

The optional external build directory keeps dependencies out of a source checkout.
Install Lean and fetch the pinned mathlib cache before running this checker.
This checks proof compilation and provenance, not C++ refinement or benchmarks.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lake', default='lake')
    parser.add_argument('--build-dir', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = Path(__file__).resolve().parent
    repo = source.parents[1]
    build = (args.build_dir or source).resolve()
    output = args.output.resolve()
    if output.exists():
        parser.error('output directory already exists; choose a new validation run')
    sources = sorted(source.glob('*.lean')) + [source / name for name in
        ('lean-toolchain', 'lakefile.toml', 'lake-manifest.json')]
    before = {p.name: digest(p) for p in sources}
    if build != source:
        build.mkdir(parents=True, exist_ok=True)
        for path in sources:
            shutil.copy2(path, build / path.name)
    output.mkdir(parents=True)

    def run(label, command, cwd=build):
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
        (output / (label + '.stdout')).write_text(result.stdout)
        (output / (label + '.stderr')).write_text(result.stderr)
        if result.returncode:
            print(result.stdout + result.stderr, file=sys.stderr)
            raise RuntimeError(f'{label} exited {result.returncode}; logs retained in {output}')
        return result.stdout + result.stderr

    version = run('lean-version', [args.lake, 'env', 'lean', '--version']).strip()
    if not version.startswith('Lean (version 4.24.0,'):
        raise RuntimeError(f'unexpected compiler: {version}')
    log = run('project-build', [args.lake, 'build'])
    expected = set()
    for path in sources:
        if path.suffix == '.lean':
            expected.update(re.findall(r'^#print axioms ([\w.]+)\s*$', path.read_text(), re.M))
    reports = {}
    for name, axioms in re.findall(r"'([\w.]+)' depends on axioms: \[([^\]]*)\]", log):
        reports[name] = sorted(a.strip() for a in axioms.split(',') if a.strip())
    for name in re.findall(r"'([\w.]+)' does not depend on any axioms", log):
        reports[name] = []
    allowed = {'propext', 'Classical.choice', 'Quot.sound'}
    if not expected or expected != set(reports):
        raise RuntimeError(f'axiom-report mismatch: expected {expected}, received {set(reports)}')
    for name, axioms in reports.items():
        if not set(axioms) <= allowed:
            raise RuntimeError(f'unapproved axiom dependency: {name}: {axioms}')
    if 'sorryAx' in log or re.search(r'\b(?:error|warning):', log):
        raise RuntimeError('build contains an admission, error, or warning; inspect retained logs')
    after = {p.name: digest(p) for p in sources}
    if before != after or any(digest(build / p.name) != before[p.name] for p in sources):
        raise RuntimeError('source changed during verification')
    manifest = json.loads((build / 'lake-manifest.json').read_text())
    dependencies = {}
    for package in manifest['packages']:
        path = build / manifest['packagesDir'] / package['name']
        revision = subprocess.check_output(['git', '-C', str(path), 'rev-parse', 'HEAD'], text=True).strip()
        if revision != package['rev']:
            raise RuntimeError(f'dependency revision mismatch: {package["name"]}')
        dependencies[package['name']] = revision
    cpp = ['verifier/median_table.hpp', 'verifier/verifier_v2.cpp',
           'verifier/experimental_compressed_queries.hpp', 'kkt/kkt.cpp',
           'kkt/experimental_multigraph_contraction.hpp', 'kkt/experimental_eighth_sampling.hpp']
    result = {
        'schema': 'kkt_lean_checked_local_obligation_v1',
        'status': 'pass',
        'lean_version': version,
        'command': [args.lake, 'build'],
        'sources': before,
        'dependencies': dependencies,
        'source_reference_cpp_sha256': {p: digest(repo / p) for p in cpp},
        'axiom_reports': reports,
        'admitted_or_custom_axioms_in_reported_dependencies': False,
        'logs': {p.name: digest(p) for p in sorted(output.iterdir()) if p.is_file()},
        'trust': 'Lean default kernel/import trust; official cached dependency oleans',
        'scope': 'Ideal finite sampling scan, recursive cost composition, median-table, verifier search and edge-to-row registration models. Full C++ refinement, its seeded sampler law, remaining local operations and hardware timing require separate arguments.',
    }
    (output / 'VALIDATION.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': 'pass', 'printed_declarations': len(reports),
                      'receipt': str(output / 'VALIDATION.json')}, indent=2))


if __name__ == '__main__':
    main()
