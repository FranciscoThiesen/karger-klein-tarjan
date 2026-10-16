#!/usr/bin/env python3
"""Exact descriptive work/rate decomposition of completed diagnostic phases.

Reads only selected small analysis artifacts. No runner imports, subprocesses,
native jobs, model fitting or hardware attribution. Prepared for root to run.
"""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import statistics

FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SIZES = (1024, 16384, 262144, 1048576)
GRAPHS = (19000013, 19000043)
POLICIES = ('reference', 'packed')
PHASES = tuple('api input recursion contraction minimum_scan sampling isolation '
               'forest_recovery partition tree_setup fbt lca_build queries '
               'query_gather mark_scatter path_solve median_table path_walk filtering output'.split())
COUNTERS = {'minimum_scan': 'contraction_edges', 'contraction': 'contraction_edges',
            'query_gather': 'lca_queries', 'mark_scatter': 'lca_queries'}
IDENTITY = ('family', 'n', 'graph_seed', 'sampling_seed', 'm',
            'input_fingerprint', 'topology_fingerprint', 'N')
ALL_PHASES = (*PHASES, 'outside_collector', 'total')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(folder, name, bound):
    metadata_path = folder/'analysis.json'
    metadata = json.loads(metadata_path.read_text())
    require(metadata['schema'] == 'kkt_packed_analysis_v1' and metadata['validation'] == 'pass',
            'incomplete upstream analysis')
    path = folder/name
    digest = sha(path)
    require(metadata['output_sha256'][name] == digest, 'upstream artifact changed: '+name)
    bound[str(metadata_path.resolve())] = sha(metadata_path)
    bound[str(path.resolve())] = digest
    if path.suffix == '.json':
        return json.loads(path.read_text())
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def identity(row):
    require(all(name in row for name in IDENTITY if name != 'N'), 'missing input identity')
    values = dict(row)
    for name in IDENTITY[1:]:
        require(name not in row or type(row[name]) is not bool, 'boolean input identity')
        values[name] = int(row[name]) if name in row else int(row['n'])+int(row['m'])
    require(values['family'] in FAMILIES and values['n'] in SIZES
            and values['graph_seed'] in GRAPHS and values['sampling_seed'] == 3001,
            'undeclared input')
    require(values['N'] == values['n']+values['m'] and values['m'] == values['n']*(
            16 if values['family'] == 'gnm_random' else 32), 'input dimensions')
    return tuple(values[name] for name in IDENTITY)


def number(row, name, value):
    value = Fraction(value)
    row[name] = float(value)
    row[name+'_exact'] = str(value)


def symmetric(w0, r0, w1, r1):
    """Split the interaction equally; the identity is exact, not causal."""
    w0, r0, w1, r1 = map(Fraction, (w0, r0, w1, r1))
    work = (w1-w0)*(r0+r1)/2
    rate = (r1-r0)*(w0+w1)/2
    delta = w1*r1-w0*r0
    require(work+rate == delta, 'symmetric identity failed')
    return work, rate, delta


def build_tables(raw, phase_rows, work_rows):
    expected = {(f, n, g, p) for f in FAMILIES for n in SIZES for g in GRAPHS for p in POLICIES}
    work = {}
    work_ids = defaultdict(set)
    for row in work_rows:
        ident = identity(row); key = (ident, row['counter'])
        require(key not in work and row['policies_equal'] == 'True'
                and row['all_repetitions_equal'] == 'True', 'duplicate/nonidentical work')
        work[key] = int(row['common_value'])
        require(work[key] >= 0, 'negative work')
        work_ids[ident].add(row['counter'])
    require(len(work_ids) == 24 and all(len(names) == 65 for names in work_ids.values()),
            'incomplete work matrix')
    exported = {}
    for row in phase_rows:
        key = (identity(row), row['policy'], row['phase'])
        require(key not in exported, 'duplicate exported phase')
        exported[key] = row
    groups = defaultdict(list)
    warmups = 0
    for row in raw:
        ident = identity(row); policy = row['policy']
        require((ident[0], ident[1], ident[2], policy) in expected, 'undeclared phase policy/input')
        require(type(row['warmup']) is bool and type(row['repetition']) is int,
                'warmup/repetition type')
        require(set(row['phases']) == set(PHASES), 'phase schema')
        values = [row['phases'][p]['wall_ns'] for p in PHASES]
        require(all(type(v) is int and v >= 0 for v in values)
                and type(row['wall_ns']) is int and type(row['phase_total_ns']) is int
                and sum(values) == row['phase_total_ns'] <= row['wall_ns'], 'phase additivity')
        require(row['warmup'] == (row['repetition'] == 0), 'warmup identity')
        warmups += row['warmup']
        groups[(ident, policy)].append(row)
    require(len(raw) == 192 and warmups == 48 and len(groups) == 48
            and {(i[0], i[1], i[2], p) for i, p in groups} == expected, 'complete phase matrix')
    means = {}; points = []
    for (ident, policy), rows in groups.items():
        require(len(rows) == 4 and {r['repetition'] for r in rows} == {0, 1, 2, 3},
                'phase call completeness')
        timed = [r for r in rows if not r['warmup']]
        require(ident in work_ids, 'phase/work fingerprint mismatch')
        common = dict(zip(IDENTITY, ident), policy=policy, observations=3)
        for phase in ALL_PHASES:
            ns = [r['wall_ns'] if phase == 'total' else
                  r['wall_ns']-r['phase_total_ns'] if phase == 'outside_collector' else
                  r['phases'][phase]['wall_ns'] for r in timed]
            mean = Fraction(sum(ns), 3); key = (ident, policy, phase)
            require(key in exported, 'missing exported phase')
            old = exported[key]
            require(int(old['observations']) == 3 and int(old['minimum_ns']) == min(ns)
                    and int(old['maximum_ns']) == max(ns) and int(old['median_ns']) == statistics.median(ns)
                    and math.isclose(float(old['mean_ns']), float(mean), rel_tol=2e-15, abs_tol=1e-7)
                    and math.isclose(float(old['mean_ns_per_N']), float(mean/ident[-1]), rel_tol=2e-15, abs_tol=1e-12),
                    'exported phase summary mismatch')
            means[key] = mean
            point = dict(common, phase=phase, minimum_ns=min(ns), maximum_ns=max(ns))
            number(point, 'mean_ns', mean); number(point, 'mean_ns_per_N', mean/ident[-1])
            points.append(point)
        require(sum(means[(ident, policy, p)] for p in ALL_PHASES if p != 'total')
                == means[(ident, policy, 'total')], 'mean additivity')
    require(set(exported) == set(means) and len(points) == 1056, 'phase export matrix drift')
    by_curve = {(i[0], i[2], p, i[1]): i for i, p in groups}
    decomposition = []; remaining = []; totals = []
    for family in FAMILIES:
        for graph in GRAPHS:
            for policy in POLICIES:
                for first in (1024, 16384):
                    a = by_curve[(family, graph, policy, first)]
                    b = by_curve[(family, graph, policy, 1048576)]
                    common = dict(family=family, graph_seed=graph, sampling_seed=3001, policy=policy,
                                  first_n=first, last_n=1048576, first_m=a[4], last_m=b[4],
                                  first_N=a[-1], last_N=b[-1],
                                  first_input_fingerprint=a[5], last_input_fingerprint=b[5],
                                  first_topology_fingerprint=a[6], last_topology_fingerprint=b[6])
                    total0 = means[(a, policy, 'total')]/a[-1]
                    total1 = means[(b, policy, 'total')]/b[-1]
                    total_delta = total1-total0
                    work_sum = rate_sum = other_sum = Fraction(0)
                    for phase in ALL_PHASES:
                        if phase == 'total':
                            continue
                        t0 = means[(a, policy, phase)]; t1 = means[(b, policy, phase)]
                        row = dict(common, phase=phase)
                        number(row, 'first_mean_ns_per_N', t0/a[-1])
                        number(row, 'last_mean_ns_per_N', t1/b[-1])
                        if phase in COUNTERS:
                            counter = COUNTERS[phase]
                            e0, e1 = work[(a, counter)], work[(b, counter)]
                            require(e0 > 0 and e1 > 0, 'empty decomposition denominator')
                            w0, w1 = Fraction(e0, a[-1]), Fraction(e1, b[-1])
                            r0, r1 = t0/e0, t1/e1
                            dw, dr, delta = symmetric(w0, r0, w1, r1)
                            row.update(counter=counter, first_events=e0, last_events=e1,
                                       denominator_scope='mixed contraction phase scale' if phase == 'contraction'
                                       else 'minimum-loop edge' if phase == 'minimum_scan' else 'verifier query edge')
                            for name, value in (('first_events_per_N', w0), ('last_events_per_N', w1),
                                                ('first_ns_per_event', r0), ('last_ns_per_event', r1),
                                                ('work_change_ns_per_N', dw), ('rate_change_ns_per_N', dr)):
                                number(row, name, value)
                            work_sum += dw; rate_sum += dr; decomposition.append(row)
                        else:
                            delta = t1/b[-1]-t0/a[-1]
                            other_sum += delta; remaining.append(row)
                        number(row, 'delta_ns_per_N', delta)
                        row['fraction_of_total_delta'] = float(delta/total_delta) if total_delta else None
                        row['total_delta_fraction_defined'] = bool(total_delta)
                    require(work_sum+rate_sum+other_sum == total_delta, 'complete decomposition additivity')
                    row = dict(common)
                    for name, value in (('first_total_ns_per_N', total0), ('last_total_ns_per_N', total1),
                                        ('total_delta_ns_per_N', total_delta), ('four_phase_work_ns_per_N', work_sum),
                                        ('four_phase_rate_ns_per_N', rate_sum), ('remaining_ns_per_N', other_sum)):
                        number(row, name, value)
                    for name, value in (('four_phase_work_fraction', work_sum), ('four_phase_rate_fraction', rate_sum),
                                        ('remaining_fraction', other_sum)):
                        row[name] = float(value/total_delta) if total_delta else None
                    row['total_delta_fraction_defined'] = bool(total_delta)
                    totals.append(row)
    require((len(decomposition), len(remaining), len(totals)) == (96, 408, 24), 'endpoint table dimensions')
    return {'points': points, 'decomposition': decomposition, 'remaining': remaining, 'totals': totals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    bound = {str(Path(__file__).resolve()): sha(Path(__file__))}
    tables = build_tables(checked(args.phase, 'all_raw_rows.json', bound),
                          checked(args.phase, 'phase_times.csv', bound),
                          checked(args.work, 'work.csv', bound))
    args.output.mkdir(parents=True, exist_ok=False)
    for name, rows in tables.items():
        with (args.output/(name+'.csv')).open('x', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    result = dict(schema='kkt_packed_phase_growth_decomposition_v1', validation='pass', native_execution=False,
                  input_sha256=bound, tables={name: len(rows) for name, rows in tables.items()},
                  output_sha256={name+'.csv': sha(args.output/(name+'.csv')) for name in tables},
                  arithmetic='Exact rational mean times from original integer phase sums; decimal CSV summaries cross-checked.',
                  interpretation='Symmetric descriptive identity, not causal attribution. Event-rate changes include operation mix, '
                  'memory behavior and all uncounted work in each phase. Contraction denominator is only a scale variable. '
                  'All four sizes, both policies, six family/seed curves, 1K and 16K starting points, '
                  'and every remaining phase including outside_collector are retained. Signed shares may be negative or exceed one; '
                  'zero-total-change shares are undefined. No native CPU or uninstrumented timing decomposition is claimed.')
    (args.output/'analysis.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print('PASS exact decomposition: 1056 phase points, 96 splits, 408 remaining phase deltas, 24 totals')


if __name__ == '__main__':
    main()
