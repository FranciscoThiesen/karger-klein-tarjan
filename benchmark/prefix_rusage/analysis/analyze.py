#!/usr/bin/env python3
"""Independent exact arithmetic over a completed, separately strict-checked V6 capture."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path

REVISION = '031062b944b6d060b7549f2d1a0925c8343e5d20'
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (1024, 16384, 262144, 1048576)
COUNTERS = ('instructions', 'cycles', 'pinstructions', 'pcycles',
            'user_time_mach', 'system_time_mach', 'user_ptime_mach', 'system_ptime_mach')
IDENTITY = ('family', 'n', 'm', 'graph_seed', 'sampling_seed',
            'input_fingerprint', 'topology_fingerprint')
METRICS = ('instructions_per_N', 'cycles_per_N', 'cycles_per_instruction',
           'p_instruction_share', 'p_cycle_share', 'p_time_share',
           'user_tick_share', 'kernel_tick_share', 'kernel_over_user_ticks',
           'cpu_over_wall', 'wall_ns_per_N', 'cpu_ns_per_N')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def uint(x):
    return type(x) is int and 0 <= x < 2**64


def strict(text):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('nonfinite JSON value: ' + value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)


def equal(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Inputs:
    def __init__(self):
        self.bound = {}

    def read(self, path, expected=None):
        path = Path(path).resolve()
        data = path.read_bytes()
        digest = sha(data)
        require(expected is None or digest == expected, 'input hash differs: ' + str(path))
        require(str(path) not in self.bound or self.bound[str(path)] == digest,
                'input changed during analysis: ' + str(path))
        self.bound[str(path)] = digest
        return data

    def json(self, path, expected=None):
        return strict(self.read(path, expected).decode())

    def recheck(self):
        for path, digest in self.bound.items():
            require(sha(Path(path).read_bytes()) == digest, 'input drift: ' + path)


def cases():
    return [dict(family=f, n=n, graph_seed=g, sampling_seed=3001)
            for i, g in enumerate(SEEDS)
            for n in (SIZES if i == 0 else tuple(reversed(SIZES))) for f in FAMILIES]


def ratio(a, b):
    return Q(a) / Q(b) if b else None


def median(values):
    if any(v is None for v in values):
        return None
    ordered = sorted(map(Q, values))
    require(len(ordered) == 2, 'exactly two measured calls required')
    return (ordered[0] + ordered[1]) / 2


def metrics(d, N, calls=1):
    i, c = d['instructions'], d['cycles']
    u, k = d['user_time_mach'], d['system_time_mach']
    result = dict(instructions_per_N=Q(i, calls*N), cycles_per_N=Q(c, calls*N),
                  cycles_per_instruction=Q(c, i),
                  p_instruction_share=ratio(d['pinstructions'], i),
                  p_cycle_share=ratio(d['pcycles'], c),
                  p_time_share=ratio(d['user_ptime_mach']+d['system_ptime_mach'], u+k),
                  user_tick_share=ratio(u, u+k), kernel_tick_share=ratio(k, u+k),
                  kernel_over_user_ticks=ratio(k, u), cpu_over_wall=ratio(d['cpu_ns'], d['wall_ns']),
                  wall_ns_per_N=Q(d['wall_ns'], calls*N), cpu_ns_per_N=Q(d['cpu_ns'], calls*N))
    require(result['cycles_per_N'] == result['instructions_per_N'] * result['cycles_per_instruction'],
            'coherent exact factor identity')
    return result


def put_ratios(row, values, prefix=''):
    for name, value in values.items():
        row[prefix+name+'_exact'] = str(value) if value is not None else None
        row[prefix+name+'_decimal'] = float(value) if value is not None else None


def call_record(raw, case, index, repetition, receipt, previous):
    require(raw['schema'] == 'kkt_scaling_diagnostic_v1' and raw['validation'] == 'pass', 'raw status')
    require(equal({k: raw[k] for k in case}, case), 'raw input identity')
    require(all(uint(raw[k]) for k in ('n', 'm', 'graph_seed', 'sampling_seed',
                                      'input_fingerprint', 'topology_fingerprint', 'wall_ns', 'cpu_ns')),
            'raw integer domain')
    require(type(raw['repetition']) is int and raw['repetition'] == repetition
            and raw['warmup'] is (repetition == 0) and raw['wall_ns'] > 0 and raw['cpu_ns'] > 0,
            'raw call index/clocks')
    obs = raw['rusage']
    require(obs['schema'] == 'kkt_prefix_rusage_observation_v1' and obs['validation'] == 'pass'
            and type(obs['flavor']) is int and obs['flavor'] == 6
            and type(obs['pid']) is int and obs['pid'] > 1 and obs['pid'] == receipt['pgid'], 'V6 identity')
    require(type(obs['timebase_result']) is int and obs['timebase_result'] == 0
            and all(type(obs[k]) is int and 0 < obs[k] < 2**32
                    for k in ('timebase_numer', 'timebase_denom')), 'timebase')
    before, after = obs['before'], obs['after']
    for value in (before, after):
        require(type(value['result']) is int and value['result'] == 0
                and type(value['errno']) is int and value['errno'] == 0
                and value['clock_ok'] is True, 'counter API result')
        require(all(uint(value[k]) for k in COUNTERS+('before_ns', 'after_ns', 'proc_start_abstime',
                                                    'proc_exit_abstime')), 'counter integer domain')
        require(0 < value['before_ns'] <= value['after_ns'] and value['proc_start_abstime'] > 0
                and value['proc_exit_abstime'] == 0, 'snapshot time/process')
        require(type(value['uuid_hex']) is str and len(value['uuid_hex']) == 32
                and all(c in '0123456789abcdef' for c in value['uuid_hex']), 'UUID')
        require(all(value[p] <= value[t] for p, t in (
            ('pinstructions', 'instructions'), ('pcycles', 'cycles'),
            ('user_ptime_mach', 'user_time_mach'), ('system_ptime_mach', 'system_time_mach'))), 'P total')
    require(all(before[k] == after[k] for k in ('proc_start_abstime', 'uuid_hex'))
            and before['after_ns'] <= after['before_ns'], 'snapshot identity/order')
    if previous is not None:
        require(all(obs[k] == previous[k] for k in ('pid', 'timebase_numer', 'timebase_denom'))
                and all(before[k] == previous['after'][k] for k in ('proc_start_abstime', 'uuid_hex'))
                and previous['after']['after_ns'] <= before['before_ns']
                and all(previous['after'][k] <= before[k] for k in COUNTERS), 'cross-call identity/order')
    d = {k: after[k]-before[k] for k in COUNTERS}
    require(all(v >= 0 for v in d.values()) and d['instructions'] > 0 and d['cycles'] > 0, 'counter deltas')
    require(all(d[p] <= d[t] for p, t in (
        ('pinstructions', 'instructions'), ('pcycles', 'cycles'),
        ('user_ptime_mach', 'user_time_mach'), ('system_ptime_mach', 'system_time_mach'))), 'P deltas')
    d.update(wall_ns=raw['wall_ns'], cpu_ns=raw['cpu_ns'])
    N = raw['n'] + raw['m']
    row = dict(case_index=index, **{k: raw[k] for k in IDENTITY}, N=N, repetition=repetition,
               warmup=raw['warmup'], pid=obs['pid'], uuid_hex=before['uuid_hex'],
               proc_start_abstime=before['proc_start_abstime'], timebase_numer=obs['timebase_numer'],
               timebase_denom=obs['timebase_denom'], **d,
               before_read_wall_ns=before['after_ns']-before['before_ns'],
               after_read_wall_ns=after['after_ns']-after['before_ns'],
               counter_envelope_min_wall_ns=after['before_ns']-before['after_ns'],
               counter_envelope_max_wall_ns=after['after_ns']-before['before_ns'])
    scale = Q(obs['timebase_numer'], obs['timebase_denom'])
    put_ratios(row, {k.replace('_mach', '_ns'): d[k]*scale for k in COUNTERS if k.endswith('_mach')})
    put_ratios(row, metrics(d, N))
    row['factor_identity_exact'] = True
    return row


def aggregate(call_rows):
    require(len(call_rows) == 3 and [r['repetition'] for r in call_rows] == [0, 1, 2], 'case call count')
    measured = call_rows[1:]
    first = measured[0]
    require(all(equal({k: r[k] for k in IDENTITY}, {k: first[k] for k in IDENTITY}) for r in call_rows),
            'input changes within case')
    result = {k: first[k] for k in ('case_index',)+IDENTITY+('N', 'pid')}
    result.update(measured_calls=2, excluded_warmup_calls=1,
                  seed_size_order='ascending' if first['graph_seed'] == SEEDS[0] else 'descending')
    summed = {k: sum(r[k] for r in measured) for k in COUNTERS+('wall_ns', 'cpu_ns')}
    result.update({'sum_'+k: v for k, v in summed.items()})
    coherent = metrics(summed, first['N'], calls=2)
    put_ratios(result, coherent, 'coherent_')
    put_ratios(result, {k: median([Q(r[k+'_exact']) if r[k+'_exact'] is not None else None
                                 for r in measured]) for k in METRICS}, 'median_call_')
    # With two calls median(raw total)=mean(raw total), but median(C/I) still
    # need not equal sum(C)/sum(I). Export both, never multiply separate medians.
    for k in ('instructions', 'cycles', 'wall_ns', 'cpu_ns'):
        a, b = measured[0][k], measured[1][k]
        put_ratios(result, {k: Q(a+b, 2)}, 'median_')
        result[k+'_repeat_1'] = a
        result[k+'_repeat_2'] = b
        result[k+'_repeat_delta'] = b-a
        result[k+'_repeat_range'] = abs(b-a)
        put_ratios(result, {k+'_repeat_max_over_min': Q(max(a,b), min(a,b)),
                            k+'_repeat_range_over_mean': Q(2*abs(b-a), a+b)})
    result['factor_identity_scope'] = 'coherent totals over two measured calls; excludes warmup'
    return result


def changes(case_rows, endpoints):
    lookup = {(r['family'], r['graph_seed'], r['n']): r for r in case_rows}
    require(len(case_rows) == len(lookup) == 24 and set(lookup) ==
            {(f, g, n) for f in FAMILIES for g in SEEDS for n in SIZES}, 'complete comparison matrix')
    ranges = ((1024, 1048576), (16384, 1048576)) if endpoints else tuple(zip(SIZES, SIZES[1:]))
    result = []
    for f in FAMILIES:
        for g in SEEDS:
            for lo, hi in ranges:
                a, b = lookup[f,g,lo], lookup[f,g,hi]
                row = dict(family=f, graph_seed=g, sampling_seed=3001, n_lo=lo, n_hi=hi,
                           N_lo=a['N'], N_hi=b['N'], seed_size_order=a['seed_size_order'])
                for name in ('input_fingerprint', 'topology_fingerprint'):
                    row[name+'_lo'], row[name+'_hi'] = a[name], b[name]
                growth = {}
                for kind in ('coherent_', 'median_call_'):
                    for metric in METRICS:
                        key = kind+metric
                        x, y = a[key+'_exact'], b[key+'_exact']
                        x, y = Q(x) if x is not None else None, Q(y) if y is not None else None
                        value = ratio(y, x) if x is not None and y is not None else None
                        growth[key] = value
                        put_ratios(row, {key+'_growth': value,
                                         key+'_difference': y-x if x is not None and y is not None else None})
                require(growth['coherent_cycles_per_N'] == growth['coherent_instructions_per_N'] *
                        growth['coherent_cycles_per_instruction'], 'exact coherent growth identity')
                row['factor_identity_scope'] = 'coherent growth only; separately medianed ratios are descriptive'
                result.append(row)
    return result


def analyze(capture_path, inputs):
    capture_path = Path(capture_path).resolve()
    info = inputs.json(capture_path)
    require(info['schema'] == 'kkt_prefix_rusage_capture_v1' and info['validation'] == 'pass'
            and 'error' not in info and info['owned_groups_empty'] is True
            and info['native_process_may_still_be_running'] is False and info['revision'] == REVISION,
            'completed selected-prefix capture required')
    require(type(info['captures']) is list and len(info['captures']) == 24, 'complete capture required')
    declared = inputs.json(capture_path.parent/'declaration.json')
    require(equal(declared, info['declaration']) and equal(declared['cases'], cases())
            and declared['rows'] == 72 and declared['repetitions'] == 2 and declared['warmups'] == 1
            and declared['policy'] == 'prefix' and declared['counter_flavor'] == 6,
            'fixed matrix/declaration differs')
    build = inputs.json(info['build_record'], info['build_record_sha256'])
    require(build['schema'] == 'kkt_prefix_rusage_build_v1' and build['validation'] == 'pass'
            and 'error' not in build and build['revision'] == REVISION
            and equal(build['source_sha256'], info['source_sha256']), 'build/source metadata join')
    # This is a bounded arithmetic audit. Root's preceding run.py check remains
    # the source/object/library/ownership replay; do not reread its large object graph.
    all_calls, all_cases = [], []
    for index, (case, item) in enumerate(zip(cases(), info['captures'])):
        label = f'{index:03d}-rusage'
        require(type(item['index']) is int and item['index'] == index and equal(item['case'], case)
                and item['label'] == label and type(item['rows']) is int and item['rows'] == 3,
                'capture case join')
        receipt_path = capture_path.parent/(label+'.json')
        stdout_path = capture_path.parent/(label+'.stdout')
        require(item['receipt'] == str(receipt_path) and item['stdout'] == str(stdout_path), 'raw path join')
        receipt = inputs.json(receipt_path, info['bound_sha256'][str(receipt_path)])
        require(type(receipt['exit_code']) is int and receipt['exit_code'] == 0
                and type(receipt['pgid']) is int and receipt['pgid'] > 1
                and 'error' not in receipt and 'cleanup_error' not in receipt, 'child result')
        raw_bytes = inputs.read(stdout_path, item['stdout_sha256'])
        require(sha(raw_bytes) == receipt['stdout_sha256'] == info['bound_sha256'][str(stdout_path)],
                'raw output binding')
        require(inputs.read(capture_path.parent/(label+'.stderr'), receipt['stderr_sha256']) == b'', 'stderr')
        lines = raw_bytes.decode().splitlines()
        require(len(lines) == 3, 'three original calls required')
        previous, group = None, []
        for repetition, line in enumerate(lines):
            raw = strict(line)
            group.append(call_record(raw, case, index, repetition, receipt, previous))
            previous = raw['rusage']
        all_calls.extend(group)
        all_cases.append(aggregate(group))
    require(len(all_calls) == 72 and sum(r['warmup'] for r in all_calls) == 24, 'full row matrix')
    return dict(calls=all_calls, cases=all_cases, adjacent=changes(all_cases, False),
                endpoints=changes(all_cases, True))


def write_csv(path, rows):
    with path.open('x', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--capture', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    inputs = Inputs()
    for name in ('analyze.py', 'README.md'):
        inputs.read(Path(__file__).resolve().parent/name)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    status = dict(schema='kkt_prefix_rusage_arithmetic_v1', validation='running',
                  capture=str(args.capture.resolve()), input_sha256=inputs.bound,
                  scope='independent small-file arithmetic after separate strict replay; no native execution')
    try:
        tables = analyze(args.capture, inputs)
        for name, rows in tables.items():
            write_csv(output/(name+'.csv'), rows)
        inputs.recheck()
        status.update(validation='pass', table_rows={k: len(v) for k,v in tables.items()},
                      output_sha256={name+'.csv': sha((output/(name+'.csv')).read_bytes()) for name in tables},
                      warmup_rows=24, measured_rows=48, rows_removed=0, overhead_subtracted=False,
                      exact_identity='per call and coherent two-call totals only',
                      independence='two measured calls share a process; no independence or uncertainty estimate',
                      interpretation='loaded-host task counters; no complexity fit, cache/frequency attribution or timing release')
    except BaseException as error:
        status.update(validation='failed', error=repr(error))
        raise
    finally:
        with (output/'analysis.json').open('x') as f:
            json.dump(status, f, indent=2)
            f.write('\n')
    print(json.dumps({'validation': status['validation'], 'table_rows': status['table_rows']}))


if __name__ == '__main__':
    main()
