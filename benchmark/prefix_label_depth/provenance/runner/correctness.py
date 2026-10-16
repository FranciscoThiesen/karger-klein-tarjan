#!/usr/bin/env python3
"""Prospective bounded correctness gate for prefix-label depth queries.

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
_spec = importlib.util.spec_from_file_location('prefix_correctness_runner', HERE/'run.py')
runner = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(runner)
base, ROOT = runner.base, runner.ROOT
contract = runner.contract
require, sha, write, read, add = runner.require, runner.sha, runner.write, runner.read, runner.add
ARCH = ['/usr/bin/arch', '-arm64']
NATIVE = '/usr/bin/clang++'
SANITIZER = '/opt/homebrew/opt/llvm/bin/clang++'
POLICIES = ('reference', 'prefix')  # Both retain the explicitly selected parent contraction.
SUITES = ('edge_verifier_view_test', 'retention_control_test')
PACKED = '-DKKT_EXPERIMENT_PACKED_MINIMUM'
COMPOSED = '-DKKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP'
PREFIX = '-DKKT_EXPERIMENT_PREFIX_LABEL_DEPTH'
DEPTH = '-DKKT_EXPERIMENT_DEPTH_QUERIES'
COMPRESSED = '-DKKT_EXPERIMENT_COMPRESSED_QUERIES'
PREREQUISITES = (DEPTH, COMPRESSED)
PREREQUISITE_ERROR = 'Prefix-label depth queries require the compressed depth verifier'
WORK = '-DKKT_ENABLE_WORK_STATS'
SAN_FLAGS = ['-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-fno-omit-frame-pointer']
SAN_ENV = {'ASAN_OPTIONS': 'detect_leaks=0:halt_on_error=1:abort_on_error=1',
           'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1'}
RETENTION_STDERR = 'crossover_topology_attempts=1\ncrossover_topology_attempts=1\n'
CAMPAIGN_SECONDS = 3600
CHILD_SECONDS = 300
RSS_BYTES = 12*1024**3
FOCUSED_SOURCE = HERE/'prefix_label_depth_test.cpp'
ORIGINAL_HEADER = HERE/'before/verifier/experimental_depth_queries.hpp'
FOCUSED_BINDINGS = ('before/verifier/experimental_depth_queries.hpp',
                    'after/verifier/experimental_depth_queries.hpp',
                    'after/verifier/experimental_prefix_label_depth.hpp',
                    'before/benchmark/work_metrics.hpp',
                    'before/common/work_stats.hpp', 'after/common/work_stats.hpp',
                    'before/common/phase_stats.hpp', 'after/common/phase_stats.hpp')
DISPATCH_CHECKS = ('old_depth_body_preserved', 'both_verifier_overloads_select_policy',
                   'composed_parent_kkt_preserved', 'controls_no_prefix_dispatch',
                   'retained_depth_constructor_unconditional', 'two_label_traversals_and_scratch_lifetime',
                   'whole_helper_eligibility_and_overflow_fallback', 'word_query_xor_prefix_and_boundary_rank',
                   'single_query_charge_in_each_mode', 'exact_three_two_vertex_work_charges',
                   'two_sequential_lca_build_phase_entries')
CODEGEN_VARIANTS = ('old_parent-reference', 'reference-reference', 'prefix-reference',
                    'reference-phase', 'prefix-phase')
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
    match = re.fullmatch(r'prefix_label_depth_test pass policies=(\d+) trees=(\d+) queries=(\d+) '
                        r'width_checks=(\d+) mask_checks=(\d+) append_checks=(\d+) scalar_queries=(\d+) '
                        r'word_trees=(\d+) fallback_trees=(\d+) word_queries=(\d+) fallback_queries=(\d+) '
                        r'label_checks=(\d+) equal_code_distinct_pairs=(\d+) maximum_depth=(\d+)\n', stdout)
    require(match is not None and stderr == '', 'focused output mismatch')
    policies, trees, queries, widths, masks, appends, scalar, wt, ft, wq, fq, labels, equal, depth = map(int, match.groups())
    require((policies, trees, queries, widths, masks, appends, scalar, depth)
            == (3, 504, 6276084, 201, 66, 84, 4289, 2047), 'focused fixture coverage mismatch')
    require(min(wt, ft, wq, fq) > 0 and wt+ft == trees and wq+fq == queries
            and 0 < labels <= wq and 0 < equal <= wq, 'focused word/fallback coverage mismatch')
    return dict(policies=policies, trees=trees, queries_per_policy=queries, width_checks=widths,
                mask_checks=masks, append_checks=appends, scalar_queries=scalar, word_trees=wt,
                fallback_trees=ft, word_queries=wq, fallback_queries=fq, label_checks=labels,
                equal_code_distinct_pairs=equal, maximum_depth=depth, work_fields=65)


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
    require(len(base.work_fields()) == 65 and set(base.work_fields()) == set(contract.WORK_FIELDS),
            'unexpected full-KKT work schema')
    return rows


def compare_full_records(reference_output, records_output):
    """63 unchanged fields; exact +3V initialization and +2V scan from unchanged V."""
    reference, records = [full_records(*output) for output in (reference_output, records_output)]
    total_vertices = changed_records = 0
    for left, right in zip(reference, records):
        require({k: v for k, v in left.items() if k != 'stats'}
                == {k: v for k, v in right.items() if k != 'stats'},
                'full-KKT policy identity/fingerprint/IDs differ')
        vertices = contract.compare(left['stats'], right['stats'])
        total_vertices += vertices
        changed_records += vertices > 0
    return dict(records=len(reference), unchanged_fields=63, changed_fields=list(contract.CHANGED_FIELDS),
                reference_lca_vertices=total_vertices, additional_initialized_slots=3*total_vertices,
                additional_block_scan_visits=2*total_vertices, records_with_positive_delta=changed_records)


def check_environment(policy):
    require(set(policy['removed']) == {'CPATH', 'LIBRARY_PATH'}
            and type(policy['required_empty']) is dict
            and set(base.EMPTY_ENVIRONMENT) <= set(policy['required_empty'])
            and all(type(key) is str and (key in base.EMPTY_ENVIRONMENT or key.startswith('DYLD_'))
                    for key in policy['required_empty'])
            and all(value in (None, '') for value in policy['required_empty'].values()),
            'unclean child toolchain environment')


def check_negative_receipt(path, command, bound, timeout, rss_cap):
    """Validate the actual failed compiler receipt without rewriting it as success."""
    receipt, digest = read(path)
    add(bound, path, digest)
    require(receipt['command'] == command and receipt['cwd'] == str(ROOT), 'negative child command/cwd drift')
    require(type(receipt['exit_code']) is int and receipt['exit_code'] == 1
            and receipt['validation'] == 'failed'
            and receipt.get('error') == "RuntimeError('nonzero native exit')",
            'negative child failed for an unintended reason')
    require('cleanup_error' not in receipt and receipt['group_empty'] is True
            and receipt['native_process_may_still_be_running'] is False, 'negative child group unknown')
    require(type(receipt['pgid']) is int and receipt['pgid'] > 0, 'negative child invalid process group')
    start, exited, finished = (receipt[k] for k in
                              ('started_monotonic_ns', 'exit_monotonic_ns', 'finished_monotonic_ns'))
    require(all(base.uint(x) for x in (start, exited, finished)) and start <= exited <= finished
            and receipt['duration_s'] == (finished-start)/1e9, 'negative child interval/duration drift')
    require(type(receipt['deadline_seconds']) in (int, float) and 0 < timeout <= CHILD_SECONDS
            and receipt['deadline_seconds'] == timeout and exited-start <= timeout*1e9
            and receipt['rss_limit_bytes'] == rss_cap, 'negative child resource limit drift')
    cleanup = receipt['cleanup']
    require(cleanup.get('native_exit_known') is True and cleanup.get('group_exit_known') is True
            and cleanup.get('native_process_may_still_be_running') is False
            and type(cleanup.get('returncode')) is int and cleanup['returncode'] == 1
            and cleanup.get('process_group') == receipt['pgid'], 'negative child cleanup identity')
    require(cleanup['group_verification']['validation'] == 'pass'
            and cleanup['group_verification']['members'] == [], 'negative child surviving group')
    failures, peaks = 0, []
    for event in receipt['observations']:
        require(event['validation'] in ('pass', 'unavailable'), 'negative child poisoned observation')
        failures = failures+1 if event['validation'] == 'unavailable' else 0
        require(failures < 3, 'negative child three unavailable observations')
        if event['validation'] == 'pass':
            require(base.uint(event['rss_kib']) and event['rss_kib']*1024 <= rss_cap,
                    'negative child resource ceiling')
            peaks.append(event['rss_kib']*1024)
    require(type(receipt['rss_samples']) is int and receipt['rss_samples'] == len(receipt['observations'])
            and receipt['peak_sampled_group_rss_bytes'] == max(peaks, default=0),
            'negative child resource summary drift')
    check_environment(receipt['environment_policy'])
    return receipt


def check_prerequisite_diagnostic(stdout, stderr):
    message = re.escape(PREREQUISITE_ERROR)
    require(stdout == '' and re.search(r'(?:^|\n)[^\n]*error: (?:"'+message+r'"|'+message+r')(?:\n|$)', stderr),
            'missing the prefix-label prerequisite compiler diagnostic')


def check_macro_prerequisites(gate, build_path, build, bound):
    """Replay both actual compiler rejections, including command and raw diagnostics."""
    runner.require_bound_parent()
    require(gate.get('macro_prerequisites_pass') is True
            and gate.get('build_record') == str(build_path.resolve())
            and gate.get('build_record_sha256') == sha(build_path), 'unbound macro prerequisite gate')
    add(bound, build_path, gate['build_record_sha256'])
    add(bound, ROOT/'verifier/verifier_v2.cpp', build['source_sha256'][str(ROOT/'verifier/verifier_v2.cpp')])
    add(bound, NATIVE)
    records = gate.get('macro_negative_executions')
    require(type(records) is list and len(records) == 2, 'incomplete macro prerequisite matrix')
    full = list(build['base_flags'])+runner.defines('prefix', 'reference', 'verifier/verifier_v2.cpp')
    require(PREFIX in full and all(full.count(flag) == 1 for flag in PREREQUISITES),
            'invalid normal prefix-label compile prerequisites')
    previous_finish = -1
    folder = None
    for index, (item, missing) in enumerate(zip(records, PREREQUISITES)):
        require(type(item) is dict and set(item) == {'missing_prerequisite', 'receipt', 'actual_exit'}
                and item['missing_prerequisite'] == missing and type(item['actual_exit']) is int
                and item['actual_exit'] == 1, 'macro prerequisite record schema/order')
        path = Path(item['receipt'])
        require(path.is_absolute() and str(path.resolve()) == item['receipt']
                and path.name == 'reject-prerequisite-'+str(index)+'.json'
                and path.parent.name == 'native', 'macro prerequisite receipt path')
        if folder is None: folder = path.parent
        require(path.parent == folder, 'macro prerequisite campaign folders differ')
        command = ARCH+[NATIVE]+[flag for flag in full if flag != missing]
        command += ['-fsyntax-only', str(ROOT/'verifier/verifier_v2.cpp')]
        receipt, _ = read(path)
        timeout = receipt['deadline_seconds']
        require(type(timeout) in (int, float) and 0 < timeout <= 180, 'macro prerequisite deadline')
        receipt = check_negative_receipt(path, command, bound, timeout, 4*1024**3)
        require(receipt['started_monotonic_ns'] >= previous_finish, 'overlapping macro prerequisite children')
        previous_finish = receipt['finished_monotonic_ns']
        saved = [row for row in gate['commands'] if row['receipt'] == str(path)]
        require(len(saved) == 1 and saved[0] == dict(receipt=str(path), command=command,
                validation='expected-rejection', expected_exit=1, timeout=timeout, rss_cap=4*1024**3),
                'macro prerequisite command metadata differs')
        outputs = []
        for suffix, key in (('.stdout', 'stdout_sha256'), ('.stderr', 'stderr_sha256')):
            artifact = path.with_suffix(suffix)
            add(bound, artifact, receipt[key]); outputs.append(artifact.read_text())
        check_prerequisite_diagnostic(*outputs)
    base.recheck(bound)
    return dict(rejections=2, missing_prerequisites=list(PREREQUISITES), actual_exit=1)


def check_dispatch_review(path, build_path, build, bound):
    """Require a real archived review artifact; do not accept a CLI pass flag.

    Root creates schema kkt_prefix_codegen_review_v1 only after inspection:
      validation: pass; build_record/path hash; parent_revision; parent_policy; source_sha256;
      checks: every DISPATCH_CHECKS key mapped to a written observation;
      notes and independent_review: {path, sha256, reviewer};
      variants: each CODEGEN_VARIANTS key mapped to {object, object_sha256,
        binary, binary_sha256, object_receipt, binary_receipt};
      bound_sha256: exact hashes for every consumed build, object, binary,
        compiler-tool, receipt, stdout/stderr and review-note artifact.

    Each receipt must describe the owned command ARCH+[OBJDUMP]+CODEGEN_FLAGS+
    [object_or_binary]. Notes provide the manual source/loop observations, including
    cloned/inlined bodies when necessary; the validator does not pretend to
    prove assembly semantics by searching for a symbol. No codegen command is
    launched here. Missing/pending/mismatched evidence fails before native work.
    """
    runner.require_bound_parent()
    record, digest = read(path)
    require(type(record) is dict and set(record) == {
        'schema', 'validation', 'build_record', 'build_record_sha256', 'parent_revision',
        'parent_policy', 'source_sha256', 'checks', 'notes', 'independent_review', 'variants', 'bound_sha256'},
        'dispatch review schema')
    require(record['schema'] == 'kkt_prefix_codegen_review_v1'
            and record['validation'] == 'pass', 'dispatch review is pending or failed')
    require(record['build_record'] == str(build_path.resolve())
            and record['build_record_sha256'] == sha(build_path)
            and record['parent_revision'] == build['parent']['revision'] == runner.REVISION
            and record['parent_policy'] == build['parent']['policy'] == runner.PARENT_POLICY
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
    previous_finish = -1
    for name in CODEGEN_VARIANTS:
        value, variant = record['variants'][name], build['variants'][name]
        obj = build_path.parent/name/'verifier_v2.o'
        binary = Path(variant['binary'])
        obj_key = str(obj.relative_to(build_path.parent))
        require(type(value) is dict and set(value) == {
            'object', 'object_sha256', 'binary', 'binary_sha256', 'object_receipt', 'binary_receipt'},
            'dispatch variant review schema')
        require(value['object'] == str(obj) and value['object_sha256'] == variant['objects'][obj_key]
                and value['binary'] == str(binary) and value['binary_sha256'] == variant['sha256'],
                'dispatch review inspected different object/binary')
        add(review_bound, obj, value['object_sha256'])
        add(review_bound, binary, value['binary_sha256'])
        for target, receipt_key in ((obj, 'object_receipt'), (binary, 'binary_receipt')):
            receipt_path = Path(value[receipt_key])
            require(receipt_path.is_absolute() and str(receipt_path.resolve()) == value[receipt_key]
                    and receipt_path.suffix == '.json', 'dispatch receipt path')
            command = ARCH+[OBJDUMP]+CODEGEN_FLAGS+[str(target)]
            receipt = runner.check_receipt(receipt_path, command, review_bound)
            require(receipt['started_monotonic_ns'] >= previous_finish,
                    'overlapping or unordered codegen receipts')
            previous_finish = receipt['finished_monotonic_ns']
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
                parent_policy=record['parent_policy'],
                reviewed_variants=list(CODEGEN_VARIANTS), checks=list(DISPATCH_CHECKS),
                limitation='Archived independent manual source/codegen review, not an automated semantic proof.')


class Gate:
    def __init__(self, output, build_path, dispatch_review):
        self.output, self.build_path = output, build_path
        self.build, self.bound = runner.check_build(build_path)
        # Keep the build inventory exact. The gate, suites and original oracle
        # are additional bindings rather than a circular build dependency.
        for source in (Path(__file__), HERE/'test_correctness.py', FOCUSED_SOURCE,
                       HERE/'contract.py', *(HERE/name for name in FOCUSED_BINDINGS),
                       ROOT/'benchmark/retention_control.cpp',
                       *(ROOT/'test'/(name+'.cpp') for name in SUITES)):
            add(self.bound, source)
        original_key = str(build_path.parent/'parent-source/verifier/experimental_depth_queries.hpp')
        require(sha(ORIGINAL_HEADER) == self.build['parent']['source_sha256'][original_key],
                'original depth helper oracle differs from bound parent')
        for name in FOCUSED_BINDINGS:
            relative = name.split('/', 1)[1]
            require(sha(HERE/name) == sha(ROOT/relative), 'focused snapshot differs from production: '+name)
        self.dispatch_review = check_dispatch_review(dispatch_review, build_path, self.build, self.bound)
        for compiler in (NATIVE, SANITIZER):
            require(Path(compiler).is_file(), 'missing required compiler: '+compiler)
            add(self.bound, compiler)
        self.commands = []
        self.executions = []
        self.macro_negative_executions = []
        self.started = time.monotonic_ns()

    def child(self, directory, label, command, *, timeout=CHILD_SECONDS, rss_cap=RSS_BYTES, expected_exit=0):
        require(expected_exit in (0, 1), 'unsupported expected child exit')
        base.recheck(self.bound)
        remaining = CAMPAIGN_SECONDS-(time.monotonic_ns()-self.started)/1e9
        require(remaining > 0, 'correctness campaign ceiling')
        timeout = min(timeout, remaining)
        # Any nonzero native exit, interruption, missing receipt or poisoned
        # resource observation propagates. No partially completed gate passes.
        try:
            base.run_owned(command, directory, label, timeout=timeout, rss_cap=rss_cap)
        except RuntimeError as error:
            if expected_exit != 1 or str(error) != 'nonzero native exit':
                raise
        require(time.monotonic_ns()-self.started <= CAMPAIGN_SECONDS*10**9,
                'correctness campaign ceiling')
        require(not base._launch_blocked and not base.sampler().poisoned, 'unsafe continuation after child')
        path = directory/(label+'.json')
        receipt = (check_negative_receipt(path, command, self.bound, timeout, rss_cap) if expected_exit
                   else runner.check_receipt(path, command, self.bound))
        require(receipt['deadline_seconds'] == timeout and receipt['rss_limit_bytes'] == rss_cap,
                'child limits changed')
        check_environment(receipt['environment_policy'])
        result = []
        for suffix, key in (('.stdout', 'stdout_sha256'), ('.stderr', 'stderr_sha256')):
            artifact = directory/(label+suffix)
            add(self.bound, artifact, receipt[key])
            result.append(artifact.read_text())
        base.recheck(self.bound)
        self.commands.append(dict(receipt=str(path), command=command,
                                  validation='expected-rejection' if expected_exit else 'pass',
                                  expected_exit=expected_exit, timeout=timeout, rss_cap=rss_cap))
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
    status = dict(schema='kkt_prefix_correctness_v1', validation='running', native_pass=False,
                  sanitizers_pass=False, focused_exact_prefix_pass=False, dispatch_codegen_pass=False,
                  macro_prerequisites_pass=False, macro_negative_executions=[],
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
                      parent_revision=gate.build['parent']['revision'],
                      parent_policy=gate.build['parent']['policy'], full_kkt_counter_comparisons={})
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
                if not sanitized:
                    full_flags = flags+runner.defines('prefix', 'reference', 'verifier/verifier_v2.cpp')
                    require(PREFIX in full_flags and all(full_flags.count(flag) == 1 for flag in PREREQUISITES),
                            'missing candidate prerequisite in normal compile recipe')
                    for index, missing in enumerate(PREREQUISITES):
                        label = 'reject-prerequisite-'+str(index)
                        without_prerequisite = [flag for flag in full_flags if flag != missing]
                        command = ARCH+[compiler]+without_prerequisite+['-fsyntax-only', str(ROOT/'verifier/verifier_v2.cpp')]
                        result = gate.child(folder, label, command, timeout=180, rss_cap=4*1024**3, expected_exit=1)
                        check_prerequisite_diagnostic(*result)
                        gate.macro_negative_executions.append(dict(missing_prerequisite=missing,
                            receipt=str(folder/(label+'.json')), actual_exit=1))
                label = 'focused'
                macros = runner.defines('reference', 'work', str(FOCUSED_SOURCE.relative_to(ROOT)))
                require(WORK in macros and not any(flag in macros for flag in (PACKED, COMPOSED, PREFIX)),
                        'focused main instrumentation/dispatch mismatch')
                main = gate.compile(folder, compiler, flags, label, FOCUSED_SOURCE, macros)
                binary = gate.link(folder, compiler, label, [main], sanitized)
                result = gate.child(folder, 'positive-'+label, ARCH+[str(binary)])
                coverage = check_focused(*result)
                if 'focused' in baseline:
                    require(result == baseline['focused'], 'focused native/sanitizer records differ')
                else:
                    baseline['focused'] = result
                gate.executions.append(dict(profile=profile, policy='three private depth helpers',
                                            suite='focused', coverage=coverage,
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
                                and not any(flag in macros for flag in (PACKED, COMPOSED, PREFIX)),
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
                        == policy_results[('prefix', 'retention_control_test')],
                        'retention policy outputs differ')
                status['full_kkt_counter_comparisons'][profile] = compare_full_records(
                    policy_results[('reference', 'edge_verifier_view_test')],
                    policy_results[('prefix', 'edge_verifier_view_test')])
                require(status['full_kkt_counter_comparisons'][profile]['records_with_positive_delta'] > 0,
                        'full-KKT suite never constructed a depth helper')
                status['sanitizers_pass' if sanitized else 'native_pass'] = True
        require(len(gate.executions) == 10 and len(gate.commands) == 88
                and [x['missing_prerequisite'] for x in gate.macro_negative_executions] == list(PREREQUISITES),
                'incomplete correctness execution matrix')
        require(set(baseline) == {'focused', *((policy, name) for policy in POLICIES for name in SUITES)}
                and status['native_pass'] and status['sanitizers_pass']
                and status['full_kkt_counter_comparisons']['native']
                    == status['full_kkt_counter_comparisons']['sanitizer'],
                'missing completed correctness profile')
        base.recheck(gate.bound)
        require(time.monotonic_ns()-gate.started <= CAMPAIGN_SECONDS*10**9, 'correctness campaign ceiling')
        require(not base._launch_blocked and not base.sampler().poisoned, 'unknown process state')
        status.update(validation='pass', focused_exact_prefix_pass=True, macro_prerequisites_pass=True,
                      macro_negative_executions=gate.macro_negative_executions,
                      owned_groups_empty=True, native_process_may_still_be_running=False)
        check_macro_prerequisites(status, build_path, gate.build, gate.bound)
        require(time.monotonic_ns()-gate.started <= CAMPAIGN_SECONDS*10**9,
                'correctness final replay exceeded campaign ceiling')
    except BaseException as error:
        status.update(validation='failed', error=repr(error))
        raise
    finally:
        if gate is not None:
            status.update(bound_sha256=gate.bound, commands=gate.commands, executions=gate.executions,
                          macro_negative_executions=gate.macro_negative_executions,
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
