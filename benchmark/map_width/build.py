#!/usr/bin/env python3
"""Freeze two exact solver entries and check them; never run timed campaigns."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
BASE = 'f5e75137949051c0ba6a0485d8d4a6e4a810503b'
MACROS = ['KKT_EXPERIMENT_RETAIN_PARALLEL', 'KKT_EXPERIMENT_PACKED_MINIMUM',
          'KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP', 'KKT_EXPERIMENT_EIGHTH_SAMPLING',
          'KKT_EXPERIMENT_COMPRESSED_QUERIES', 'KKT_EXPERIMENT_DEPTH_QUERIES',
          'KKT_EXPERIMENT_PREFIX_LABEL_DEPTH', 'KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS']
RENAMES = {'kkt_edge_ids': 'map_width_candidate_edge_ids', 'kkt': 'map_width_candidate_set',
           'boruvka_step': 'map_width_candidate_boruvka_step',
           'remove_isolated_vertices': 'map_width_candidate_remove_isolated_vertices',
           'get_solution_cost': 'map_width_candidate_get_solution_cost',
           'get_mst_edges_from_problem': 'map_width_candidate_get_mst_edges_from_problem',
           'random_sampling': 'map_width_candidate_random_sampling'}
RENAMES_BY_SOURCE = {
    'kkt/kkt_candidate.cpp': RENAMES,
    'kkt/kkt_wide_refactor.cpp': {a:b.replace('candidate','wide_refactor') for a,b in RENAMES.items()},
}
PRODUCTION_SOURCES = ['kkt/kkt.cpp', 'verifier/verifier_v2.cpp', 'lca/lca.cpp', 'union_find/union_find.cpp']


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
    snapshot = args.products/'source'; snapshot.mkdir()
    tree = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', BASE,
        '--', 'kkt', 'verifier', 'lca', 'union_find', 'common', 'benchmark'], cwd=ROOT, text=True).splitlines()
    production = sorted(set(PRODUCTION_SOURCES + [p for p in tree if p.endswith('.hpp') and p.count('/') == 1]))
    for rel in production:
        target = snapshot/rel; target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(['git', 'show', BASE+':'+rel], cwd=ROOT))
    experimental = ['kkt/experimental_narrow_contraction.hpp'] + [str(p.relative_to(ROOT))
        for p in (ROOT/'benchmark/map_width').iterdir() if p.is_file() and p.suffix in ('.hpp','.cpp','.py','.md')]
    experimental = sorted(experimental)
    for rel in experimental:
        target = snapshot/rel; target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/rel).read_bytes())
    original = (snapshot/'kkt/kkt.cpp').read_text()
    anchor = '#include "experimental_eighth_sampling.hpp"\n'
    call = 'auto contracted = kkt_experiment::retain_parallel_two_steps_compose_quotient_map(P);'
    assert original.count(anchor) == 1 and original.count(call) == 1
    # Retain the tiny source deltas, independently of macro-renamed symbols.
    import difflib
    for name, policy in [('candidate','true'),('wide_refactor','false')]:
        overlay = original.replace(anchor, anchor+'#include "experimental_narrow_contraction.hpp"\n')
        overlay = overlay.replace(call, 'auto contracted = kkt_experiment::retain_parallel_two_steps_narrow_map<'+policy+'>(P);')
        (snapshot/('kkt/kkt_'+name+'.cpp')).write_text(overlay)
        (args.receipt/(name+'-overlay.diff')).write_text(''.join(difflib.unified_diff(
            original.splitlines(True),overlay.splitlines(True),fromfile='kkt/kkt.cpp',tofile='kkt/kkt_'+name+'.cpp')))
    sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
    metadata = {'status':'incomplete', 'base_revision':BASE, 'source_root':str(snapshot), 'macros':MACROS,
        'symbol_renames':RENAMES_BY_SOURCE, 'source_sha256':{p:sha(snapshot/p) for p in production+experimental},
        'experimental_sha256':{p:sha(ROOT/p) for p in experimental},
        'overlay_sha256':{p:sha(snapshot/p) for p in RENAMES_BY_SOURCE}, 'sdk':sdk, 'builds':{}}
    def save():
        (args.receipt/'BUILD.json').write_text(json.dumps(metadata, indent=2)+'\n')
    save()
    for kind in ('native','work','sanitizer'):
        compiler = '/opt/homebrew/opt/llvm/bin/clang++' if kind == 'sanitizer' else '/usr/bin/clang++'
        record = {'commands':[], 'compiler':subprocess.check_output(['/usr/bin/arch','-arm64',compiler,'--version'],text=True)}
        metadata['builds'][kind] = record
        common = ['/usr/bin/arch','-arm64',compiler,'--driver-mode=g++','-std=c++17','-Wall','-Wextra','-UNDEBUG',
                  '-isysroot',sdk,'-I'+str(snapshot),'-I'+str(snapshot/'kkt')]
        common += ['-D'+macro for macro in MACROS]
        if kind == 'sanitizer': common += ['-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer']
        else: common += ['-O3','-march=native']
        if kind == 'work': common += ['-DKKT_ENABLE_WORK_STATS','-DKKT_MAP_WIDTH_STATS']
        directory = args.products/kind; directory.mkdir()
        objects = []
        for index, source in enumerate(PRODUCTION_SOURCES+list(RENAMES_BY_SOURCE)+['benchmark/map_width/main.cpp']):
            obj = directory/(str(index)+'.o'); objects.append(obj)
            command = common + ['-D'+a+'='+b for a,b in RENAMES_BY_SOURCE.get(source,{}).items()]
            command += ['-c',str(snapshot/source),'-o',str(obj)]
            record['commands'].append(command)
            result = subprocess.run(command, text=True, capture_output=True)
            (args.receipt/(kind+'-'+str(index)+'.build.stdout')).write_text(result.stdout)
            (args.receipt/(kind+'-'+str(index)+'.build.stderr')).write_text(result.stderr)
            record['last_build_exit'] = result.returncode; save(); result.check_returncode()
        binary = directory/'map-width'
        link = common + [str(p) for p in objects] + ['-L'+sdk+'/usr/lib','-o',str(binary)]
        record['commands'].append(link)
        result = subprocess.run(link, text=True, capture_output=True)
        (args.receipt/(kind+'.link.stdout')).write_text(result.stdout)
        (args.receipt/(kind+'.link.stderr')).write_text(result.stderr)
        record['link_exit'] = result.returncode; save(); result.check_returncode()
        record['binary'] = str(binary); record['binary_sha256'] = sha(binary)
        record['binary_format'] = subprocess.check_output(['/usr/bin/file',str(binary)],text=True).strip()
        check = subprocess.run([str(binary),'--self-test'],text=True,capture_output=True,timeout=240)
        (args.receipt/(kind+'.self-test.stdout')).write_text(check.stdout)
        (args.receipt/(kind+'.self-test.stderr')).write_text(check.stderr)
        record['self_test_exit'] = check.returncode; save(); check.check_returncode()
        print(kind+': self-test passed',flush=True)
    assert {p:sha(ROOT/p) for p in experimental} == metadata['experimental_sha256'], 'experimental sources changed'
    metadata['status'] = 'pass'; save()


if __name__ == '__main__': main()
