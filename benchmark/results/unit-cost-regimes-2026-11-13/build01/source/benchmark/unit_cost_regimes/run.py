#!/usr/bin/env python3
"""Run one authorized frozen unit-cost-regimes campaign, without exclusions."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = ['local_grid','permuted_grid','tiled_forest256','permuted_tiled_forest256']
SIZES = [16384,65536,262144,1048576]
SEEDS = [19000013,19000043]
SHUFFLE_SEED = 20261113


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def host():
    return dict(utc_ns=time.time_ns(),platform=platform.platform(),machine=platform.machine(),
        load_average=os.getloadavg(),logical_cpus=os.cpu_count(),
        geometry=subprocess.check_output(['sysctl','hw.model','hw.machine','hw.memsize',
            'hw.ncpu','hw.physicalcpu','hw.logicalcpu','hw.cachelinesize','hw.l1icachesize',
            'hw.l1dcachesize','hw.l2cachesize','hw.l3cachesize'],text=True,stderr=subprocess.STDOUT),
        processes=subprocess.check_output(['ps','-axo','pid,pcpu,comm'],text=True),
        memory=subprocess.check_output(['vm_stat'],text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--order',choices=['forward','reverse'],required=True)
    parser.add_argument('--work',action='store_true')
    args = parser.parse_args()
    args.build = args.build.resolve(); args.output = args.output.resolve()
    build = json.loads(args.build.read_text())
    assert build['status'] == 'pass'
    source_root = args.build.parent/build['source_relative']
    def sources_match():
        for rel,digest in build['source_sha256'].items():
            assert sha(source_root/rel) == digest, 'snapshot changed: '+rel
        for rel,digest in build['experimental_sha256'].items():
            assert sha(ROOT/rel) == digest, 'harness changed: '+rel
    sources_match()
    kind = 'work' if args.work else 'native'
    executable = build['builds'][kind]
    assert sha(executable['binary']) == executable['binary_sha256']
    matrix = [(family,n,seed) for family in FAMILIES for n in SIZES for seed in SEEDS]
    random.Random(SHUFFLE_SEED).shuffle(matrix)
    if args.order == 'reverse':
        matrix.reverse()
    assert len(matrix) == 32
    args.output.mkdir(parents=True,exist_ok=False)
    capture = dict(schema='kkt_unit_cost_regimes_capture_v1',status='incomplete',kind=kind,order=args.order,
        base_revision=build['base_revision'],shuffle_seed=SHUFFLE_SEED,
        build=os.path.relpath(args.build,args.output),build_sha256=sha(args.build),
        binary_sha256=executable['binary_sha256'],source_sha256=build['source_sha256'],cases=[],host_before=host())
    def save():
        (args.output/'CAPTURE.json').write_text(json.dumps(capture,indent=2)+'\n')
    save()
    for ordinal,(family,n,seed) in enumerate(matrix):
        name = f'{ordinal:02d}-{family}-{n}-{seed}'
        command = [executable['binary'],family,str(n),str(seed),'42',args.order]
        row = dict(name=name,family=family,n=n,graph_seed=seed,solver_seed=42,command=command,status='incomplete')
        capture['cases'].append(row); save()
        started = time.monotonic_ns()
        stdout_path = args.output/(name+'.stdout.jsonl'); stderr_path = args.output/(name+'.stderr.txt')
        row.update(stdout=stdout_path.name,stderr=stderr_path.name)
        with stdout_path.open('w') as stdout, stderr_path.open('w') as stderr:
            child = subprocess.Popen(command,text=True,stdout=stdout,stderr=stderr)
            row['pid'] = child.pid; save()
            try:
                child.wait(timeout=1200)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait()
                row.update(status='timeout',exit_code=child.returncode,elapsed_ns=time.monotonic_ns()-started,
                           stdout_sha256=sha(stdout_path),stderr_sha256=sha(stderr_path))
                capture['failure'] = 'child timeout; partial raw output retained'; save()
                raise
            except BaseException:
                child.kill(); child.wait()
                row.update(status='interrupted',exit_code=child.returncode,elapsed_ns=time.monotonic_ns()-started,
                           stdout_sha256=sha(stdout_path),stderr_sha256=sha(stderr_path))
                capture['failure'] = 'controller interrupted; partial raw output retained'; save()
                raise
        row.update(exit_code=child.returncode,elapsed_ns=time.monotonic_ns()-started,
                   stdout_sha256=sha(stdout_path),stderr_sha256=sha(stderr_path)); save()
        if child.returncode:
            row['status'] = 'failed'; capture['failure'] = 'child failed; raw output retained'; save()
            raise RuntimeError(f'{name}: child exited {child.returncode}')
        try:
            records = [json.loads(line) for line in stdout_path.read_text().splitlines()]
            facts = records[0]
            assert facts['pid'] == child.pid and facts['type'] == 'case'
            assert facts['family'] == family and facts['n'] == n and facts['graph_seed'] == seed
            grid = family in ('local_grid','permuted_grid')
            expected_m = 2*n-2*math.isqrt(n) if grid else 8*n
            components = 1 if grid else n//256
            assert facts['m'] == expected_m and facts['N'] == n+expected_m
            assert facts['components'] == components and facts['selected'] == n-components
            assert facts['tile_vertices'] == (0 if grid else 256)
            assert facts['result_contract'] == 'vector' and facts['solver_seed'] == 42
            assert facts['reverse'] == (args.order == 'reverse')
            assert records[-1] == dict(type='complete',status='pass',calls=1 if args.work else 14,noops=0 if args.work else 2)
            if args.work:
                assert len(records) == 3 and records[1]['oracle'] == 'pass' and records[1]['input_unchanged']
            else:
                calls = [r for r in records if r['type'] == 'call']
                noops = [r for r in records if r['type'] == 'noop']
                assert len(records) == 18 and len(calls) == 14 and len(noops) == 2
                assert sum(r['warmup'] for r in calls) == 2
                for index,r in enumerate(calls):
                    round_index = index//2-1
                    observed_first = not ((round_index >= 0 and round_index%2 == 1) != (args.order == 'reverse'))
                    expected_mode = 'observed' if observed_first == (index%2 == 0) else 'plain'
                    assert r['call'] == index and r['round'] == round_index and r['mode'] == expected_mode
                    assert r['oracle'] == 'pass' and r['input_unchanged'] and r['selected'] == facts['selected']
                    assert r['output_fingerprint'] == facts['output_fingerprint']
                for r in calls+noops:
                    assert r['pid'] == child.pid and r['clock_guard'] == 'pass'
                    if r['mode'] == 'observed':
                        assert r['observation']['pid'] == child.pid and r['observation']['validation'] == 'pass'
                    else:
                        assert r['observation'] is None
        except Exception:
            row['status'] = 'failed-validation'; capture['failure'] = 'raw output validation failed'; save(); raise
        row['status'] = 'pass'; save()
        print(f'{ordinal+1}/32 {name}: pass ({row["elapsed_ns"]/1e9:.1f}s)',flush=True)
    sources_match()
    assert sha(executable['binary']) == executable['binary_sha256']
    capture['host_after'] = host(); capture['status'] = 'pass'; save()


if __name__ == '__main__':
    main()
