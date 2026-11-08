#!/usr/bin/env python3
"""Run one frozen map-width campaign sequentially, with no sample exclusions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
DENSE = ['leaf_hierarchy4','leaf_shuffled4','random_32']
SPARSE = ['grid2d_random','star','hierarchical_path']
SEEDS = [19000013,19000043]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def host():
    return dict(utc_ns=time.time_ns(), platform=platform.platform(), machine=platform.machine(),
        load_average=os.getloadavg(), logical_cpus=os.cpu_count(),
        processes=subprocess.check_output(['ps','-axo','pid,pcpu,comm'],text=True),
        memory=subprocess.check_output(['vm_stat'],text=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--order',choices=['forward','reverse'],required=True)
    parser.add_argument('--work',action='store_true')
    args = parser.parse_args()
    build = json.loads(args.build.read_text())
    assert build['status'] == 'pass'
    source_root = Path(build['source_root'])
    def sources_match():
        for rel,digest in build['source_sha256'].items():
            assert sha(source_root/rel) == digest, 'snapshot changed: '+rel
        for rel,digest in build['experimental_sha256'].items():
            assert sha(ROOT/rel) == digest, 'experimental source changed: '+rel
        for rel,digest in build['overlay_sha256'].items():
            assert sha(source_root/rel) == digest
    sources_match()
    kind = 'work' if args.work else 'native'
    executable = build['builds'][kind]
    assert sha(executable['binary']) == executable['binary_sha256']
    matrix = [(f,2**power,seed) for f in DENSE for power in range(14,21) for seed in SEEDS]
    matrix += [(f,2**power,seed) for f in SPARSE for power in (14,16,18,20) for seed in SEEDS]
    assert len(matrix) == 66
    random.Random(20261107).shuffle(matrix)
    if args.order == 'reverse': matrix.reverse()
    args.output.mkdir(parents=True,exist_ok=False)
    capture = dict(status='incomplete',kind=kind,order=args.order,base_revision=build['base_revision'],
        build_sha256=sha(args.build),binary_sha256=executable['binary_sha256'],
        source_sha256=build['source_sha256'],cases=[],host_before=host())
    def save():
        (args.output/'CAPTURE.json').write_text(json.dumps(capture,indent=2)+'\n')
    save()
    for ordinal,(family,n,seed) in enumerate(matrix):
        name = f'{ordinal:02d}-{family}-{n}-{seed}'
        command = [executable['binary'],family,str(n),str(seed),'42',args.order]
        row = dict(name=name,family=family,n=n,graph_seed=seed,command=command,status='incomplete')
        capture['cases'].append(row); save()
        started = time.monotonic_ns()
        try:
            result = subprocess.run(command,text=True,capture_output=True,timeout=900)
        except subprocess.TimeoutExpired as error:
            (args.output/(name+'.stdout.jsonl')).write_bytes(error.stdout or b'')
            (args.output/(name+'.stderr.txt')).write_bytes(error.stderr or b'')
            row['status'] = 'timeout'; save(); raise
        stdout = args.output/(name+'.stdout.jsonl'); stderr = args.output/(name+'.stderr.txt')
        stdout.write_text(result.stdout); stderr.write_text(result.stderr)
        row.update(exit_code=result.returncode,elapsed_ns=time.monotonic_ns()-started,
                   stdout_sha256=sha(stdout),stderr_sha256=sha(stderr))
        save(); result.check_returncode()
        records = [json.loads(line) for line in result.stdout.splitlines()]
        facts = records[0]
        assert facts['family'] == family and facts['n'] == n and facts['graph_seed'] == seed
        assert facts['result_contract'] == 'vector' and facts['solver_seed'] == 42
        assert records[-1] == dict(type='complete',status='pass',calls=3 if args.work else 21)
        if args.work: assert len(records) == 3 and records[1]['equivalence'] == 'pass'
        else:
            calls = [r for r in records if r['type'] == 'call']
            assert len(calls) == 21 and sum(r['warmup'] for r in calls) == 3
            assert all(r['oracle'] == 'pass' for r in calls)
        row['status'] = 'pass'; save()
        print(f'{ordinal+1}/66 {name}: pass ({row["elapsed_ns"]/1e9:.1f}s)',flush=True)
    sources_match()
    assert sha(executable['binary']) == executable['binary_sha256']
    capture['host_after'] = host(); capture['status'] = 'pass'; save()


if __name__ == '__main__': main()
