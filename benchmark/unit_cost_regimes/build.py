#!/usr/bin/env python3
"""Freeze current vector sources; build and validate, never launch a campaign."""
import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = '5e0f009166cddae3f6bbecfc43c71ac0c6850725'
MACROS = ['KKT_EXPERIMENT_RETAIN_PARALLEL', 'KKT_EXPERIMENT_PACKED_MINIMUM',
          'KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP', 'KKT_EXPERIMENT_EIGHTH_SAMPLING',
          'KKT_EXPERIMENT_COMPRESSED_QUERIES', 'KKT_EXPERIMENT_DEPTH_QUERIES',
          'KKT_EXPERIMENT_PREFIX_LABEL_DEPTH', 'KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS']
SOURCES = ['kkt/kkt.cpp', 'verifier/verifier_v2.cpp', 'lca/lca.cpp',
           'union_find/union_find.cpp', 'benchmark/unit_cost_regimes/main.cpp']
HARNESS = ['benchmark/unit_cost_regimes/'+name for name in
           ('main.cpp', 'fixtures.hpp', 'build.py', 'run.py', 'PROTOCOL.md')]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--products', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    args.products = args.products.resolve(); args.receipt = args.receipt.resolve()
    args.products.mkdir(parents=True, exist_ok=False)
    args.receipt.mkdir(parents=True, exist_ok=False)
    snapshot = args.receipt/'source'; snapshot.mkdir()
    # Follow every quoted local include, including inactive conditional branches.
    # Only these dependencies plus five explicit harness files are frozen;
    # analyzer/checker/report development cannot mutate the compile source set.
    contents = {}
    def freeze(rel):
        if rel in contents:
            return
        assert not rel.startswith('../') and not rel.startswith('/')
        data = ((ROOT/rel).read_bytes() if rel in HARNESS else
                subprocess.check_output(['git', 'show', BASE+':'+rel], cwd=ROOT))
        contents[rel] = data
        for include in re.findall(r'^\s*#\s*include\s*"([^"]+)"', data.decode(), re.MULTILINE):
            freeze(posixpath.normpath(posixpath.join(posixpath.dirname(rel), include)))
    for rel in SOURCES+HARNESS:
        freeze(rel)
    for rel, data in sorted(contents.items()):
        target = snapshot/rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
    sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
    metadata = {'schema':'kkt_unit_cost_regimes_build_v1', 'status':'incomplete',
        'base_revision':BASE, 'source_root':str(snapshot), 'source_relative':'source',
        'macros':MACROS, 'sources':SOURCES, 'sdk':sdk,
        'source_sha256':{p:sha(snapshot/p) for p in sorted(contents)},
        'production_sha256':{p:sha(snapshot/p) for p in sorted(contents) if p not in HARNESS},
        'experimental_sha256':{p:sha(ROOT/p) for p in HARNESS}, 'builds':{}}
    def save():
        (args.receipt/'BUILD.json').write_text(json.dumps(metadata,indent=2)+'\n')
    save()
    for kind in ('native','work','sanitizer'):
        compiler = '/opt/homebrew/opt/llvm/bin/clang++' if kind == 'sanitizer' else '/usr/bin/clang++'
        record = {'commands':[], 'validation':[],
            'compiler':subprocess.check_output(['/usr/bin/arch','-arm64',compiler,'--version'],text=True)}
        metadata['builds'][kind] = record
        common = ['/usr/bin/arch','-arm64',compiler,'--driver-mode=g++','-std=c++17','-Wall','-Wextra','-UNDEBUG',
                  '-isysroot',sdk,'-I'+str(snapshot),'-I'+str(snapshot/'kkt')]
        common += ['-D'+macro for macro in MACROS]
        if kind == 'sanitizer':
            common += ['-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer']
        else:
            common += ['-O3','-march=native']
        if kind == 'work':
            common += ['-DKKT_ENABLE_WORK_STATS']
        record['common_flags'] = common
        directory = args.products/kind; directory.mkdir()
        objects = []
        for index, source in enumerate(SOURCES):
            obj = directory/(str(index)+'.o'); objects.append(obj)
            command = common+['-MMD','-MF',str(directory/(str(index)+'.d')),
                              '-c',str(snapshot/source),'-o',str(obj)]
            record['commands'].append(command)
            result = subprocess.run(command,text=True,capture_output=True)
            (args.receipt/f'{kind}-{index}.build.stdout').write_text(result.stdout)
            (args.receipt/f'{kind}-{index}.build.stderr').write_text(result.stderr)
            record['last_build_exit'] = result.returncode; save(); result.check_returncode()
        binary = directory/'unit-cost-regimes'
        link = common+[str(p) for p in objects]+['-L'+sdk+'/usr/lib','-o',str(binary)]
        record['commands'].append(link)
        result = subprocess.run(link,text=True,capture_output=True)
        (args.receipt/(kind+'.link.stdout')).write_text(result.stdout)
        (args.receipt/(kind+'.link.stderr')).write_text(result.stderr)
        record['link_exit'] = result.returncode; save(); result.check_returncode()
        record['binary'] = str(binary); record['binary_sha256'] = sha(binary)
        record['binary_format'] = subprocess.check_output(['/usr/bin/file',str(binary)],text=True).strip()
        assert 'arm64' in record['binary_format'] and 'x86_64' not in record['binary_format']
        checks = [('self-test',['--self-test'])]
        if kind == 'native':
            checks += [('capability',['--probe'])]
        # Tiny fixtures exercise the real observation/clock/output envelopes.
        # These records are build validation, never performance observations.
        checks += [('envelope-forward',['local_grid','1024','19000013','42','forward']),
                   ('envelope-reverse',['permuted_tiled_forest256','1024','19000043','42','reverse'])]
        for label, arguments in checks:
            command = [str(binary)]+arguments
            child = subprocess.Popen(command,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            timed_out = False
            try:
                stdout, stderr = child.communicate(timeout=240)
            except subprocess.TimeoutExpired:
                timed_out = True; child.kill(); stdout, stderr = child.communicate()
            except BaseException:
                child.kill(); child.communicate(); raise
            stdout_path = args.receipt/f'{kind}.{label}.stdout.jsonl'
            stderr_path = args.receipt/f'{kind}.{label}.stderr.txt'
            stdout_path.write_text(stdout); stderr_path.write_text(stderr)
            record['validation'].append(dict(name=label,command=command,pid=child.pid,exit_code=child.returncode,
                stdout=stdout_path.name,stderr=stderr_path.name,
                stdout_sha256=sha(stdout_path),stderr_sha256=sha(stderr_path)))
            save()
            if child.returncode or timed_out:
                raise RuntimeError(f'{kind} {label} failed; retained raw output in {stdout_path}')
            rows = [json.loads(line) for line in stdout.splitlines()]
            assert rows[-1]['status'] == 'pass'
            if label != 'self-test':
                assert rows[0]['pid'] == child.pid
            print(f'{kind}: {label} passed',flush=True)
    assert {p:sha(ROOT/p) for p in HARNESS} == metadata['experimental_sha256'], 'harness changed during build'
    assert {p:sha(snapshot/p) for p in contents} == metadata['source_sha256'], 'snapshot changed during build'
    metadata['status'] = 'pass'; save()


if __name__ == '__main__':
    main()
