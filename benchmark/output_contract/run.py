#!/usr/bin/env python3
"""Build and run the real, pinned Google Benchmark output-contract experiment."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
DEPENDENCY = Path('/Users/random_person/Desktop/kkt-benchmark-dependencies/google-benchmark-v1.5.2-attempt04')
LIBRARY = Path('/Users/random_person/Desktop/kkt-eighth-sampling/bin/current-complexity/library-build-attempt04/src/libbenchmark.a')
EXPECTED_LIBRARY_SHA = 'dc6b2bda7f4c9cdd383a6ffcce031577b27c922f925b34a3f70c0b8916c76cf2'
SOURCES = ['benchmark/output_contract/main.cpp', 'kkt/kkt.cpp', 'verifier/verifier_v2.cpp', 'lca/lca.cpp', 'union_find/union_find.cpp']

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def host():
    return dict(utc_ns=time.time_ns(), load_average=os.getloadavg(), logical_cpus=os.cpu_count(),
                platform=platform.platform(), processes=subprocess.check_output(
                    ['ps', '-axo', 'pid,pcpu,comm'], text=True))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--run-built', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    assert sha(LIBRARY) == EXPECTED_LIBRARY_SHA, 'pinned library changed'
    sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
    products = ROOT / '.build/output-contract'; products.mkdir(parents=True, exist_ok=True)
    binary = products / 'native'
    bound = SOURCES + ['benchmark/output_contract/run.py']
    # Bind the headers used by the default build, not unrelated new experiments.
    bound += ['kkt/kkt.hpp', 'kkt/random_sampling.hpp', 'kkt/experimental_eighth_sampling.hpp',
              'common/edge.hpp', 'common/work_stats.hpp', 'common/phase_stats.hpp',
              'verifier/verifier_v2.hpp', 'verifier/median_table.hpp',
              'lca/lca.hpp', 'union_find/union_find.hpp']
    metadata = dict(status='incomplete', source_sha256={p:sha(ROOT/p) for p in sorted(bound)},
        google_benchmark=dict(version='1.5.2', commit='73d4d5e8d6d449fc8663765a42aa8aeeee844489',
          library=str(LIBRARY), library_sha256=sha(LIBRARY),
          public_header_sha256=sha(DEPENDENCY/'include/benchmark/benchmark.h'),
          complexity_source_sha256=sha(DEPENDENCY/'src/complexity.cc')),
        timed_scope='Full default KKT call plus output destruction; prebuilt input. Distinct return contracts, explicitly labeled.',
        orders=['forward', 'reverse'], host_before=host(), commands=[])
    def save(): (args.output/'receipt.json').write_text(json.dumps(metadata, indent=2)+'\n')
    command = ['/usr/bin/arch','-arm64','/usr/bin/clang++','-std=c++17','-O3','-march=native',
        '-Wall','-Wextra','-UNDEBUG','-isysroot',sdk,'-I'+str(ROOT),'-I'+str(DEPENDENCY/'include')]
    command += [str(ROOT/p) for p in SOURCES] + [str(LIBRARY), '-lpthread', '-o', str(binary)]
    metadata['commands'].append(command); save()
    if args.run_built:
        build = json.loads(args.run_built.read_text())
        assert build['status'] == 'build_pass'
        assert build['source_sha256'] == metadata['source_sha256']
        assert build['google_benchmark'] == metadata['google_benchmark']
        assert build['binary_sha256'] == sha(binary)
        metadata['build_receipt_sha256'] = sha(args.run_built)
    else:
        p = subprocess.run(command, text=True, capture_output=True)
        (args.output/'build.stdout').write_text(p.stdout); (args.output/'build.stderr').write_text(p.stderr)
        metadata['build_exit_code'] = p.returncode; save(); p.check_returncode()
    metadata['binary_sha256'] = sha(binary)
    if args.build_only:
        metadata['status'] = 'build_pass'; save(); return
    for order in metadata['orders']:
        cmd = [str(binary), order, '--benchmark_color=false',
               '--benchmark_out='+str((args.output/(order+'.json')).resolve()), '--benchmark_out_format=json']
        metadata['commands'].append(cmd); save()
        start = time.monotonic_ns()
        p = subprocess.run(cmd, text=True, capture_output=True, timeout=240)
        (args.output/(order+'.stdout')).write_text(p.stdout); (args.output/(order+'.stderr')).write_text(p.stderr)
        metadata[order] = dict(exit_code=p.returncode, elapsed_ns=time.monotonic_ns()-start,
            json_sha256=sha(args.output/(order+'.json')))
        save(); p.check_returncode()
    metadata['host_after'] = host()
    metadata['status'] = 'pass'; save()
    print(json.dumps(dict(status='pass', output=str(args.output))))

if __name__ == '__main__': main()
