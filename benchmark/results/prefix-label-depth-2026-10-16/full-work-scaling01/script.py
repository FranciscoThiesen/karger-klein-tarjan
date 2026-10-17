#!/usr/bin/env python3
"""Small independent selected-count audit; never imports experiment modules."""
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CAPTURE = Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/results/prefix-label-depth-2026-10-16/full-work01/capture.json')
REGISTRY = Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/work_metrics.hpp')
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
POLICIES = ('reference', 'prefix')
SIZES = tuple(2**k for k in range(10, 21))
FIELDS = ('kkt_edges', 'contraction_edge_visits', 'contraction_vertices',
          'kkt_edge_visits', 'verifier_queries', 'path_binary_search_steps',
          'lca_sparse_cells', 'lca_block_scan_visits', 'initialized_slots',
          'edge_materializations', 'work_proxy')
IDENTITY = ('family', 'n', 'm', 'graph_seed', 'sampling_seed',
            'input_fingerprint', 'topology_fingerprint')
RAW_KEYS = set(IDENTITY) | {'schema', 'repetition', 'warmup', 'wall_ns', 'cpu_ns',
    'utc_start_ns', 'utc_end_ns', 'phase_total_ns', 'peak_live_usable_bytes',
    'returned_live_usable_bytes', 'phases', 'work', 'work_proxy', 'validation'}
bound = {}


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(path, expected=None):
    path = path.resolve()
    data = path.read_bytes()
    value = digest(data)
    need(expected is None or value == expected, 'input hash mismatch: '+str(path))
    need(str(path) not in bound or bound[str(path)] == value, 'input drift')
    bound[str(path)] = value
    return data


def strict_json(data):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'duplicate JSON key')
            out[key] = value
        return out
    def constant(value):
        raise RuntimeError('nonfinite JSON value: '+value)
    return json.loads(data, object_pairs_hook=pairs, parse_constant=constant)


def uint(value):
    return type(value) is int and 0 <= value < 2**64


def exact(value):
    return '' if value is None else str(value)


def display(value):
    return '' if value is None else format(float(value), '.17g')


def output_csv(name, rows):
    path = HERE/name
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return digest(path.read_bytes())


def main():
    read_bytes(Path(__file__))
    info = strict_json(read_bytes(CAPTURE))
    need(info['schema'] == 'kkt_prefix_full_work_v1' and info['validation'] == 'pass'
         and 'error' not in info and info['native_process_may_still_be_running'] is False,
         'capture is not a completed pass')
    declaration_path = CAPTURE.parent/'declaration.json'
    declaration = strict_json(read_bytes(declaration_path, info['bound_sha256'][str(declaration_path)]))
    need(declaration == info['declaration'], 'declaration mismatch')
    cases = [dict(family=f, n=n, graph_seed=g, sampling_seed=3001)
             for g in SEEDS for n in (SIZES if g == SEEDS[0] else SIZES[::-1]) for f in FAMILIES]
    expected_declaration = dict(cases=cases, policies=list(POLICIES), instrumentation='work',
        warmups=1, repetitions=1, child_seconds=300, campaign_seconds=7200,
        rss_bytes=12*1024**3, children=132, rows=264, unique_graphs=66, sampling_seed=3001,
        order='G1 ascending, G2 descending; policy order alternates by case',
        timing_usable=False, rows_removed=0, rows_adjusted=0)
    need(json.dumps(declaration, sort_keys=True) == json.dumps(expected_declaration, sort_keys=True),
         'declared matrix differs')
    registry = read_bytes(REGISTRY, info['bound_sha256'][str(REGISTRY)]).decode()
    entries = re.findall(r'\{"([a-z_]+)", &kkt_work::WorkStats::([a-z_]+), (true|false)\}', registry)
    need(len(entries) == 65 and all(a == b for a, b, _ in entries)
         and len({a for a, _, _ in entries}) == 65, 'work registry schema')
    work_fields = {a for a, _, _ in entries}
    proxy_fields = [a for a, _, yes in entries if yes == 'true']
    need(set(FIELDS)-{'work_proxy'} <= work_fields, 'missing selected counter')
    expected = [(i, case, policy) for i, case in enumerate(cases)
                for policy in (POLICIES if i % 2 == 0 else POLICIES[::-1])]
    need(len(info['captures']) == len(expected) == 132, 'child matrix incomplete')
    records = {}
    raw_bytes = 0
    for item, (index, case, policy) in zip(info['captures'], expected):
        label = f'{index:03d}-{policy}'
        raw_path = CAPTURE.parent/(label+'.stdout')
        expected_item = dict(case=case, policy=policy, variant=policy+'-work', label=label,
            rows=2, stdout=str(raw_path), receipt=str(CAPTURE.parent/(label+'.json')))
        need(json.dumps(item, sort_keys=True) == json.dumps(expected_item, sort_keys=True),
             'capture child identity/order mismatch')
        data = read_bytes(raw_path, info['bound_sha256'][str(raw_path)])
        raw_bytes += len(data)
        need(data.endswith(b'\n') and len(data.splitlines()) == 2, 'two complete raw rows required')
        rows = [strict_json(line) for line in data.splitlines()]
        for repetition, row in enumerate(rows):
            need(type(row) is dict and set(row) == RAW_KEYS, 'raw schema mismatch')
            need(row['schema'] == 'kkt_scaling_diagnostic_v1' and row['validation'] == 'pass', 'raw failed')
            need(type(row['repetition']) is int and row['repetition'] == repetition
                 and row['warmup'] is (repetition == 0), 'warmup/timed identity')
            need(all(type(row[k]) is type(v) and row[k] == v for k, v in case.items()), 'raw case identity')
            need(all(uint(row[k]) for k in IDENTITY if k != 'family') and row['m'] > 0, 'raw numeric identity')
            work = row['work']
            need(type(work) is dict and set(work) == work_fields and all(uint(v) for v in work.values()),
                 '65-field work schema/domain')
            need(uint(row['work_proxy']) and row['work_proxy'] == sum(work[k] for k in proxy_fields),
                 'overlapping logical proxy disagrees with registry')
        need(all(rows[0][k] == rows[1][k] for k in (*IDENTITY, 'work', 'work_proxy')),
             'warmup/timed work or graph identity differs')
        row = rows[0]
        key = (row['family'], row['graph_seed'], policy, row['n'])
        need(key not in records, 'duplicate input/policy')
        records[key] = dict(row=row, raw=str(raw_path), raw_sha256=bound[str(raw_path)])
    need(len(records) == 132, 'incomplete points')
    for case in cases:
        a, b = [records[case['family'], case['graph_seed'], p, case['n']]['row'] for p in POLICIES]
        need(all(a[k] == b[k] for k in IDENTITY), 'policy input/fingerprint mismatch')
        V = a['work']['lca_vertices']
        for field in work_fields:
            delta = 3*V if field == 'initialized_slots' else 2*V if field == 'lca_block_scan_visits' else 0
            need(b['work'][field] == a['work'][field]+delta, 'prefix paired counter delta: '+field)
        need(b['work_proxy'] == a['work_proxy']+5*V, 'paired proxy delta')

    points, endpoints, series = [], [], {}
    for family in FAMILIES:
        for seed in SEEDS:
            for policy in POLICIES:
                for field in FIELDS:
                    values = {}
                    for n in SIZES:
                        source = records[family, seed, policy, n]
                        row = source['row']; N = n+row['m']
                        count = row['work_proxy'] if field == 'work_proxy' else row['work'][field]
                        value = Fraction(count, N); values[n] = value
                        points.append(dict(family=family, graph_seed=seed, sampling_seed=3001,
                            policy=policy, field=field, n=n, m=row['m'], N=N, count=count,
                            count_per_N_exact=exact(value), count_per_N=display(value),
                            input_fingerprint=row['input_fingerprint'], topology_fingerprint=row['topology_fingerprint'],
                            matched_calls=2, raw=source['raw'], raw_sha256=source['raw_sha256']))
                    series[family, seed, policy, field] = values
                    for low in (1024, 16384):
                        sizes = [n for n in SIZES if n >= low]
                        lo, hi = values[low], values[SIZES[-1]]
                        ratio = hi/lo if lo else None
                        comparisons = [values[b]-values[a] for a, b in zip(sizes, sizes[1:])]
                        endpoints.append(dict(family=family, graph_seed=seed, sampling_seed=3001,
                            policy=policy, field=field, low_n=low, high_n=SIZES[-1],
                            low_per_N_exact=exact(lo), high_per_N_exact=exact(hi),
                            normalized_endpoint_ratio_exact=exact(ratio), normalized_endpoint_ratio=display(ratio),
                            endpoint_direction='rise' if hi > lo else 'fall' if hi < lo else 'equal',
                            adjacent_rises=sum(v > 0 for v in comparisons),
                            adjacent_falls=sum(v < 0 for v in comparisons), adjacent_equals=sum(v == 0 for v in comparisons),
                            minimum_per_N_exact=exact(min(values[n] for n in sizes)),
                            maximum_per_N_exact=exact(max(values[n] for n in sizes))))
    need(len(points) == 1452 and len(endpoints) == 264, 'export matrix incomplete')
    output = {'allpoints.csv': output_csv('allpoints.csv', points),
              'endpoints.csv': output_csv('endpoints.csv', endpoints)}
    note = ['# Prefix full-work scaling: selected-count audit', '',
        'This independent stdlib audit read 132 original stdout files (264 warmup/timed rows), '
        'the completed capture/declaration metadata, and its bound 65-field work registry. '
        'It checked the exact 66-graph matrix, typed identities and fingerprints, identical work '
        'between the two calls, all 63 unchanged prefix/reference fields plus +3V initialization '
        'and +2V LCA scan visits, and the exact registry-defined work proxy. '
        'Every reported count is per solver invocation, after equality of both calls was established.', '',
        'The original full-work strict reload already passed under root (3a9477/98c7cd). '
        'This selected arithmetic audit does not replace its build, correctness, certificate, '
        'owned-process, deadline, or full provenance verification. It does not replay those gates, '
        'open object files, import experiment modules, execute native work, or fit time.', '',
        'All fractions use N = n + m. `allpoints.csv` retains all 1,452 selected-counter points '
        '(132 input/policy positions × 11 fields), including raw counts, exact fractions, input '
        'fingerprints, and original raw-file hashes. `endpoints.csv` retains all 264 comparisons '
        '(both policies × six family/seed curves × 11 fields × two low endpoints), with exact ratios '
        'and each interval\'s adjacent rise/fall/equality counts. A zero starting count yields an '
        'undefined ratio, never infinity or a replacement denominator.', '',
        'The table gives the minimum–maximum normalized endpoint ratio across the six family/seed '
        'curves. R/F/E counts describe exact endpoint increases/decreases/equalities; they are not '
        'a tolerance-based classification or a monotonicity claim.', '',
        '| Field | Policy | 1K→1M ratio range; R/F/E | 16K→1M ratio range; R/F/E |',
        '|---|---|---|---|']
    for field in FIELDS:
        for policy in POLICIES:
            cells = []
            for low in (1024, 16384):
                group = [r for r in endpoints if r['field'] == field and r['policy'] == policy and r['low_n'] == low]
                ratios = [Fraction(r['normalized_endpoint_ratio_exact']) for r in group if r['normalized_endpoint_ratio_exact']]
                counts = '/'.join(str(sum(r['endpoint_direction'] == direction for r in group)) for direction in ('rise','fall','equal'))
                span = (f'{float(min(ratios)):.6f}–{float(max(ratios)):.6f}' if ratios else 'undefined')
                cells.append(span+'; '+counts)
            note.append('| `'+field+'` | '+policy+' | '+' | '.join(cells)+' |')
    note += ['', '## Interpretation limits', '',
        '`kkt_edges` and `contraction_vertices` are cumulative input-volume summaries, whereas '
        'the named visit/step fields count their instrumented logical operations. The work proxy '
        'sums overlapping event types: visiting and materializing the same edge may both count. '
        'It is not an instruction count, byte count, cache-miss estimate, or exact runtime model. '
        'Likewise, initialized slots mix element types and cannot be converted to bytes with one factor.', '',
        'These finite counts can identify increasing logical work per N in the measured instances; '
        'they cannot prove asymptotic complexity. The KKT sampling seed is fixed at 3001, and only '
        'two graph seeds represent each family. G1 was collected in ascending size order and G2 '
        'descending, although these deterministic work counts matched across warmup/timed calls. '
        'The 16K start avoids attributing every small-instance transition to the large-size trend. '
        'All intermediate reversals remain in the exact table.', '',
        'This audit does not relate these whole-solver counters to the separate fixed-H22 '
        'working-set diagnostic. That diagnostic exercises a deliberately large single helper; '
        'neither its footprint nor its slowdown can be substituted for the actual solver\'s '
        'many helper sizes, event costs, or total elapsed time.', '']
    note_path = HERE/'note.md'
    with note_path.open('x') as stream:
        stream.write('\n'.join(note))
    output['note.md'] = digest(note_path.read_bytes())
    # Only the small input files consumed above are revisited; no inherited archive scan.
    for name, wanted in bound.items():
        need(digest(Path(name).read_bytes()) == wanted, 'input changed during selected audit')
    manifest = dict(schema='kkt_prefix_selected_work_scaling_v1', validation='pass',
        capture=str(CAPTURE), build_record=info['build_record'], build_record_sha256=info['build_record_sha256'],
        source_scope='Small selected arithmetic audit; no full ownership/build/correctness replay.',
        raw_files=132, raw_rows=264, unique_graphs=66, input_policy_positions=132,
        raw_bytes=raw_bytes, allpoints_rows=1452, endpoint_rows=264, fields=list(FIELDS),
        normalization='N=n+m', low_endpoints=[1024,16384], high_endpoint=1048576,
        proxy_fields=proxy_fields, input_sha256=bound, output_sha256=output,
        native_executed=False, experiment_modules_imported=False, timing_analysis=False)
    with (HERE/'manifest.json').open('x') as stream:
        json.dump(manifest, stream, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({k: manifest[k] for k in ('validation','raw_files','raw_rows','raw_bytes','allpoints_rows','endpoint_rows')}))


if __name__ == '__main__':
    main()
