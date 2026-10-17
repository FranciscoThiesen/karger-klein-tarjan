#!/usr/bin/env python3
"""Small main-only V6 diagnostic; execution remains root-owned and serial."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import signal
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
REVISION = '031062b944b6d060b7549f2d1a0925c8343e5d20'
PINS_SHA = 'd0c7a216ed83941eee7a22c1e68401feb0205438f412bd6b19acfb37a2922489'
CHILD_SECONDS, CAMPAIGN_SECONDS, RSS = 300, 7200, 12*1024**3
ARCH = ['/usr/bin/arch', '-arm64']
SOURCE_NAMES = ('run.py', 'parse.py', 'test_parse.py', 'diagnostic.cpp', 'rusage_observer.hpp',
                'before/diagnostic.cpp', 'diagnostic.patch', 'README.md', 'PINS.json')


def require(ok, why):
    if not ok: raise RuntimeError(why)


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value


def canonical(path): return Path(path).resolve()


def inventory(): return {str(HERE/p): sha(HERE/p) for p in SOURCE_NAMES}


def frozen():
    require(sha(HERE/'PINS.json') == PINS_SHA, 'frozen dependency pins drift')
    pins = json.loads((HERE/'PINS.json').read_text())
    require(pins['revision'] == REVISION, 'revision drift')
    for path, digest in pins['sha256'].items(): require(sha(path) == digest, 'frozen input drift: '+path)
    larger = module(ROOT/'benchmark/larger_prefix/run.py', 'rusage_frozen_larger')
    # Existing completed evidence joins all source flags/objects, release, six gates
    # and full-work fixtures. It launches nothing. No frozen runner is modified.
    native, parent, _, bound = larger.frozen()
    parser = module(HERE/'parse.py', 'rusage_parser')
    capability = parser.strict(Path(pins['capability_stdout']).read_text())
    cap_receipt = parser.strict(Path(pins['capability_receipt']).read_text())
    require(capability['schema'] == 'kkt_rusage_capability_v1'
            and capability['capability_checks_pass'] is True
            and len(capability['rows']) == 76
            and type(cap_receipt['exit_code']) is int and cap_receipt['exit_code'] == 0
            and cap_receipt['stdout_sha256'] == sha(pins['capability_stdout']), 'capability evidence differs')
    require((HERE/'before/diagnostic.cpp').read_bytes() ==
            (ROOT/'benchmark/scaling_investigation/diagnostic.cpp').read_bytes(), 'original main changed')
    before = (HERE/'before/diagnostic.cpp').read_text(); after = (HERE/'diagnostic.cpp').read_text()
    start = '            const auto utc_start='
    end = '            const auto cpu=ns(CLOCK_PROCESS_CPUTIME_ID)-cpu_start,utc_end=ns(CLOCK_REALTIME);\n'
    require(before.count(start) == after.count(start) == before.count(end) == after.count(end) == 1,
            'timed block delimiters differ')
    def block(text): return text[text.index(start):text.index(end)+len(end)]
    require(block(before) == block(after), 'original clock/lambda block changed')
    for path, digest in {**pins['sha256'], **inventory()}.items(): native.add(bound, path, digest)
    native.base.recheck(bound)
    return larger, native, parent, parser, bound


def recipes(larger, parent, out):
    result = list(larger.tool_recipes(out))
    selected = [(objects, commands) for kind, objects, commands in larger.recipes(parent, out) if kind == 'reference']
    require(len(selected) == 1 and len(selected[0][0]) == 8, 'eight selected plain objects required')
    objects, commands = selected[0]
    original_main = str(larger.HERE/'diagnostic.cpp')
    for path, argv, seconds, rss in commands:
        result.append((path, [str(HERE/'diagnostic.cpp') if a == original_main else a for a in argv], seconds, rss))
    require(len(result) == 6, 'two tool checks plus main compile/link/profile required')
    return objects, result


def artifacts(out, objects):
    return dict(binary=str(out/'reference/diagnostic'), main_object=str(out/'reference/diagnostic.o'),
                reused_objects={str(p): sha(p) for p in objects},
                binary_sha256=sha(out/'reference/diagnostic'), main_object_sha256=sha(out/'reference/diagnostic.o'))


def build(out):
    larger, native, parent, _, bound = frozen(); out.mkdir(parents=True, exist_ok=False)
    objects, commands = recipes(larger, parent, out)
    info = dict(schema='kkt_prefix_rusage_build_v1', validation='running', revision=REVISION,
                source_sha256=inventory(), commands=[], bound_sha256=bound)
    native.base.write(out/'build.json', info)
    try:
        previous = 0
        for path, argv, seconds, rss in commands:
            native.base.recheck(bound)
            native.base.run_owned(argv, path.parent, path.stem, timeout=seconds, rss_cap=rss)
            receipt = larger.check_receipt(native, path, argv, bound, seconds, rss)
            previous = larger.c.serial(receipt, previous, time.monotonic_ns())
            info['commands'].append(receipt)
            require(path.with_suffix('.stderr').read_bytes() == b'', 'build/profile diagnostics')
        larger.toolchain_matches(parent, out); larger.inspect_profile(out/'reference')
        info['artifacts'] = artifacts(out, objects)
        for path in (out/'reference/diagnostic', out/'reference/diagnostic.o'): native.add(bound, path)
        native.base.recheck(bound); require(not native.base._launch_blocked, 'unknown owned exit')
        info['validation'] = 'pass'
    except BaseException as error:
        info.update(validation='failed', error=repr(error)); raise
    finally:
        blocked = native.base._launch_blocked
        info.update(native_process_may_still_be_running=blocked, owned_groups_empty=not blocked)
        if blocked and info['validation'] == 'pass': info.update(validation='failed', error='late unknown owned exit')
        native.base.write(out/'build.json', info)
        if blocked: raise RuntimeError('owned exit is unknown')


def check_build(path):
    larger, native, parent, parser, bound = frozen(); info, digest = native.read(path)
    require(info.get('schema') == 'kkt_prefix_rusage_build_v1' and info.get('validation') == 'pass'
            and 'error' not in info and info.get('owned_groups_empty') is True
            and info.get('native_process_may_still_be_running') is False
            and info.get('revision') == REVISION and info.get('source_sha256') == inventory(), 'invalid build')
    objects, commands = recipes(larger, parent, path.parent)
    require(type(info['commands']) is list and len(info['commands']) == len(commands), 'build schedule')
    previous = 0
    for saved, (receipt_path, argv, seconds, rss) in zip(info['commands'], commands):
        receipt = larger.check_receipt(native, receipt_path, argv, bound, seconds, rss)
        require(larger.c.exact(saved, receipt), 'stored build receipt differs')
        previous = larger.c.serial(receipt, previous, 2**64-1)
        require(receipt_path.with_suffix('.stderr').read_bytes() == b'', 'build/profile diagnostics')
    larger.toolchain_matches(parent, path.parent); larger.inspect_profile(path.parent/'reference')
    require(larger.c.exact(info['artifacts'], artifacts(path.parent, objects)), 'object/binary drift')
    for key in ('binary', 'main_object'): native.add(bound, info['artifacts'][key], info['artifacts'][key+'_sha256'])
    require(all(info['bound_sha256'].get(p) == h for p, h in bound.items()), 'build omits proof')
    for p, h in info['bound_sha256'].items(): native.add(bound, p, h)
    native.add(bound, path, digest); native.base.recheck(bound)
    return larger, native, info, parser, bound


def declaration(parser):
    return dict(cases=parser.cases(), children=24, rows=72, warmups=1, repetitions=2,
                child_seconds=CHILD_SECONDS, campaign_seconds=CAMPAIGN_SECONDS, rss_bytes=RSS,
                policy='prefix', assertions='enabled', production_profile='reference',
                counter_flavor=6, counter_scope='task/all-thread counted execution levels',
                interval='V6 snapshots outside unchanged original clock/lambda block',
                classification='diagnostic_only_host_quietness_not_established',
                order='G1 ascending, G2 descending; family order fixed', rows_removed=0, rows_adjusted=0)


def command(build_record, case):
    return ARCH+[build_record['artifacts']['binary'], case['family'], str(case['n']),
                 str(case['graph_seed']), '3001', '2']


def read_child(larger, native, parser, out, index, case, build_record, expected, bound, seconds):
    label = f'{index:03d}-rusage'; path = out/(label+'.json')
    receipt = larger.check_receipt(native, path, command(build_record, case), bound, seconds, RSS)
    require(path.with_suffix('.stderr').read_bytes() == b'', 'counter/solver diagnostics')
    raw = path.with_suffix('.stdout'); digest = sha(raw)
    key = tuple(case[k] for k in ('family', 'n', 'graph_seed', 'sampling_seed'))
    rows = parser.rows(raw.read_text(), case, native.base, native.base.work_fields(), expected[key])
    parser.require_owned(rows, receipt['pgid'])
    require(digest == sha(raw) == receipt['stdout_sha256'], 'raw output changed')
    saved = dict(index=index, case=case, label=label, receipt=str(path), stdout=str(raw),
                 stdout_sha256=digest, rows=3, deadline_seconds=seconds)
    return saved, rows, receipt


def remaining(start, now):
    require(now >= start, 'monotonic clock reversed')
    left = CAMPAIGN_SECONDS-(now-start)/1e9
    require(left > 0, 'campaign deadline')
    return min(CHILD_SECONDS, left)


def finish(info, start, end, blocked):
    info.update(finished_monotonic_ns=end, duration_s=(end-start)/1e9,
                owned_groups_empty=not blocked, native_process_may_still_be_running=blocked)
    if info['validation'] == 'pass' and (blocked or not start <= end <= start+CAMPAIGN_SECONDS*10**9):
        info.update(validation='failed', error='late campaign deadline or unknown owned exit')


def capture(out, build_path, context):
    larger, native, build_record, parser, bound = check_build(build_path)
    expected = native.base.historical_inputs()
    for p in context: native.add(bound, p)
    out.mkdir(parents=True, exist_ok=False); declared = declaration(parser)
    native.base.write(out/'declaration.json', declared); native.add(bound, out/'declaration.json')
    start = time.monotonic_ns(); previous = start
    info = dict(schema='kkt_prefix_rusage_capture_v1', validation='running', revision=REVISION,
                build_record=str(build_path), build_record_sha256=sha(build_path), source_sha256=inventory(),
                declaration=declared, host_context_sha256={str(p): sha(p) for p in context},
                started_monotonic_ns=start, captures=[], bound_sha256=bound)
    native.base.write(out/'capture.json', info)
    try:
        for index, case in enumerate(parser.cases()):
            native.base.recheck(bound); checked = time.monotonic_ns(); seconds = remaining(start, checked)
            native.base.run_owned(command(build_record, case), out, f'{index:03d}-rusage', timeout=seconds, rss_cap=RSS)
            saved, _, receipt = read_child(larger, native, parser, out, index, case, build_record, expected, bound, seconds)
            require(checked <= receipt['started_monotonic_ns'], 'budget check after launch')
            previous = larger.c.serial(receipt, previous, time.monotonic_ns())
            saved['budget_checked_monotonic_ns'] = checked; info['captures'].append(saved)
            native.base.write(out/'progress.json', dict(completed=len(info['captures']), total=24))
            print(f'Prefix V6 diagnostic: {len(info["captures"])}/24', flush=True)
        require(len(info['captures']) == 24, 'incomplete diagnostic')
        native.base.recheck(bound); require(not native.base._launch_blocked, 'unknown owned exit')
        info['validation'] = 'pass'
    except BaseException as error:
        info.update(validation='failed', error=repr(error)); raise
    finally:
        finish(info, start, time.monotonic_ns(), native.base._launch_blocked)
        native.base.write(out/'capture.json', info)
        if info['validation'] != 'pass': print('Diagnostic failed; raw evidence retained.', file=sys.stderr)
    require(info['validation'] == 'pass', 'diagnostic failed at finalization')


def load(path):
    # Pin and initialize the inherited readers before reading untrusted artifacts.
    _, native, _, parser, _ = frozen(); info, digest = native.read(path)
    require(info.get('schema') == 'kkt_prefix_rusage_capture_v1' and info.get('validation') == 'pass'
            and 'error' not in info and info.get('owned_groups_empty') is True
            and info.get('native_process_may_still_be_running') is False, 'incomplete diagnostic')
    larger, native, build_record, parser, bound = check_build(canonical(info['build_record']))
    require(info['build_record'] == str(canonical(info['build_record']))
            and info['build_record_sha256'] == sha(info['build_record']) and info['revision'] == REVISION
            and info['source_sha256'] == inventory(), 'capture/build/source identity')
    declared, dh = native.read(path.parent/'declaration.json'); native.add(bound, path.parent/'declaration.json', dh)
    require(larger.c.exact(info['declaration'], declaration(parser)) and larger.c.exact(declared, info['declaration']), 'declaration differs')
    require(type(info['host_context_sha256']) is dict, 'host context schema')
    for p, h in info['host_context_sha256'].items():
        require(str(canonical(p)) == p, 'noncanonical context path'); native.add(bound, p, h)
    start, end = info['started_monotonic_ns'], info['finished_monotonic_ns']
    require(parser.uint(start) and parser.uint(end) and start <= end <= start+CAMPAIGN_SECONDS*10**9
            and type(info['duration_s']) in (int, float) and info['duration_s'] == (end-start)/1e9, 'campaign interval')
    require(type(info['captures']) is list and len(info['captures']) == 24, 'complete 24-child matrix required')
    expected = native.base.historical_inputs(); previous = start; all_rows = []
    for index, (case, saved) in enumerate(zip(parser.cases(), info['captures'])):
        checked = saved['budget_checked_monotonic_ns']
        require(parser.uint(checked) and previous <= checked, 'budget check order')
        seconds = remaining(start, checked)
        item, values, receipt = read_child(larger, native, parser, path.parent, index, case, build_record, expected, bound, seconds)
        item['budget_checked_monotonic_ns'] = checked
        require(larger.c.exact(item, saved) and checked <= receipt['started_monotonic_ns'], 'child metadata/order differs')
        previous = larger.c.serial(receipt, previous, end); all_rows.extend(values)
    require(len(all_rows) == 72, 'complete call matrix required')
    require(all(info['bound_sha256'].get(p) == h for p, h in bound.items()), 'capture omits proof')
    for p, h in info['bound_sha256'].items(): native.add(bound, p, h)
    native.add(bound, path, digest); native.base.recheck(bound)
    return info, all_rows, bound, parser


def main():
    cli = argparse.ArgumentParser(); sub = cli.add_subparsers(dest='action', required=True)
    b = sub.add_parser('build'); b.add_argument('output', type=Path); b.add_argument('--released', action='store_true')
    v = sub.add_parser('check-build'); v.add_argument('build', type=Path)
    c = sub.add_parser('capture'); c.add_argument('output', type=Path); c.add_argument('--build', type=Path, required=True)
    c.add_argument('--host-context', type=Path, action='append', default=[]); c.add_argument('--released', action='store_true')
    q = sub.add_parser('check'); q.add_argument('capture', type=Path)
    args = cli.parse_args()
    prior = signal.signal(signal.SIGTERM, lambda *unused: (_ for _ in ()).throw(KeyboardInterrupt('rusage controller terminated')))
    try:
        if args.action in ('build', 'capture'): require(args.released, 'root serial release required')
        if args.action == 'build': build(canonical(args.output))
        elif args.action == 'check-build': check_build(canonical(args.build)); print('build: pass')
        elif args.action == 'capture': capture(canonical(args.output), canonical(args.build), [canonical(p) for p in args.host_context])
        else:
            _, rows, _, _ = load(canonical(args.capture)); print(f'capture: pass ({len(rows)} calls)')
    finally: signal.signal(signal.SIGTERM, prior)


if __name__ == '__main__': main()
