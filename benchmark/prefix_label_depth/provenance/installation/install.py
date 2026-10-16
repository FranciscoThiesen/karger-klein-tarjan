#!/usr/bin/env python3
"""Root-owned source installation only; run between native campaigns."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import time

PARENT = '92ff6eb3e4cc33e1d082f0b05f1985465314aa23'
BASE = Path('/Users/random_person/Desktop/kkt-compose-quotient')
ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
CANDIDATE = Path('/tmp/kkt-prefix-label-prep')
RUNNER = Path('/tmp/kkt-prefix-label-runner-prep')
OUT = Path('/tmp/kkt-prefix-install01')
BRANCH = 'codex/kkt-prefix-label-depth'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def files(folder):
    return {str(p.relative_to(folder)): sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


need(not ROOT.exists() and not OUT.exists(), 'exclusive worktree/output already exists')
need(sha(CANDIDATE/'SOURCE_CHECKS.json') == 'd8aaf9660a3f85a576960fe16c9e5af9eff2e848e768d5a71c636e193f90144a', 'candidate manifest drift')
need(sha(RUNNER/'PREPARATION.json') == '6c79d714372a171ffb173ac0947d4fdaf3b7d5e6c475e2b931cd1271ef23b06e', 'runner manifest drift')
candidate = json.loads((CANDIDATE/'SOURCE_CHECKS.json').read_text())
runner = json.loads((RUNNER/'PREPARATION.json').read_text())
need(candidate['parent_revision'] == runner['parent_revision'] == PARENT, 'parent differs')
for folder, mapping in ((CANDIDATE, candidate['source_sha256']), (RUNNER, runner['source_sha256']), (RUNNER, runner['preparation_docs_sha256'])):
    for name, expected in mapping.items():
        need(sha(folder/name) == expected, 'source drift: '+str(folder/name))
initial_candidate, initial_runner = files(CANDIDATE), files(RUNNER)
OUT.mkdir()
record = dict(schema='kkt_prefix_source_install_v1', validation='running', parent=PARENT,
              branch=BRANCH, root=str(ROOT), native_benchmark_execution=False,
              candidate_files=initial_candidate, runner_files=initial_runner, commands=[])


def command(argv, cwd):
    index = len(record['commands'])
    started = time.time()
    result, failure = None, None
    try:
        result = subprocess.run(argv, cwd=cwd, capture_output=True, timeout=60)
    except BaseException as error:
        failure = error
    stdout, stderr = OUT/f'{index:02d}.stdout', OUT/f'{index:02d}.stderr'
    stdout.write_bytes(result.stdout if result is not None else getattr(failure, 'stdout', None) or b'')
    stderr.write_bytes(result.stderr if result is not None else getattr(failure, 'stderr', None) or b'')
    record['commands'].append(dict(argv=argv, cwd=str(cwd), started=started, ended=time.time(),
        timeout_seconds=60, exit_code=result.returncode if result is not None else None,
        launch_or_wait_error=repr(failure) if failure is not None else None,
        stdout_sha256=sha(stdout), stderr_sha256=sha(stderr)))
    if failure is not None:
        raise failure
    need(result.returncode == 0, 'installation command failed: '+repr(argv))
    return result.stdout


try:
    need(command(['git', 'rev-parse', PARENT+'^{commit}'], BASE).decode().strip() == PARENT, 'parent object differs')
    command(['git', 'worktree', 'add', '-b', BRANCH, str(ROOT), PARENT], BASE)
    need(command(['git', 'rev-parse', 'HEAD'], ROOT).decode().strip() == PARENT, 'installed HEAD differs')
    for name, expected in candidate['source_sha256'].items():
        if name.startswith('before/'):
            need(sha(ROOT/name[7:]) == expected, 'parent source differs: '+name)
    command(['git', 'apply', '--check', str(CANDIDATE/'prefix_label_depth.patch')], ROOT)
    command(['git', 'apply', str(CANDIDATE/'prefix_label_depth.patch')], ROOT)
    for name, expected in candidate['source_sha256'].items():
        if name.startswith('after/'):
            need(sha(ROOT/name[6:]) == expected, 'after source differs: '+name)
    need(command(['git', 'diff', '--name-only'], ROOT).decode().splitlines() == ['verifier/verifier_v2.cpp'], 'unexpected tracked production change')
    here = ROOT/'benchmark/prefix_label_depth'
    here.mkdir()
    for name in runner['source_sha256']:
        shutil.copyfile(RUNNER/name, here/name)
    shutil.copyfile(CANDIDATE/'prefix_label_depth_test.cpp', here/'prefix_label_depth_test.cpp')
    for name in ('before', 'after'):
        shutil.copytree(CANDIDATE/name, here/name)
    provenance = here/'provenance'
    provenance.mkdir()
    shutil.copytree(CANDIDATE, provenance/'candidate')
    shutil.copytree(RUNNER, provenance/'runner')
    need(files(provenance/'candidate') == initial_candidate, 'copied candidate differs')
    need(files(provenance/'runner') == initial_runner, 'copied runner differs')
    for name, expected in runner['source_sha256'].items():
        need(sha(here/name) == expected, 'operational runner copy differs')
    ignore = ROOT/'.gitignore'
    suffix = '\n# Prefix-label evidence retains logs and hashes, not native products.\n'
    stem = 'benchmark/results/prefix-label-depth-2026-10-16/correctness*/**/'
    suffix += ''.join(stem+pattern+'\n' for pattern in ('*.o', '*.dSYM/', 'focused', '*-edge_verifier_view_test', '*-retention_control_test'))
    ignore.write_text(ignore.read_text()+suffix)
    need(files(CANDIDATE) == initial_candidate and files(RUNNER) == initial_runner, 'preparation changed during installation')
    record.update(validation='pass', installed_operational_files=files(here),
                  production_after={name[6:]: sha(ROOT/name[6:]) for name in candidate['source_sha256'] if name.startswith('after/')},
                  gitignore_sha256=sha(ignore), installer_sha256=sha(Path(__file__)))
except BaseException as error:
    record.update(validation='failed', error=repr(error))
    raise
finally:
    (OUT/'install.json').write_text(json.dumps(record, indent=2)+'\n')
if record['validation'] == 'pass':
    shutil.copyfile(OUT/'install.json', ROOT/'benchmark/prefix_label_depth/INSTALL_RECORD.json')
    print(json.dumps({'validation':'pass', 'root':str(ROOT), 'parent':PARENT, 'native_benchmark_execution':False}))
