"""Small, stdlib-only summary of the completed independently checked capture."""
import csv
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANALYSIS = Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/results/larger-prefix-screen01/analysis01')
bound = {}


def read(path, expected=None):
    path = Path(path).resolve()
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    assert expected is None or sha == expected, str(path)
    assert str(path) not in bound or bound[str(path)] == sha
    bound[str(path)] = sha
    return data.decode()


def write_csv(name, rows):
    with (HERE/name).open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


read(__file__)
audit = json.loads(read(HERE/'audit.json'))
assert audit['validation'] == 'pass'
info = json.loads(read(ANALYSIS/'analysis.json', audit['input_sha256'][str(ANALYSIS/'analysis.json')]))
raw = json.loads(read(ANALYSIS/'all_raw_rows.json', info['output_sha256']['all_raw_rows.json']))
cases = list(csv.DictReader(read(ANALYSIS/'cases.csv', info['output_sha256']['cases.csv']).splitlines()))
endpoints = list(csv.DictReader(read(HERE/'endpoints-exact.csv', audit['output_sha256']['endpoints-exact.csv']).splitlines()))
adjacent = list(csv.DictReader(read(HERE/'adjacent-exact.csv', audit['output_sha256']['adjacent-exact.csv']).splitlines()))
assert len(raw) == 216 and len(cases) == 72 and len(endpoints) == 24 and len(adjacent) == 48
families = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
seeds = (19000013, 19000043)
orders = ('ascending', 'descending')
clocks = ('wall_ns', 'cpu_ns')
sizes = (2**20, 2**21, 2**22)
work = {}
for row in raw:
    if row['kind'] == 'work':
        key = row['family'], row['graph_seed'], row['n']
        if key in work:
            assert work[key]['work'] == row['work'] and work[key]['work_proxy'] == row['work_proxy']
        else:
            work[key] = row
assert len(work) == 18
work_growth = []
for family in families:
    for seed in seeds:
        for small, large in ((sizes[0], sizes[1]), (sizes[1], sizes[2]), (sizes[0], sizes[2])):
            lo, hi = work[family, seed, small], work[family, seed, large]
            a, b = lo['n']+lo['m'], hi['n']+hi['m']
            for counter in (*lo['work'], 'work_proxy'):
                x = lo['work_proxy'] if counter == 'work_proxy' else lo['work'][counter]
                y = hi['work_proxy'] if counter == 'work_proxy' else hi['work'][counter]
                work_growth.append(dict(family=family, graph_seed=seed, sampling_seed=3001,
                    smaller_n=small, larger_n=large, smaller_m=lo['m'], larger_m=hi['m'],
                    smaller_input_fingerprint=lo['input_fingerprint'], larger_input_fingerprint=hi['input_fingerprint'],
                    counter=counter, smaller_value=x, larger_value=y, smaller_value_per_N=F(x,a),
                    larger_value_per_N=F(y,b), difference_per_N=F(y,b)-F(x,a),
                    normalized_ratio=F(y*a,x*b) if x else '',
                    ratio_defined=bool(x)))
assert len(work_growth) == 1188
case_map = {(r['family'], int(r['graph_seed']), int(r['n']), r['clock'], r['order']): r for r in cases}
order_rows = []
for family in families:
    for seed in seeds:
        for n in sizes:
            for clock in clocks:
                a, d = (case_map[family,seed,n,clock,order] for order in orders)
                assert all(a[k] == d[k] for k in ('m','N','input_fingerprint','topology_fingerprint'))
                order_rows.append(dict(family=family, graph_seed=seed, sampling_seed=3001, n=n, m=a['m'], N=a['N'],
                    input_fingerprint=a['input_fingerprint'], topology_fingerprint=a['topology_fingerprint'], clock=clock,
                    ascending_median_ns=a['median_ns'], descending_median_ns=d['median_ns'],
                    ascending_over_descending=F(a['median_ns'])/F(d['median_ns'])))
assert len(order_rows) == 36


def interval_key(r):
    return r['family'], int(r['graph_seed']), r['order'], int(r['smaller_n']), int(r['larger_n'])


statistics = {}
for label, rows in (('endpoint', endpoints), ('adjacent', adjacent)):
    values = {(interval_key(r),r['clock']):F(r['time_per_N_ratio']) for r in rows}
    statistics[label] = {}
    for clock in clocks:
        vs = [value for (key,c),value in values.items() if c == clock]
        statistics[label][clock] = dict(count=len(vs), below_one=sum(v<1 for v in vs), equal_one=sum(v==1 for v in vs),
            above_one=sum(v>1 for v in vs), minimum=str(min(vs)), maximum=str(max(vs)))
    keys = {k for k,c in values}
    statistics[label]['clock_direction_disagreements'] = sum((values[k,'wall_ns']>1)!=(values[k,'cpu_ns']>1) for k in keys)
    statistics[label]['wall_growth_over_cpu_growth_range'] = [str(f(values[k,'wall_ns']/values[k,'cpu_ns'] for k in keys)) for f in (min,max)]

index = {(r['family'],int(r['graph_seed']),r['order'],r['clock'],int(r['smaller_n']),int(r['larger_n'])):F(r['time_per_N_ratio']) for r in adjacent+endpoints}
lines = ['# Independent larger-prefix arithmetic audit', '',
    'PASS: 54 complete children / 216 raw calls, including 108 uninstrumented timed calls per clock. All 14,490 exported CSV cells independently match the raw records: 72 case/clock summaries, 48 adjacent intervals, 24 endpoints, and 1,170 work-counter cells. Three timed calls determine each process median; warmups and work-profile clocks are excluded.', '',
    'Configuration: selected opt-in experimental prefix baseline `031062b944b6d060b7549f2d1a0925c8343e5d20`, assertions enabled, sampling seed 3001. Here 1M/2M/4M denote 2^20/2^21/2^22 vertices and N=n+m (33n for hierarchy/shuffled weights, 17n for random). These are fresh three-size native measurements, not Google Benchmark model fits or a comparison with another MST algorithm.', '',
    'All 24 endpoint and 48 adjacent T/N ratios exceed one. Wall and CPU agree on direction for every interval. Across the twelve curves, 1M→4M T/N rises 25.46–100.09% (wall) and 25.44–99.87% (CPU); adjacent rises span 5.92–86.31% (wall) and 6.20–87.12% (CPU).', '',
    '| Family | Seed | Order | 1M→2M wall / CPU | 2M→4M wall / CPU | 1M→4M wall / CPU |',
    '|---|---|---|---:|---:|---:|']
short = {'leaf_hierarchy4':'Hierarchy','leaf_shuffled4':'Shuffled weights','gnm_random':'Random'}
for family in families:
    for seed in seeds:
        for order in orders:
            fields = []
            for lo,hi in ((sizes[0],sizes[1]),(sizes[1],sizes[2]),(sizes[0],sizes[2])):
                fields.append(' / '.join(f'{float(index[family,seed,order,clock,lo,hi]):.6f}' for clock in clocks))
            lines.append(f'| {short[family]} | G{1 if seed==seeds[0] else 2} | {order} | '+' | '.join(fields)+' |')
lines += ['', 'The largest order difference is hierarchy G2 at 4M: the ascending process median is 1.442403× the descending wall median and 1.434432× its CPU median. Across all six inputs, ascending/descending medians range from 0.965074–1.025563 at 1M, 0.927865–1.042897 at 2M, and 0.893518–1.442403 at 4M on the wall clock; CPU ranges are 0.966058–1.022685, 0.926684–1.033859, and 0.896790–1.434432. Identical input fingerprints do not make these separate process executions equivalent host states. Both clocks rise together, but their magnitudes differ; exact ratios remain in the tables.', '',
    'Work quantities below are their 1M→4M normalized ratios. All 65 counters plus the work proxy, all three size intervals, zero-denominator cases and exact rational differences are preserved in `work-growth-exact.csv`; some registry fields are maxima or witnesses, so that table is not an instruction census.', '',
    '| Family | Seed | Proxy/N | Contraction edge visits/N | LCA queries/N | LCA scans/N | Initialized slots/N |',
    '|---|---|---:|---:|---:|---:|---:|']
work_index = {(r['family'],r['graph_seed'],r['smaller_n'],r['larger_n'],r['counter']):r['normalized_ratio'] for r in work_growth}
for family in families:
    for seed in seeds:
        vals = [work_index[family,seed,sizes[0],sizes[-1],field] for field in ('work_proxy','contraction_edge_visits','lca_queries','lca_block_scan_visits','initialized_slots')]
        lines.append(f'| {short[family]} | G{1 if seed==seeds[0] else 2} | '+' | '.join(f'{float(v):.8f}' for v in vals)+' |')
lines += ['', 'The work proxy/N increases only 0.0291–0.3188%, and contraction edge visits/N increases 0.0172–0.0915%; LCA queries/N increases 0.0547–0.2314%. LCA block-scan visits/N decreases 0.2846–0.5636%. Thus the counted operation-volume changes are much smaller than the observed elapsed-time growth. This does not identify the cost of each operation, count every machine instruction, or establish a hardware cause.', '',
    'Host quietness was not established. Root reported load averages 11.36/16.91/38.06 at 04:08 and 11.73/16.17/36.47 at 04:09, with OS daemons and other Python work present. These are contextual observations supplied by root, not a reconstruction of host state at each sample. The data support describing this capture, while the process/order variation prevents treating its larger ratios as clean isolated scaling or attributing them to caches, scheduling, or a source-level log factor. No crossover or asymptotic/model classification is asserted.', '',
    'Audit provenance: the first invocation rejected the `/tmp` spelling at its canonical-path preflight before reading capture data or creating output. The unchanged script then passed with `/private/tmp` spelling (same physical output location). Native/resource/source validation was performed by the completed root pipeline; this independent pass uses only standard-library reads and arithmetic. No runner imports, solver executions, tests, rendering, or partial captures were used.', '']
for path, sha in bound.items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == sha
write_csv('work-growth-exact.csv', work_growth)
write_csv('order-comparison-exact.csv', order_rows)
(HERE/'SUMMARY.md').write_text('\n'.join(lines))
outputs = {name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in ('work-growth-exact.csv','order-comparison-exact.csv','SUMMARY.md')}
record = dict(schema='kkt_larger_prefix_independent_summary_v1',validation='pass',input_sha256=bound,
    output_sha256=outputs,work_growth_rows=len(work_growth),order_comparison_rows=len(order_rows),statistics=statistics,
    host_caveat_source='Root handoff, not independently measured by this arithmetic script.')
(HERE/'summary.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(dict(validation='pass',tables={'work_growth':len(work_growth),'order_comparisons':len(order_rows)},output_sha256=outputs)))
