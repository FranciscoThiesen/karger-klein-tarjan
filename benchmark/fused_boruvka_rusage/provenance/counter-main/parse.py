"""Strict raw V6 pair validation and exact descriptive arithmetic; no native calls."""
from fractions import Fraction
import json
import re

FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (1024, 16384, 262144, 1048576)
COUNTERS = ('user_time_mach', 'system_time_mach', 'instructions', 'cycles',
            'user_ptime_mach', 'system_ptime_mach', 'pinstructions', 'pcycles')
SNAPSHOT_KEYS = set(COUNTERS) | {'result', 'errno', 'clock_ok', 'before_ns', 'after_ns',
                                'proc_start_abstime', 'proc_exit_abstime', 'uuid_hex'}
OBSERVATION_KEYS = {'schema', 'flavor', 'pid', 'timebase_result', 'timebase_numer',
                    'timebase_denom', 'before', 'after', 'validation'}


def require(ok, message):
    if not ok: raise ValueError(message)


def uint(value): return type(value) is int and 0 <= value < 2**64


def strict(text):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    def invalid(value): raise ValueError('nonfinite JSON value: '+value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)


def cases():
    # Preserve the screen's seed/order association; this is a diagnostic, not a new timing trial.
    return [dict(family=f, n=n, graph_seed=g, sampling_seed=3001)
            for index, g in enumerate(SEEDS)
            for n in (SIZES if index == 0 else tuple(reversed(SIZES))) for f in FAMILIES]


def snapshot(value):
    require(type(value) is dict and set(value) == SNAPSHOT_KEYS, 'snapshot schema')
    require(type(value['result']) is int and value['result'] == 0
            and type(value['errno']) is int and value['errno'] == 0
            and value['clock_ok'] is True, 'API/clock failure')
    require(all(uint(value[k]) for k in COUNTERS + ('before_ns', 'after_ns',
                'proc_start_abstime', 'proc_exit_abstime')), 'snapshot integer domain')
    require(0 < value['before_ns'] <= value['after_ns'] and value['proc_start_abstime'] > 0
            and value['proc_exit_abstime'] == 0, 'snapshot clock/process identity')
    require(type(value['uuid_hex']) is str and re.fullmatch('[0-9a-f]{32}', value['uuid_hex']), 'UUID schema')
    require(all(value[COUNTERS[i+4]] <= value[COUNTERS[i]] for i in range(4)), 'P total exceeds task total')


def delta(before, after):
    snapshot(before); snapshot(after)
    require(before['proc_start_abstime'] == after['proc_start_abstime']
            and before['uuid_hex'] == after['uuid_hex']
            and before['after_ns'] <= after['before_ns'], 'process identity/order differs')
    result = {k: after[k]-before[k] for k in COUNTERS}
    require(all(v >= 0 for v in result.values()), 'cumulative counter decreased')
    require(all(result[COUNTERS[i+4]] <= result[COUNTERS[i]] for i in range(4)), 'P delta exceeds task delta')
    return result


def observation(value, previous=None):
    require(type(value) is dict and set(value) == OBSERVATION_KEYS, 'observation schema')
    require(value['schema'] == 'kkt_prefix_rusage_observation_v1' and value['validation'] == 'pass'
            and type(value['flavor']) is int and value['flavor'] == 6
            and type(value['pid']) is int and value['pid'] > 1, 'observation identity/status')
    require(type(value['timebase_result']) is int and value['timebase_result'] == 0
            and all(type(value[k]) is int and 0 < value[k] < 2**32
                    for k in ('timebase_numer', 'timebase_denom')), 'timebase domain')
    if previous is not None:
        require(all(value[k] == previous[k] for k in ('pid', 'timebase_numer', 'timebase_denom')),
                'process/timebase changes across calls')
        delta(previous['after'], value['before'])
    result = delta(value['before'], value['after'])
    require(result['instructions'] > 0 and result['cycles'] > 0, 'substantive call lacks usable I/C')
    return result


def rows(text, case, base, fields, expected):
    values = [strict(line) for line in text.splitlines()]
    require(len(values) == 3, 'exact warmup plus two measured rows required')
    ordinary = []
    for row in values:
        require(type(row) is dict and set(row) == set(base.ROW_FIELDS) | {'rusage'}, 'raw row schema')
        ordinary.append({k: v for k, v in row.items() if k != 'rusage'})
    # The unchanged validator checks all original fields, 65 zero WORK values,
    # all 20 zero phase entries, original identities and the archived fingerprints.
    base.validate_rows(ordinary, case, 'reference', 2, fields, expected)
    previous = None
    for row in values:
        observation(row['rusage'], previous)
        previous = row['rusage']
    return values


def require_owned(values, pgid):
    require(type(pgid) is int and pgid > 1
            and all(type(row['rusage']['pid']) is int and row['rusage']['pid'] == pgid for row in values),
            'self PID differs from owned diagnostic process')


def ratio(a, b): return str(Fraction(a, b)) if b else None


def derived(row):
    value = row['rusage']; d = observation(value)
    size = row['n'] + row['m']; i, cycles = d['instructions'], d['cycles']
    require(Fraction(cycles, size) == Fraction(i, size)*Fraction(cycles, i), 'exact I/C identity')
    scale = Fraction(value['timebase_numer'], value['timebase_denom'])
    return dict(N=size, **d, instructions_per_N_exact=ratio(i, size), cycles_per_N_exact=ratio(cycles, size),
                cycles_per_instruction_exact=ratio(cycles, i), p_instruction_share_exact=ratio(d['pinstructions'], i),
                p_cycle_share_exact=ratio(d['pcycles'], cycles),
                p_time_share_exact=ratio(d['user_ptime_mach']+d['system_ptime_mach'],
                                        d['user_time_mach']+d['system_time_mach']),
                user_time_ns_exact=str(d['user_time_mach']*scale),
                system_time_ns_exact=str(d['system_time_mach']*scale),
                user_ptime_ns_exact=str(d['user_ptime_mach']*scale),
                system_ptime_ns_exact=str(d['system_ptime_mach']*scale))
