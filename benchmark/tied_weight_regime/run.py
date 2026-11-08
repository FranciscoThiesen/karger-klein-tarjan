#!/usr/bin/env python3
"""Reproduce an untimed tie-regime witness against pinned production sources."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--revision', default='bb34aed0')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    args.output.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(['git', 'rev-parse', args.revision + '^{commit}'], cwd=root, text=True).strip()
    paths = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', revision, '--',
                                    'common', 'kkt', 'verifier', 'lca', 'union_find'], cwd=root, text=True).splitlines()
    paths = [name for name in paths if Path(name).suffix in ('.cpp', '.hpp')]
    overlays = ['kkt/experimental_weight_ranks.hpp', 'benchmark/tied_weight_regime/witness.cpp']
    flags = ['RETAIN_PARALLEL', 'PACKED_MINIMUM', 'COMPOSE_QUOTIENT_MAP', 'EIGHTH_SAMPLING',
             'COMPRESSED_QUERIES', 'DEPTH_QUERIES', 'PREFIX_LABEL_DEPTH', 'FUSE_TWO_CONTRACTIONS']
    sdk = subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip()
    manifest = {
        'schema': 'kkt_tied_weights_untimed_v1', 'status': 'incomplete',
        'production_revision': revision,
        'purpose': 'Unsupported raw ties versus unique weights and an opt-in linear radix-rank adapter',
        'timings_measured': False,
        'compilers': {'native': subprocess.check_output(['/usr/bin/arch', '-arm64', '/usr/bin/clang++', '--version'], text=True),
                      'sanitizer': subprocess.check_output(['/usr/bin/arch', '-arm64', '/opt/homebrew/opt/llvm/bin/clang++', '--version'], text=True)},
        'sdk': sdk, 'source_sha256': {},
        'runner_sha256': sha(Path(__file__)), 'commands': [], 'runs': {},
        'configs': {'default': [], 'selected': ['KKT_EXPERIMENT_' + flag for flag in flags]},
    }
    def save():
        (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    save()
    with tempfile.TemporaryDirectory(prefix='kkt-tied-weights-') as directory:
        frozen = Path(directory)
        for name in paths:
            path = frozen / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(subprocess.check_output(['git', 'show', revision + ':' + name], cwd=root))
        for name in overlays:
            path = frozen / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((root / name).read_bytes())
        manifest['source_sha256'] = {name: sha(frozen / name) for name in sorted(set(paths + overlays))}
        manifest['overlay_paths'] = overlays
        save()
        source_names = ['benchmark/tied_weight_regime/witness.cpp', 'kkt/kkt.cpp',
                        'verifier/verifier_v2.cpp', 'lca/lca.cpp', 'union_find/union_find.cpp']
        for config, definitions in manifest['configs'].items():
            for mode in ('native', 'sanitizer'):
                tag = config + '-' + mode
                binary = frozen / tag
                options = ['-O2'] if mode == 'native' else ['-O1', '-g', '-fsanitize=address,undefined',
                                                           '-fno-sanitize-recover=all', '-fno-omit-frame-pointer']
                driver = ['/usr/bin/arch', '-arm64', '/usr/bin/clang++'] if mode == 'native' else ['/usr/bin/arch', '-arm64', '/opt/homebrew/opt/llvm/bin/clang++', '--driver-mode=g++']
                command = driver + ['-arch', 'arm64', '-std=c++17', '-Wall', '-Wextra', '-UNDEBUG'] + options
                command += ['-isysroot', sdk, '-L' + sdk + '/usr/lib', '-I' + str(frozen), '-DKKT_ENABLE_WORK_STATS',
                            '-DWITNESS_CONFIG="' + config + '"']
                command += ['-D' + name for name in definitions]
                command += [str(frozen / name) for name in source_names] + ['-o', str(binary)]
                manifest['commands'].append(command)
                built = subprocess.run(command, text=True, capture_output=True)
                (args.output / (tag + '.build.stdout')).write_text(built.stdout)
                (args.output / (tag + '.build.stderr')).write_text(built.stderr)
                manifest['runs'][tag] = {'build_exit': built.returncode}
                save()
                built.check_returncode()
                manifest['runs'][tag]['binary_sha256'] = sha(binary)
                manifest['runs'][tag]['binary_description'] = subprocess.check_output(['/usr/bin/file', str(binary)], text=True).strip()
                architecture = subprocess.check_output(['/usr/bin/lipo', '-archs', str(binary)], text=True).strip()
                manifest['runs'][tag]['binary_architectures'] = architecture
                if architecture != 'arm64':
                    raise RuntimeError('expected single-architecture arm64 executable, got ' + architecture)
                for suffix, arguments in ([('self-test', ['--self-test']), ('matrix', [])] if mode == 'native'
                                          else [('self-test', ['--self-test'])]):
                    command = ['/usr/bin/arch', '-arm64', str(binary)] + arguments
                    manifest['commands'].append(command)
                    ran = subprocess.run(command, text=True, capture_output=True)
                    name = tag + '.' + suffix
                    (args.output / (name + '.jsonl')).write_text(ran.stdout)
                    (args.output / (name + '.stderr')).write_text(ran.stderr)
                    manifest['runs'][tag][suffix + '_exit'] = ran.returncode
                    save()
                    ran.check_returncode()
                    records = [json.loads(line) for line in ran.stdout.splitlines()]
                    if suffix == 'matrix':
                        assert len(records) == 45
                        assert all(record['oracle'] == 'pass' for record in records)
                    else:
                        assert records == [{'self_test': 'pass', 'fixtures': 43, 'solver_calls': 129}]
                    manifest['runs'][tag][suffix + '_records'] = len(records)
    manifest['status'] = 'pass'
    manifest['output_sha256'] = {path.name: sha(path) for path in args.output.iterdir() if path.name != 'manifest.json'}
    save()
    print(json.dumps({'status': 'pass', 'matrix_cases': 90, 'self_test_solver_calls': 516, 'output': str(args.output)}))


if __name__ == '__main__':
    main()
