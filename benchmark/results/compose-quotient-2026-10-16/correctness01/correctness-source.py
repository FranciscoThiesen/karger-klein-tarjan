#!/usr/bin/env python3
"""Prospective bounded correctness gate for composed quotient IDs.

No native command runs on import. The future installed copy requires an exact
build and a bound archived source/codegen review; there is no dispatch-pass
command-line boolean. Parent identity is supplied by the companion runner's
explicit binding, never guessed while this harness is being prepared.
"""
import argparse
from contextlib import contextmanager
import importlib.util
import os
from pathlib import Path
import re
import signal
import time

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('compose_correctness_runner', HERE/'run.py')
runner = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(runner)
base, ROOT = runner.base, runner.ROOT
require, sha, write, read, add = runner.require, runner.sha, runner.write, runner.read, runner.add
ARCH = ['/usr/bin/arch', '-arm64']
NATIVE = '/usr/bin/clang++'
SANITIZER = '/opt/homebrew/opt/llvm/bin/clang++'
POLICIES = ('reference', 'composed')  # reference is the accepted packed policy
SUITES = ('edge_verifier_view_test', 'retention_control_test')
PACKED = '-DKKT_EXPERIMENT_PACKED_MINIMUM'
COMPOSED = '-DKKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP'
FOCUSED_CONFIGS = (('macro-off', ()), ('packed', (PACKED,)),
                   ('composed', (PACKED, COMPOSED)))
WORK = '-DKKT_ENABLE_WORK_STATS'
SAN_FLAGS = ['-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-fno-omit-frame-pointer']
SAN_ENV = {'ASAN_OPTIONS': 'detect_leaks=0:halt_on_error=1:abort_on_error=1',
           'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1'}
RETENTION_STDERR = 'crossover_topology_attempts=1\ncrossover_topology_attempts=1\n'
CAMPAIGN_SECONDS = 3600
CHILD_SECONDS = 300
RSS_BYTES = 12*1024**3
FOCUSED_SOURCE = HERE/'compose_quotient_map_test.cpp'
ORIGINAL_HEADER = HERE/'original/kkt/experimental_multigraph_contraction.hpp'
ORIGINAL_SHA = '2ccec9a8c64ecc2272e7ba05d3aad0fe2741f1d7a7129520eced902b5f603d0f'
PACKED_HEADER = HERE/'before/kkt/experimental_multigraph_contraction.hpp'
PACKED_SHA = '67848070e9732aeedea6a437c3a8023897245432db06b9d1032c4766a41911bb'
CHANGED_COUNTER = 'contraction_vertex_visits'
DISPATCH_CHECKS = ('packed_body_preserved', 'both_kkt_calls_select_policy',
                   'packed_minimum_scan_preserved', 'composition_after_compact_map_and_reserve',
                   'output_has_no_component_to_compact_lookup',
                   'only_eligible_vertex_visit_charge_added')
CODEGEN_VARIANTS = ('old_packed-reference', 'reference-reference', 'composed-reference')
OBJDUMP = '/opt/homebrew/opt/llvm/bin/llvm-objdump'
CODEGEN_FLAGS = ['--disassemble', '--demangle', '--reloc']


@contextmanager
def sanitizer_environment(enabled):
    previous = {name: os.environ.get(name) for name in SAN_ENV}
    try:
        for name, value in SAN_ENV.items():
            if enabled:
                os.environ[name] = value
            else:
                os.environ.pop(name, None)
        yield previous
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def check_focused(stdout, stderr):
    match = re.fullmatch(r'PASS compose_quotient_map graph_cases=(\d+) kernel_calls=(\d+) key_pairs=(\d+) compose_calls=(\d+) compose_vertices=(\d+) all_fields=(\d+)\n', stdout)
    require(match is not None and stderr == '', 'focused output mismatch')
    graphs, calls, pairs, rounds, eligible_vertices, fields = map(int, match.groups())
    require((graphs, pairs, fields) == (13011, 784, 65), 'focused fixture coverage mismatch')
    # There are exactly six checked kernels in every contraction round.
    # The source's n+2 round guard provides a conservative per-fixture ceiling;
    # the executed counts must agree across all six macro/profile configurations.
    max_rounds = (3*sum(n+2 for n in (0, 1, 7, 2, 5, 8))
                  + 4096*3*(5+2) + 7*3*sum(n+4 for n in range(2, 35))
                  + 3*sum(n+2 for n in (9, 6, 7, 8)))
    require(calls == 6*rounds and graphs <= rounds <= max_rounds == 101481,
            'focused contraction-round coverage mismatch')
    # The exact n-or-zero eligibility is checked inside the independent BFS
    # oracle on every call. The parser adds a source-derived maximum vertex
    # bound and a positive witness from the declared nonterminal fixtures.
    require(0 < eligible_vertices <= 36*rounds, 'focused eligible-vertex total invalid')
    return dict(graph_cases=graphs, kernel_calls=calls, contraction_rounds=rounds,
                composition_vertices=eligible_vertices,
                key_pairs=pairs, work_fields=fields, source_maximum_rounds=max_rounds)


def check_suite(name, stdout, stderr):
    require(name in SUITES, 'unknown correctness suite')
    if name == 'retention_control_test':
        match = re.fullmatch(r'PASS simple_cases=(\d+) solver_outputs=(\d+) raw_cases=(\d+) exhaustive_cases=(\d+) rejected_trees=(\d+) rejected_options=(\d+)\n', stdout)
        require(match is not None and stderr == RETENTION_STDERR
                and tuple(map(int, match.groups())) == (28, 819, 35, 35, 140, 10),
                'retention suite did not complete exactly')
        return dict(simple_cases=28, solver_outputs=819, raw_cases=35, exhaustive_cases=35,
                    rejected_trees=140, rejected_options=10, topology_diagnostics=2)
    full_records(stdout, stderr)
    return dict(positional_oracle_cases=1248, full_kkt_records=1344, work_fields=65)


def full_records(stdout, stderr):
    match = re.fullmatch(r'PASS (\d+) positional oracle cases; (\d+) independently checked full KKT records\n', stderr)
    require(match is not None and tuple(map(int, match.groups())) == (1248, 1344),
            'edge/full-KKT suite did not complete exactly')
    require(stdout.endswith('\n'), 'unterminated full-KKT output')
    rows = [base.strict_json(line) for line in stdout.splitlines()]
    require(len(rows) == 1344, 'missing full-KKT records')
    expected = [(fixture, order, seed) for fixture in range(56) for order in range(3)
                for seed in (0, 1, 2, 17, 401, 809, 65537, 2**32-1)]
    for row, key in zip(rows, expected):
        require(type(row) is dict and set(row) == {'fixture', 'order', 'seed', 'fingerprint', 'ids', 'stats'},
                'full-KKT row schema')
        require(all(type(row[k]) is int for k in ('fixture', 'order', 'seed'))
                and tuple(row[k] for k in ('fixture', 'order', 'seed')) == key,
                'full-KKT identity/order mismatch')
        require(base.uint(row['fingerprint']) and type(row['ids']) is list
                and all(type(x) is int and -2**31 <= x < 2**31 for x in row['ids'])
                and row['ids'] == sorted(set(row['ids'])), 'full-KKT fingerprint/IDs invalid')
        require(type(row['stats']) is dict and set(row['stats']) == set(base.work_fields())
                and all(base.uint(x) for x in row['stats'].values()), 'full-KKT counter schema')
    require(len(base.work_fields()) == 65 and CHANGED_COUNTER in base.work_fields(),
            'unexpected full-KKT work schema')
    return rows


def compare_full_records(packed_output, composed_output):
    """64 exact fields plus an explicit bound, not an exact full-run E witness."""
    packed, composed = [full_records(*output) for output in (packed_output, composed_output)]
    total_extra = total_vertices = changed_records = 0
    for left, right in zip(packed, composed):
        require({k: v for k, v in left.items() if k != 'stats'}
                == {k: v for k, v in right.items() if k != 'stats'},
                'full-KKT policy identity/fingerprint/IDs differ')
        a, b = left['stats'], right['stats']
        require(all(a[field] == b[field] for field in a if field != CHANGED_COUNTER),
                'full-KKT unchanged work field differs')
        extra = b[CHANGED_COUNTER]-a[CHANGED_COUNTER]
        require(0 <= extra <= a['contraction_vertices'], 'full-KKT eligible-vertex bound exceeded')
        total_extra += extra
        total_vertices += a['contraction_vertices']
        changed_records += extra > 0
    return dict(records=len(packed), exact_fields=64, bounded_field=CHANGED_COUNTER,
                additional_vertex_visits=total_extra, additional_visits_upper_bound=total_vertices,
                records_with_positive_delta=changed_records,
                limitation='The aggregate bound is not an exact eligibility or dispatch witness.')


def check_dispatch_review(path, build_path, build, bound):
    """Require a real archived review artifact; do not accept a CLI pass flag.

    Root creates schema kkt_composed_codegen_review_v1 only after inspection:
      validation: pass; build_record/path hash; parent_revision; source_sha256;
      checks: every DISPATCH_CHECKS key mapped to a written observation;
      notes and independent_review: {path, sha256, reviewer};
      variants: each CODEGEN_VARIANTS key mapped to {object, object_sha256,
        binary, binary_sha256, receipt};
      bound_sha256: exact hashes for every consumed build, object, binary,
        compiler-tool, receipt, stdout/stderr and review-note artifact.

    Each receipt must describe the owned command ARCH+[OBJDUMP]+CODEGEN_FLAGS+
    [object]. Notes provide the manual source/loop observations, including
    cloned/inlined bodies when necessary; the validator does not pretend to
    prove assembly semantics by searching for a symbol. No codegen command is
    launched here. Missing/pending/mismatched evidence fails before native work.
    """
    runner.require_bound_parent()
    record, digest = read(path)
    require(type(record) is dict and set(record) == {
        'schema', 'validation', 'build_record', 'build_record_sha256', 'parent_revision',
        'source_sha256', 'checks', 'notes', 'independent_review', 'variants', 'bound_sha256'},
        'dispatch review schema')
    require(record['schema'] == 'kkt_composed_codegen_review_v1'
            and record['validation'] == 'pass', 'dispatch review is pending or failed')
    require(record['build_record'] == str(build_path.resolve())
            and record['build_record_sha256'] == sha(build_path)
            and record['parent_revision'] == build['parent']['revision'] == runner.REVISION
            and record['source_sha256'] == build['source_sha256'],
            'dispatch review build/source/parent mismatch')
    require(type(record['checks']) is dict and set(record['checks']) == set(DISPATCH_CHECKS)
            and all(type(value) is str and len(value.strip()) >= 40
                    for value in record['checks'].values()),
            'dispatch review needs written observations, not pass booleans')
    review_bound = {}
    add(review_bound, build_path, record['build_record_sha256'])
    for key in ('notes', 'independent_review'):
        value = record[key]
        require(type(value) is dict and set(value) == {'path', 'sha256', 'reviewer'}
                and type(value['reviewer']) is str and bool(value['reviewer'].strip()),
                'dispatch review note schema')
        note = Path(value['path'])
        require(note.is_absolute() and str(note.resolve()) == value['path']
                and note != Path(path).resolve(), 'dispatch review note path')
        add(review_bound, note, value['sha256'])
        require(sha(note) == value['sha256'] and len(note.read_text().strip()) >= 100,
                'missing or changed substantive dispatch review notes')
    require(record['notes']['path'] != record['independent_review']['path']
            and record['notes']['reviewer'] != record['independent_review']['reviewer'],
            'dispatch review lacks independent notes')
    require(type(record['variants']) is dict and set(record['variants']) == set(CODEGEN_VARIANTS),
            'dispatch review missing native control/candidate variants')
    for name in CODEGEN_VARIANTS:
        value, variant = record['variants'][name], build['variants'][name]
        obj = build_path.parent/name/'kkt.o'
        binary = Path(variant['binary'])
        obj_key = str(obj.relative_to(build_path.parent))
        require(type(value) is dict and set(value) == {
            'object', 'object_sha256', 'binary', 'binary_sha256', 'receipt'},
            'dispatch variant review schema')
        require(value['object'] == str(obj) and value['object_sha256'] == variant['objects'][obj_key]
                and value['binary'] == str(binary) and value['binary_sha256'] == variant['sha256'],
                'dispatch review inspected different object/binary')
        add(review_bound, obj, value['object_sha256'])
        add(review_bound, binary, value['binary_sha256'])
        receipt_path = Path(value['receipt'])
        require(receipt_path.is_absolute() and str(receipt_path.resolve()) == value['receipt']
                and receipt_path.suffix == '.json', 'dispatch receipt path')
        command = ARCH+[OBJDUMP]+CODEGEN_FLAGS+[str(obj)]
        receipt = runner.check_receipt(receipt_path, command, review_bound)
        stdout, stderr = receipt_path.with_suffix('.stdout'), receipt_path.with_suffix('.stderr')
        add(review_bound, stdout, receipt['stdout_sha256'])
        add(review_bound, stderr, receipt['stderr_sha256'])
        require(bool(stdout.read_text().strip()) and stderr.read_text() == '',
                'dispatch codegen evidence empty or diagnostic')
    add(review_bound, OBJDUMP)
    declared = record['bound_sha256']
    require(type(declared) is dict and bool(declared)
            and all(declared.get(p) == h for p, h in review_bound.items()),
            'dispatch review omitted required artifact bindings')
    for p, h in declared.items():
        require(type(p) is str and Path(p).is_absolute() and str(Path(p).resolve()) == p
                and type(h) is str and re.fullmatch('[0-9a-f]{64}', h) is not None,
                'dispatch review invalid binding')
        add(bound, p, h)
    add(bound, path, digest)
    base.recheck(review_bound)
    base.recheck(bound)
    return dict(record=str(Path(path).resolve()), sha256=digest,
                reviewed_variants=list(CODEGEN_VARIANTS), checks=list(DISPATCH_CHECKS),
                limitation='Archived independent manual source/codegen review, not an automated semantic proof.')


class Gate:
    def __init__(self, output, build_path, dispatch_review):
        self.output, self.build_path = output, build_path
        self.build, self.bound = runner.check_build(build_path)
        # Keep the build inventory exact. The gate, suites and original oracle
        # are additional bindings rather than a circular build dependency.
        for source in (Path(__file__), HERE/'test_correctness.py', FOCUSED_SOURCE,
                       ORIGINAL_HEADER, PACKED_HEADER,
                       ROOT/'benchmark/retention_control.cpp',
                       *(ROOT/'test'/(name+'.cpp') for name in SUITES)):
            add(self.bound, source)
        require(sha(ORIGINAL_HEADER) == ORIGINAL_SHA, 'original helper oracle drift')
        require(sha(PACKED_HEADER) == PACKED_SHA, 'accepted packed helper oracle drift')
        self.dispatch_review = check_dispatch_review(dispatch_review, build_path, self.build, self.bound)
        for compiler in (NATIVE, SANITIZER):
            require(Path(compiler).is_file(), 'missing required compiler: '+compiler)
            add(self.bound, compiler)
        self.commands = []
        self.executions = []
        self.started = time.monotonic_ns()

    def child(self, directory, label, command, *, timeout=CHILD_SECONDS, rss_cap=RSS_BYTES):
        base.recheck(self.bound)
        remaining = CAMPAIGN_SECONDS-(time.monotonic_ns()-self.started)/1e9
        require(remaining > 0, 'correctness campaign ceiling')
        timeout = min(timeout, remaining)
        # Any nonzero native exit, interruption, missing receipt or poisoned
        # resource observation propagates. No partially completed gate passes.
        base.run_owned(command, directory, label, timeout=timeout, rss_cap=rss_cap)
        require(time.monotonic_ns()-self.started <= CAMPAIGN_SECONDS*10**9,
                'correctness campaign ceiling')
        require(not base._launch_blocked and not base.sampler().poisoned, 'unsafe continuation after child')
        path = directory/(label+'.json')
        receipt = runner.check_receipt(path, command, self.bound)
        require(receipt['deadline_seconds'] == timeout and receipt['rss_limit_bytes'] == rss_cap,
                'child limits changed')
        policy = receipt['environment_policy']
        require(set(policy['removed']) == {'CPATH', 'LIBRARY_PATH'}
                and all(value in (None, '') for value in policy['required_empty'].values()),
                'unclean child toolchain environment')
        result = []
        for suffix, key in (('.stdout', 'stdout_sha256'), ('.stderr', 'stderr_sha256')):
            artifact = directory/(label+suffix)
            add(self.bound, artifact, receipt[key])
            result.append(artifact.read_text())
        base.recheck(self.bound)
        self.commands.append(dict(receipt=str(path), command=command, validation='pass',
                                  timeout=timeout, rss_cap=rss_cap))
        return tuple(result)

    def flags(self, sanitized):
        flags = list(self.build['base_flags'])
        if sanitized:
            require(flags.count('-O3') == 1, 'unexpected optimization flags')
            flags[flags.index('-O3')] = '-O1'
            flags += ['-g']+SAN_FLAGS
        require(not any(flag == '-DNDEBUG' or flag.startswith('-DNDEBUG=') for flag in flags),
                'correctness requires active assertions')
        return flags

    def compile(self, folder, compiler, flags, label, source, macros):
        obj = folder/(label+'.o')
        command = ARCH+[compiler]+flags+list(macros)+['-c', str(source), '-o', str(obj)]
        self.child(folder, 'compile-'+label, command, timeout=180, rss_cap=4*1024**3)
        add(self.bound, obj)
        return obj

    def link(self, folder, compiler, label, objects, sanitized):
        binary = folder/label
        sdk = self.build['sdk']
        command = ARCH+[compiler, '-isysroot', sdk, '-L'+sdk+'/usr/lib']
        command += (SAN_FLAGS if sanitized else [])+list(map(str, objects))
        command += ['-Wl,-stack_size,0x20000000', '-o', str(binary)]
        self.child(folder, 'link-'+label, command, timeout=60)
        add(self.bound, binary)
        description, err = self.child(folder, 'file-'+label, ['/usr/bin/file', '-b', str(binary)], timeout=30)
        require(description == 'Mach-O 64-bit executable arm64\n' and err == '', 'non-native correctness binary')
        loads, err = self.child(folder, 'loads-'+label, ['/usr/bin/otool', '-l', str(binary)], timeout=30)
        stacks = re.findall(r'\bcmd LC_MAIN\b(?:(?!Load command).)*?\bstacksize (\d+)', loads, re.S)
        require(stacks == ['536870912'] and err == '', 'missing/duplicate 512 MiB stack')
        return binary

    def native_objects(self, policy, kind):
        name = policy+'-'+kind
        declared = self.build['variants'][name]['objects']
        objects = [self.build_path.parent/name/(Path(source).stem+'.o') for source in base.SOURCES]
        for obj in objects:
            key = str(obj.relative_to(self.build_path.parent))
            require(key in declared and sha(obj) == declared[key], 'native production object drift')
            add(self.bound, obj, declared[key])
        return objects


def run(output, build_path, dispatch_review):
    output.mkdir(parents=True, exist_ok=False)
    status = dict(schema='kkt_composed_correctness_v1', validation='running', native_pass=False,
                  sanitizers_pass=False, focused_n_or_zero_pass=False, dispatch_codegen_pass=False,
                  owned_groups_empty=False, native_process_may_still_be_running=True)
    gate = None
    try:
        gate = Gate(output, build_path, dispatch_review)
        status.update(source_sha256=gate.build['source_sha256'], build_record=str(build_path),
                      build_record_sha256=sha(build_path), compiler_paths={'native': NATIVE, 'sanitizer': SANITIZER},
                      sdk=gate.build['sdk'], sanitizer_options=SAN_ENV, leak_detection=False,
                      suite_instrumentation={'edge_verifier_view_test': 'work', 'retention_control_test': 'none'},
                      policies=list(POLICIES), profiles=['native', 'sanitizer'],
                      child_limit_seconds=CHILD_SECONDS, rss_limit_bytes=RSS_BYTES,
                      campaign_limit_seconds=CAMPAIGN_SECONDS, commands=gate.commands, executions=gate.executions,
                      dispatch_review=gate.dispatch_review, dispatch_codegen_pass=True,
                      parent_revision=gate.build['parent']['revision'], full_kkt_counter_comparisons={})
        snapshot = output/'correctness-source.py'
        with snapshot.open('xb') as stream:
            stream.write(Path(__file__).read_bytes())
        add(gate.bound, snapshot, sha(__file__))
        baseline = {}
        for profile, compiler in (('native', NATIVE), ('sanitizer', SANITIZER)):
            folder = output/profile
            folder.mkdir()
            sanitized = profile == 'sanitizer'
            with sanitizer_environment(sanitized) as previous:
                status.setdefault('previous_sanitizer_environment', {})[profile] = previous
                version, err = gate.child(folder, 'compiler-version', ARCH+[compiler, '--version'], timeout=30)
                require(err == '', 'compiler version diagnostic')
                if sanitized:
                    require(re.search(r'\bclang version 22(?:\.|\s)', version) is not None
                            and 'Target: arm64-' in version and 'Apple clang' not in version,
                            'sanitizer requires native arm64 Clang 22')
                else:
                    require(version == gate.build['compiler'], 'native compiler differs from candidate build')
                sdk, err = gate.child(folder, 'sdk', ARCH+['/usr/bin/xcrun', '--show-sdk-path'], timeout=30)
                require(sdk.strip() == gate.build['sdk'] and err == '', 'SDK drift')
                status.setdefault('compiler_versions', {})[profile] = version
                flags = gate.flags(sanitized)
                for configuration, additions in FOCUSED_CONFIGS:
                    label = 'focused-'+configuration
                    macros = runner.defines('reference', 'work', str(FOCUSED_SOURCE.relative_to(ROOT)))
                    require(WORK in macros and PACKED not in macros and COMPOSED not in macros,
                            'focused main instrumentation/dispatch mismatch')
                    macros += list(additions)
                    main = gate.compile(folder, compiler, flags+['-I'+str(ROOT/'kkt')], label, FOCUSED_SOURCE, macros)
                    binary = gate.link(folder, compiler, label, [main], sanitized)
                    result = gate.child(folder, 'positive-'+label, ARCH+[str(binary)])
                    coverage = check_focused(*result)
                    if 'focused' in baseline:
                        require(result == baseline['focused'], 'focused macro/profile records differ')
                    else:
                        baseline['focused'] = result
                    gate.executions.append(dict(profile=profile, policy='six helper kernels',
                                                configuration=configuration, suite='focused', coverage=coverage,
                                                receipt=str(folder/('positive-'+label+'.json'))))
                policy_results = {}
                for policy in POLICIES:
                    for name in SUITES:
                        kind = 'work' if name == 'edge_verifier_view_test' else 'reference'
                        label = policy+'-'+name
                        if sanitized:
                            objects = [gate.compile(folder, compiler, flags,
                                       policy+'-'+kind+'-'+Path(source).stem, ROOT/source,
                                       runner.defines(policy, kind, source)) for source in base.SOURCES]
                        else:
                            objects = gate.native_objects(policy, kind)
                        source = 'test/'+name+'.cpp'
                        macros = runner.defines(policy, kind, source)
                        require((WORK in macros) == (kind == 'work')
                                and PACKED not in macros and COMPOSED not in macros,
                                'suite main instrumentation/dispatch mismatch')
                        main = gate.compile(folder, compiler, flags, label+'-main', ROOT/source, macros)
                        binary = gate.link(folder, compiler, label, [*objects, main], sanitized)
                        result = gate.child(folder, 'positive-'+label, ARCH+[str(binary)])
                        coverage = check_suite(name, *result)
                        key = (policy, name)
                        if key in baseline:
                            require(result == baseline[key], 'native/sanitizer same-policy suite records differ: '+str(key))
                        else:
                            baseline[key] = result
                        policy_results[key] = result
                        gate.executions.append(dict(profile=profile, policy=policy, suite=name,
                                                    instrumentation=kind, coverage=coverage,
                                                    receipt=str(folder/('positive-'+label+'.json'))))
                require(policy_results[('reference', 'retention_control_test')]
                        == policy_results[('composed', 'retention_control_test')],
                        'retention policy outputs differ')
                status['full_kkt_counter_comparisons'][profile] = compare_full_records(
                    policy_results[('reference', 'edge_verifier_view_test')],
                    policy_results[('composed', 'edge_verifier_view_test')])
                status['sanitizers_pass' if sanitized else 'native_pass'] = True
        require(len(gate.executions) == 14 and len(gate.commands) == 106,
                'incomplete correctness execution matrix')
        require(set(baseline) == {'focused', *((policy, name) for policy in POLICIES for name in SUITES)}
                and status['native_pass'] and status['sanitizers_pass']
                and status['full_kkt_counter_comparisons']['native']
                    == status['full_kkt_counter_comparisons']['sanitizer'],
                'missing completed correctness profile')
        base.recheck(gate.bound)
        require(time.monotonic_ns()-gate.started <= CAMPAIGN_SECONDS*10**9, 'correctness campaign ceiling')
        require(not base._launch_blocked and not base.sampler().poisoned, 'unknown process state')
        status.update(validation='pass', focused_n_or_zero_pass=True,
                      owned_groups_empty=True, native_process_may_still_be_running=False)
    except BaseException as error:
        status.update(validation='failed', error=repr(error))
        raise
    finally:
        if gate is not None:
            status.update(bound_sha256=gate.bound, commands=gate.commands, executions=gate.executions,
                          duration_s=(time.monotonic_ns()-gate.started)/1e9)
        write(output/'gate.json', status)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--dispatch-review', type=Path, required=True,
                        help='Archived, independently reviewed source/codegen record for this exact build')
    parser.add_argument('--released', action='store_true')
    args = parser.parse_args()
    require(args.released, 'correctness requires explicit root release')
    previous = signal.getsignal(signal.SIGTERM)
    def stopped(signum, frame):
        raise KeyboardInterrupt('correctness controller received SIGTERM')
    signal.signal(signal.SIGTERM, stopped)
    try:
        run(args.output.resolve(), args.build.resolve(), args.dispatch_review.resolve())
    finally:
        signal.signal(signal.SIGTERM, previous)


if __name__ == '__main__':
    main()
