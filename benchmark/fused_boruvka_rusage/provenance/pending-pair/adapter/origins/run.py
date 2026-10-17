#!/usr/bin/env python3
"""Two relinks and a fixed paired counter diagnostic. Root alone releases execution."""
import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import json
from pathlib import Path
import signal
import sys
import time

HERE = Path(__file__).resolve().parent
PREFIX_ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
INPLACE_ROOT = Path('/Users/random_person/Desktop/kkt-inplace-quotient')
REVISION = '031062b944b6d060b7549f2d1a0925c8343e5d20'
PINS_SHA = '5237c91c0efe4ad281f485be74a2f3f333e93300a4f1bde890f48f9f8a441004'
POLICIES = ('reference', 'inplace')
OBJECT_NAMES = ('boruvka.o', 'kruskal.o', 'prim.o', 'lca.o', 'union_find.o',
                'graph_utils.o', 'verifier_v2.o', 'kkt.o')
SOURCES = ('run.py', 'test_run.py', 'README.md', 'PINS.json')
CHILD_SECONDS, CAMPAIGN_SECONDS, RSS = 300, 7200, 12*1024**3
ARCH = ['/usr/bin/arch', '-arm64']


def require(ok, why):
    if not ok: raise RuntimeError(why)


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def exact(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def canonical(path):
    path = Path(path)
    require(path.is_absolute() and str(path) == str(path.resolve()), 'canonical absolute path required')
    return path


def read(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    def invalid(value): raise RuntimeError('nonfinite JSON value: '+value)
    digest = sha(path)
    value = json.loads(Path(path).read_text(), object_pairs_hook=pairs, parse_constant=invalid)
    require(sha(path) == digest, 'record changed while reading')
    return value, digest


def module(path, name):
    previous = list(sys.path)
    try:
        sys.path.insert(0, str(path.parent))
        spec = importlib.util.spec_from_file_location(name, path)
        result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
        return result
    finally: sys.path[:] = previous


@contextmanager
def project_imports():
    # Frozen worktrees import legacy helpers by the same bare names. Their
    # __file__ roots enter source inventories, even when their bytes are equal.
    def local(value):
        path = getattr(value, '__file__', None)
        return path is not None and any(root in Path(path).resolve().parents
                                        for root in (PREFIX_ROOT, INPLACE_ROOT))
    saved = {name: value for name, value in list(sys.modules.items()) if local(value)}
    for name in saved: del sys.modules[name]
    try: yield
    finally:
        for name, value in list(sys.modules.items()):
            if local(value): del sys.modules[name]
        sys.modules.update(saved)


def inventory(): return {str(HERE/p): sha(HERE/p) for p in SOURCES}


def main_flags(command, root):
    require(command[:3] == ARCH+['/usr/bin/clang++'] and command.count('-c') == 1
            and command.count('-o') == 1 and command[-2] == '-o'
            and command.index('-c') == len(command)-4, 'main compile recipe shape')
    flags = command[3:command.index('-c')]
    require(flags.count('-I'+str(root)) == 1, 'main include root')
    ndebug = False
    for flag in flags:
        if flag == '-DNDEBUG' or flag.startswith('-DNDEBUG='): ndebug = True
        if flag == '-UNDEBUG': ndebug = False
    require(not ndebug, 'assertions must remain enabled')
    require(not any(flag.startswith(('-flto', '-fsanitize=', '-DKKT_ENABLE_WORK_STATS',
                    '-DKKT_ENABLE_PHASE_STATS', '-DKKT_SCALING_ALLOCATIONS')) for flag in flags),
            'instrumented/LTO main')
    return [('-I<ROOT>' if flag == '-I'+str(root) else flag) for flag in flags
            if flag != '-UNDEBUG' and flag != '-DNDEBUG' and not flag.startswith('-DNDEBUG=')]


def paired_objects(core, folder, original):
    """Both policies use fresh core02 objects; only their KKT object differs."""
    objects = {}
    for policy in POLICIES:
        objects[policy] = {}
        for name in OBJECT_NAMES:
            path = folder/('kkt-'+policy+'.o' if name == 'kkt.o' else name)
            digest = core['generated_sha256'][str(path)]
            if name != 'kkt.o':
                require(name in original and digest == original[name], 'original non-KKT object differs: '+name)
            objects[policy][str(path)] = digest
    require(set(original) == set(OBJECT_NAMES), 'exact original eight production objects required')
    shared = {str(folder/name) for name in OBJECT_NAMES if name != 'kkt.o'}
    require(set(objects['reference']) & set(objects['inplace']) == shared
            and objects['reference'][str(folder/'kkt-reference.o')] != objects['inplace'][str(folder/'kkt-inplace.o')],
            'sole KKT object pivot required')
    return objects


def frozen():
    """Completed core/full/manual-codegen proof; no default-policy substitution."""
    require(type(PINS_SHA) is str and len(PINS_SHA) == 64, 'pending actual full/codegen bindings')
    require(sha(HERE/'PINS.json') == PINS_SHA, 'dependency pins drift')
    pins, _ = read(HERE/'PINS.json')
    require(pins['status'] == 'bound_completed_gates' and pins['revision'] == REVISION,
            'completed in-place prerequisites required')
    for path, digest in pins['sha256'].items():
        canonical(path); require(sha(path) == digest, 'frozen dependency drift: '+path)
    with project_imports():
        old_counter = module(Path(pins['rusage_run']), 'inplace_rusage_frozen_counter')
        larger, native, main, parser, bound = old_counter.check_build(canonical(pins['rusage_build']))
    with project_imports():
        collector = module(Path(pins['collector']), 'inplace_rusage_frozen_codegen')
        require(collector.ROOT == INPLACE_ROOT and str(collector.FULL) == pins['full_record']
                and str(collector.RESULT/'core.json') == pins['core_record']
                and str(collector.OUTPUT/'collection.json') == pins['collection'], 'gate path mismatch')
        for name in ('full_record', 'collection', 'manual_review'):
            require(pins[name] in pins['sha256'], 'missing actual prerequisite digest')
        # check_review -> check -> full03.check('full') -> core02.check('core').
        # This preserves all strict existing source/receipt/runtime/semantic joins.
        gate, proof, collection = collector.check_review(canonical(pins['manual_review']))
    require(native.base.ROOT == larger.ROOT == PREFIX_ROOT and gate.ROOT == INPLACE_ROOT
            and main['revision'] == REVISION, 'owner or parent mismatch')
    core = gate.read(canonical(pins['core_record']))
    require(core['suite'] == 'core' and core['commands_completed'] == 49 and core['validation'] == 'pass',
            'complete fresh core02 required')
    core_binding = gate.read(canonical(pins['core_bindings']))
    core_recipe = gate.read(canonical(pins['core_recipe']))
    require(core_recipe['parent_revision'] == REVISION and core_recipe['root'] == str(INPLACE_ROOT)
            and core_recipe['output'] == str(Path(pins['core_record']).parent), 'core recipe identity')
    original_folder = canonical(pins['rusage_build']).parent
    focused = Path(pins['core_record']).parent/'focused-native'
    require((original_folder/'compiler.stdout').read_text() == (focused/'compiler-version.stdout').read_text()
            == core_binding['native_compiler_version']
            and (original_folder/'sdk.stdout').read_text().strip() == (focused/'sdk.stdout').read_text().strip()
            == core_binding['sdk'], 'compiler/SDK join')
    old_commands = [c['command'] for c in main['commands'] if '-c' in c['command']]
    require(len(old_commands) == 1, 'one existing counter main required')
    flags = main_flags(old_commands[0], PREFIX_ROOT)
    folder = Path(pins['core_record']).parent/'plain-core'
    compile_main = gate.read(folder/'compile-diagnostic.json')['command']
    require(main_flags(compile_main, INPLACE_ROOT) == flags, 'effective counter/main flags differ')
    for name, digest in pins['shared_header_sha256'].items():
        for root in (PREFIX_ROOT, INPLACE_ROOT):
            require(sha(root/name) == digest, 'public/fixture header differs: '+name)
            native.add(bound, root/name, digest)
    macro = '-DKKT_EXPERIMENT_INPLACE_QUOTIENT'
    for policy in POLICIES:
        commands = [x['argv'] for x in core_recipe['commands']
                    if x['stage'] == 'plain-core' and x['label'] == 'compile-kkt-'+policy]
        require(len(commands) == 1 and (macro in commands[0]) == (policy == 'inplace')
                and not any(x.startswith(('-DKKT_ENABLE_WORK_STATS','-DKKT_ENABLE_PHASE_STATS',
                                          '-DKKT_SCALING_ALLOCATIONS')) for x in commands[0]),
                'plain KKT control/candidate dispatch mismatch')
    original = {Path(path).name: digest for path, digest in main['artifacts']['reused_objects'].items()}
    objects = paired_objects(core, folder, original)
    for values in objects.values():
        for path, digest in values.items(): native.add(bound,path,digest)
    for source in (proof, pins['sha256'], inventory()):
        for path, digest in source.items(): native.add(bound, path, digest)
    native.base.recheck(bound)
    return dict(larger=larger, native=native, parser=parser, main=main, selected={'sdk':core_binding['sdk']},
                objects=objects, bound=bound, pins=pins)


def recipes(context, out):
    sdk = context['selected']['sdk']; main = context['main']['artifacts']['main_object']; result = []
    for policy in POLICIES:
        folder = out/policy; binary = folder/'diagnostic'
        command = ARCH+['/usr/bin/clang++', '-isysroot', sdk, '-L'+sdk+'/usr/lib']
        command += list(context['objects'][policy])+[main, '-Wl,-stack_size,0x20000000', '-o', str(binary)]
        result.extend([(folder/'link.json', command, 60, RSS),
                       (folder/'file.json', ['/usr/bin/file', '-b', str(binary)], 60, 1024**3),
                       (folder/'otool.json', ['/usr/bin/otool', '-l', str(binary)], 60, 1024**3)])
    require(len(result) == 6, 'six link/profile commands required')
    return result


def inputs(context):
    pins = context['pins']
    return {name: dict(path=pins[name], sha256=sha(pins[name]))
            for name in ('rusage_build', 'core_record', 'full_record', 'collection', 'manual_review')}


def artifacts(context, out):
    main = context['main']['artifacts']
    return {policy: dict(binary=str(out/policy/'diagnostic'), binary_sha256=sha(out/policy/'diagnostic'),
                        main_object=main['main_object'], main_object_sha256=main['main_object_sha256'],
                        reused_objects=context['objects'][policy]) for policy in POLICIES}


def join_record(native, record, bound):
    require(type(record.get('bound_sha256')) is dict
            and all(record['bound_sha256'].get(p) == h for p, h in bound.items()), 'record omits bound evidence')
    for p, h in record['bound_sha256'].items():
        canonical(p); native.add(bound, p, h)


def build(out):
    context = frozen(); native, larger, bound = [context[k] for k in ('native', 'larger', 'bound')]
    out.mkdir(parents=True, exist_ok=False)
    info = dict(schema='kkt_inplace_rusage_build_v1', validation='running', revision=REVISION,
                source_sha256=inventory(), inputs=inputs(context), commands=[], bound_sha256=bound)
    native.base.write(out/'build.json', info)
    try:
        previous = 0
        for path, argv, seconds, rss in recipes(context, out):
            native.base.recheck(bound)
            native.base.run_owned(argv, path.parent, path.stem, timeout=seconds, rss_cap=rss)
            receipt = larger.check_receipt(native, path, argv, bound, seconds, rss)
            previous = larger.c.serial(receipt, previous, time.monotonic_ns()); info['commands'].append(receipt)
            require(path.with_suffix('.stderr').read_bytes() == b'', 'link/profile diagnostics')
        for policy in POLICIES: larger.inspect_profile(out/policy)
        info['variants'] = artifacts(context, out)
        for value in info['variants'].values(): native.add(bound, value['binary'], value['binary_sha256'])
        native.base.recheck(bound); require(not native.base._launch_blocked, 'unknown owned exit')
        info['validation'] = 'pass'
    except BaseException as error:
        info.update(validation='failed', error=repr(error)); raise
    finally:
        blocked = native.base._launch_blocked
        info.update(owned_groups_empty=not blocked, native_process_may_still_be_running=blocked)
        if blocked and info['validation'] == 'pass': info.update(validation='failed', error='late unknown owned exit')
        native.base.write(out/'build.json', info)
        if blocked: raise RuntimeError('owned exit is unknown')


def check_build(path):
    context = frozen(); native, larger, bound = [context[k] for k in ('native', 'larger', 'bound')]
    info, digest = read(path)
    require(info.get('schema') == 'kkt_inplace_rusage_build_v1' and info.get('validation') == 'pass'
            and 'error' not in info and info.get('owned_groups_empty') is True
            and info.get('native_process_may_still_be_running') is False
            and info.get('revision') == REVISION and exact(info.get('source_sha256'), inventory())
            and exact(info.get('inputs'), inputs(context)), 'invalid paired build')
    commands = recipes(context, path.parent)
    require(type(info.get('commands')) is list and len(info['commands']) == 6, 'six receipts required')
    previous = 0
    for saved, (receipt_path, argv, seconds, rss) in zip(info['commands'], commands):
        receipt = larger.check_receipt(native, receipt_path, argv, bound, seconds, rss)
        require(exact(saved, receipt), 'stored link/profile receipt differs')
        previous = larger.c.serial(receipt, previous, 2**64-1)
        require(receipt_path.with_suffix('.stderr').read_bytes() == b'', 'link/profile diagnostics')
    for policy in POLICIES: larger.inspect_profile(path.parent/policy)
    require(exact(info.get('variants'), artifacts(context, path.parent)), 'binary/main/objects/policy drift')
    for value in info['variants'].values(): native.add(bound, value['binary'], value['binary_sha256'])
    join_record(native, info, bound); native.add(bound, path, digest); native.base.recheck(bound)
    return context, info


def schedule(parser):
    cases = parser.cases(); require(len(cases) == 24, 'fixed 24 inputs required')
    return [dict(case_index=i, case=case, policy=policy, order='AB' if i%2 == 0 else 'BA', position=position)
            for i, case in enumerate(cases)
            for position, policy in enumerate(POLICIES if i%2 == 0 else tuple(reversed(POLICIES)))]


def declaration(parser):
    return dict(schedule=schedule(parser), input_cases=24, children=48, rows=144,
                warmup_rows=48, retained_rows=96, warmups_per_child=1, repetitions=2,
                policies=list(POLICIES), child_seconds=CHILD_SECONDS, campaign_seconds=CAMPAIGN_SECONDS,
                rss_bytes=RSS, assertions='enabled', production_profile='reference', counter_flavor=6,
                classification='diagnostic_only_host_quietness_not_established',
                interval='unchanged V6 snapshots outside original clock/lambda block',
                policy_identity='outer binding only; original raw rows unchanged',
                reference_policy='fresh_composed_prefix031', candidate_policy='inplace',
                comparison_scope='fresh selected031 composed/prefix control versus owned second contraction',
                rows_removed=0, rows_adjusted=0)


def command(build_record, item):
    require(item['policy'] in POLICIES, 'unknown policy')
    case = item['case']
    return ARCH+[build_record['variants'][item['policy']]['binary'], case['family'], str(case['n']),
                 str(case['graph_seed']), str(case['sampling_seed']), '2']


def child_binding(index, item, build_record, out, seconds):
    require(type(index) is int and index >= 0 and item['policy'] in POLICIES, 'child identity')
    label = f'{index:03d}-{item["policy"]}'
    variant = build_record['variants'][item['policy']]
    return dict(index=index, **item, label=label, binary=variant['binary'], binary_sha256=variant['binary_sha256'],
                receipt=str(out/(label+'.json')), stdout=str(out/(label+'.stdout')), rows=3, deadline_seconds=seconds)


def read_child(context, out, index, item, build_record, expected, seconds):
    native, larger, parser, bound = [context[k] for k in ('native', 'larger', 'parser', 'bound')]
    saved = child_binding(index, item, build_record, out, seconds); path = Path(saved['receipt'])
    receipt = larger.check_receipt(native, path, command(build_record, item), bound, seconds, RSS)
    require(path.with_suffix('.stderr').read_bytes() == b'', 'counter/solver diagnostic output')
    raw = Path(saved['stdout']); digest = sha(raw); case = item['case']
    key = tuple(case[k] for k in ('family', 'n', 'graph_seed', 'sampling_seed'))
    rows = parser.rows(raw.read_text(), case, native.base, native.base.work_fields(), expected[key])
    parser.require_owned(rows, receipt['pgid'])
    require(sha(raw) == digest == receipt['stdout_sha256'], 'raw output changed')
    saved['stdout_sha256'] = digest
    return saved, rows, receipt


def fixture_pair(ledger, item, rows):
    values = [tuple(row[k] for k in ('family', 'n', 'm', 'graph_seed', 'sampling_seed',
                                    'input_fingerprint', 'topology_fingerprint')) for row in rows]
    require(len(values) == 3 and all(v == values[0] for v in values), 'within-child fixture identity')
    key = item['case_index']
    require(key not in ledger or ledger[key] == values[0], 'paired fixture identity differs')
    ledger[key] = values[0]


def remaining(start, now):
    require(type(start) is int and type(now) is int and 0 <= start <= now < 2**64, 'monotonic clock domain')
    left = CAMPAIGN_SECONDS-(now-start)/1e9
    require(left > 0, 'campaign deadline')
    return min(CHILD_SECONDS, left)


def finish(info, start, end, blocked):
    info.update(finished_monotonic_ns=end, duration_s=(end-start)/1e9,
                owned_groups_empty=not blocked, native_process_may_still_be_running=blocked)
    if info['validation'] == 'pass' and (blocked or not start <= end <= start+CAMPAIGN_SECONDS*10**9):
        info.update(validation='failed', error='late campaign deadline or unknown owned exit')


def capture(out, build_path, context_paths):
    context, build_record = check_build(build_path)
    native, larger, parser, bound = [context[k] for k in ('native', 'larger', 'parser', 'bound')]
    expected = native.base.historical_inputs()
    for path in context_paths: native.add(bound, path)
    out.mkdir(parents=True, exist_ok=False); declared = declaration(parser)
    native.base.write(out/'declaration.json', declared); native.add(bound, out/'declaration.json')
    start = time.monotonic_ns(); previous = start; ledger = {}
    info = dict(schema='kkt_inplace_rusage_capture_v1', validation='running', revision=REVISION,
                build_record=str(build_path), build_record_sha256=sha(build_path), source_sha256=inventory(),
                declaration=declared, host_context_sha256={str(p): sha(p) for p in context_paths},
                started_monotonic_ns=start, captures=[], bound_sha256=bound)
    native.base.write(out/'capture.json', info)
    try:
        for index, item in enumerate(schedule(parser)):
            native.base.recheck(bound); checked = time.monotonic_ns(); seconds = remaining(start, checked)
            native.base.run_owned(command(build_record, item), out, f'{index:03d}-{item["policy"]}', timeout=seconds, rss_cap=RSS)
            saved, rows, receipt = read_child(context, out, index, item, build_record, expected, seconds)
            require(checked <= receipt['started_monotonic_ns'], 'budget check after launch')
            previous = larger.c.serial(receipt, previous, time.monotonic_ns()); fixture_pair(ledger, item, rows)
            saved['budget_checked_monotonic_ns'] = checked; info['captures'].append(saved)
            native.base.write(out/'progress.json', dict(completed=len(info['captures']), total=48))
            print(f'Fresh-composed / in-place paired V6 diagnostic: {len(info["captures"])}/48', flush=True)
        require(len(info['captures']) == 48 and len(ledger) == 24, 'incomplete paired matrix')
        native.base.recheck(bound); require(not native.base._launch_blocked, 'unknown owned exit')
        info['validation'] = 'pass'
    except BaseException as error:
        info.update(validation='failed', error=repr(error)); raise
    finally:
        finish(info, start, time.monotonic_ns(), native.base._launch_blocked)
        native.base.write(out/'capture.json', info)
    require(info['validation'] == 'pass', 'diagnostic failed at finalization')


def load(path):
    info, digest = read(path)
    require(info.get('schema') == 'kkt_inplace_rusage_capture_v1' and info.get('validation') == 'pass'
            and 'error' not in info and info.get('owned_groups_empty') is True
            and info.get('native_process_may_still_be_running') is False, 'incomplete paired diagnostic')
    context, build_record = check_build(canonical(info['build_record']))
    native, larger, parser, bound = [context[k] for k in ('native', 'larger', 'parser', 'bound')]
    require(info['build_record_sha256'] == sha(info['build_record']) and info.get('revision') == REVISION
            and exact(info.get('source_sha256'), inventory()), 'capture/build/source drift')
    declared, dh = read(path.parent/'declaration.json'); native.add(bound, path.parent/'declaration.json', dh)
    require(exact(info.get('declaration'), declaration(parser)) and exact(declared, info['declaration']), 'declaration differs')
    require(type(info.get('host_context_sha256')) is dict, 'context schema')
    for p, h in info['host_context_sha256'].items(): canonical(p); native.add(bound, p, h)
    start, end = info['started_monotonic_ns'], info['finished_monotonic_ns']
    require(parser.uint(start) and parser.uint(end) and start <= end <= start+CAMPAIGN_SECONDS*10**9
            and type(info['duration_s']) in (int, float) and info['duration_s'] == (end-start)/1e9, 'campaign interval')
    require(type(info.get('captures')) is list and len(info['captures']) == 48, 'complete 48-child matrix required')
    expected = native.base.historical_inputs(); previous = start; result = []; ledger = {}
    for index, (item, saved) in enumerate(zip(schedule(parser), info['captures'])):
        checked = saved['budget_checked_monotonic_ns']
        require(parser.uint(checked) and previous <= checked, 'budget check order')
        seconds = remaining(start, checked)
        actual, rows, receipt = read_child(context, path.parent, index, item, build_record, expected, seconds)
        actual['budget_checked_monotonic_ns'] = checked
        require(exact(actual, saved) and checked <= receipt['started_monotonic_ns'], 'policy/binary/child metadata differs')
        previous = larger.c.serial(receipt, previous, end); fixture_pair(ledger, item, rows)
        # Outer identity is separate from each original unmodified row.
        result.extend(dict(policy=item['policy'], case_index=item['case_index'], order=item['order'], row=row) for row in rows)
    require(len(result) == 144 and len(ledger) == 24, 'complete call/input matrix required')
    join_record(native, info, bound); native.add(bound, path, digest); native.base.recheck(bound)
    return info, result, bound, parser


def main():
    cli = argparse.ArgumentParser(); sub = cli.add_subparsers(dest='action', required=True)
    b = sub.add_parser('build'); b.add_argument('output', type=Path); b.add_argument('--released', action='store_true')
    q = sub.add_parser('check-build'); q.add_argument('build', type=Path)
    c = sub.add_parser('capture'); c.add_argument('output', type=Path); c.add_argument('--build', type=Path, required=True)
    c.add_argument('--host-context', type=Path, action='append', default=[]); c.add_argument('--released', action='store_true')
    v = sub.add_parser('check'); v.add_argument('capture', type=Path)
    args = cli.parse_args()
    prior = signal.signal(signal.SIGTERM, lambda *unused: (_ for _ in ()).throw(KeyboardInterrupt('paired counter controller terminated')))
    try:
        if args.action in ('build', 'capture'): require(args.released, 'explicit root serial release required')
        if args.action == 'build': build(canonical(args.output))
        elif args.action == 'check-build': check_build(canonical(args.build)); print('paired build: pass')
        elif args.action == 'capture': capture(canonical(args.output), canonical(args.build), [canonical(p) for p in args.host_context])
        else:
            _, rows, _, _ = load(canonical(args.capture)); print(f'paired counter capture: pass ({len(rows)} calls)')
    finally: signal.signal(signal.SIGTERM, prior)


if __name__ == '__main__': main()
