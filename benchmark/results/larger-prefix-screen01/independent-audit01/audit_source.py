"""Independent completed larger-prefix arithmetic. Stdlib only; never imports runners."""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
from statistics import median

ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (2**20, 2**21, 2**22)
CLOCKS = ('wall_ns', 'cpu_ns')
IDENTITY = ('family', 'graph_seed', 'sampling_seed', 'n')
bound = {}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path, expected=None):
    path = Path(path).resolve()
    data = path.read_bytes()
    value = hashlib.sha256(data).hexdigest()
    require(expected is None or expected == value, 'hash mismatch: '+str(path))
    require(str(path) not in bound or bound[str(path)] == value, 'input changed')
    bound[str(path)] = value
    return data.decode()


def pairs(values):
    result = {}
    for key, value in values:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def decode(text):
    return json.loads(text, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def exact(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def uint(value):
    return type(value) is int and 0 <= value < 2**64


def schedule():
    result = []
    for n in (2**21, 2**20, 2**22):
        for seed in SEEDS:
            for family in FAMILIES:
                result.append(('work', 'feasibility', family, seed, n))
    for seed, order in ((SEEDS[0], 'ascending'), (SEEDS[1], 'descending'),
                        (SEEDS[0], 'descending'), (SEEDS[1], 'ascending')):
        for n in (SIZES if order == 'ascending' else SIZES[::-1]):
            for family in FAMILIES:
                result.append(('reference', order, family, seed, n))
    return result


def compare_csv(folder, info, name, expected):
    rows = list(csv.DictReader(read(folder/(name+'.csv'), info['output_sha256'][name+'.csv']).splitlines()))
    require(len(rows) == len(expected), 'table row count: '+name)
    cells = 0
    for actual, wanted in zip(rows, expected):
        require(set(actual) == set(wanted) and None not in actual.values(), 'CSV schema: '+name)
        for key, value in wanted.items():
            if isinstance(value, Fraction):
                require(float(actual[key]) == float(value), 'rational cell: '+name+'/'+key)
            else:
                require(actual[key] == str(value), 'exact cell: '+name+'/'+key)
            cells += 1
    return cells


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--analysis', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    for path in (args.capture, args.analysis, args.output):
        require(path.is_absolute() and path == path.resolve(), 'canonical absolute path required')
    require(not args.output.exists(), 'audit output exists')
    read(__file__)
    capture = decode(read(args.capture))
    analysis = decode(read(args.analysis/'analysis.json'))
    require(capture['schema'] == 'kkt_larger_prefix_capture_v1' and capture['validation'] == 'pass'
            and 'error' not in capture and capture['owned_groups_empty'] is True
            and capture['native_process_may_still_be_running'] is False, 'incomplete capture')
    require(analysis['schema'] == 'larger_prefix_analysis_v1' and analysis['validation'] == 'pass'
            and 'error' not in analysis and analysis['capture'] == str(args.capture)
            and analysis['capture_sha256'] == bound[str(args.capture)], 'incomplete analysis')
    require(capture['revision'] == analysis['revision'] == '031062b944b6d060b7549f2d1a0925c8343e5d20', 'revision')
    build = decode(read(capture['build_record'], capture['build_record_sha256']))
    require(build['schema'] == 'kkt_larger_prefix_build_v1' and build['validation'] == 'pass'
            and 'error' not in build, 'build record')
    metrics = ROOT/'benchmark/work_metrics.hpp'
    fields = re.findall(r'\{"([a-z_]+)", &kkt_work::WorkStats::[a-z_]+, (true|false)\}',
                        read(metrics, capture['bound_sha256'][str(metrics)]))
    require(len(fields) == len(dict(fields)) == 65, 'counter registry')
    require(len(capture['captures']) == 54, 'child matrix')
    raw, groups, work_groups, identities = [], {}, {}, {}
    previous = capture['started_monotonic_ns']
    for index, (stored, spec) in enumerate(zip(capture['captures'], schedule())):
        kind, order, family, seed, n = spec
        case = dict(family=family, n=n, graph_seed=seed, sampling_seed=3001)
        label = f'{index:03d}-{kind}-{order}'
        require(stored['index'] == index and exact(stored['case'], case)
                and stored['kind'] == kind and stored['order'] == order
                and stored['label'] == label and stored['rows'] == 4, 'child identity')
        folder = args.capture.parent
        receipt_path, stdout, stderr = [folder/(label+s) for s in ('.json', '.stdout', '.stderr')]
        require(stored['receipt'] == str(receipt_path) and stored['stdout'] == str(stdout), 'child paths')
        receipt = decode(read(receipt_path, capture['bound_sha256'][str(receipt_path)]))
        command = ['/usr/bin/arch', '-arm64', build['variants'][kind]['binary'], family, str(n), str(seed), '3001', '3']
        require(receipt['command'] == command and receipt['validation'] == 'pass'
                and type(receipt['exit_code']) is int and receipt['exit_code'] == 0
                and receipt['group_empty'] is True and receipt['native_process_may_still_be_running'] is False
                and 'error' not in receipt and 'cleanup_error' not in receipt, 'failed child')
        require(previous <= receipt['started_monotonic_ns'] <= receipt['exit_monotonic_ns']
                <= receipt['finished_monotonic_ns'] <= capture['finished_monotonic_ns'], 'receipt order')
        previous = receipt['finished_monotonic_ns']
        require(read(stderr, receipt['stderr_sha256']) == '', 'child diagnostics')
        lines = read(stdout, receipt['stdout_sha256']).splitlines()
        require(len(lines) == 4, 'raw call matrix')
        for path in (stdout, stderr):
            require(capture['bound_sha256'][str(path)] == bound[str(path)], 'capture/raw binding')
        child = []
        for rep, line in enumerate(lines):
            row = decode(line)
            require(row['schema'] == 'kkt_scaling_diagnostic_v1' and row['validation'] == 'pass'
                    and row['warmup'] is (rep == 0) and type(row['repetition']) is int
                    and row['repetition'] == rep, 'raw status/repetition')
            require(all(type(row[k]) is type(v) and row[k] == v for k, v in case.items()), 'raw case')
            require(all(uint(row[k]) and row[k] > 0 for k in CLOCKS)
                    and row['m'] == n*(16 if family == 'gnm_random' else 32), 'clock/density')
            identity = tuple(row[k] for k in IDENTITY)
            value = tuple(row[k] for k in ('m','input_fingerprint','topology_fingerprint'))
            require(identity not in identities or identities[identity] == value, 'fixture changes')
            identities[identity] = value
            require(set(row['work']) == set(dict(fields)) and all(uint(v) for v in row['work'].values()), 'counter types')
            require(row['work_proxy'] == sum(row['work'][f] for f, contributes in fields if contributes == 'true'), 'work proxy')
            if kind == 'reference':
                require(not any(row['work'].values()), 'timing contains work instrumentation')
            enriched = dict(row, kind=kind, order=order, case_index=index)
            raw.append(enriched); child.append(enriched)
        if kind == 'work':
            require(all(row['work'] == child[0]['work'] for row in child), 'work repeats differ')
            work_groups[identity] = child
        else:
            groups[(family, seed, 3001, order, n)] = child
    require(len(groups) == 36 and len(work_groups) == len(identities) == 18, 'complete input matrix')
    for path, value in bound.items():
        if path not in (str(Path(__file__).resolve()), str(args.analysis/'analysis.json')):
            require(analysis['input_sha256'].get(path) == value, 'analysis input binding: '+path)
    require(exact(decode(read(args.analysis/'all_raw_rows.json', analysis['output_sha256']['all_raw_rows.json'])), raw), 'exported raw rows differ')
    cases, curves, plain_raw, work = [], {}, [], []
    for row in raw:
        if row['kind'] == 'reference':
            plain_raw.append({k:row[k] for k in ('case_index','family','graph_seed','sampling_seed','order','n','m','input_fingerprint','topology_fingerprint','repetition','warmup',*CLOCKS)} | {'N':row['n']+row['m']})
    for key, group in sorted(groups.items()):
        first = group[0]; N = first['n']+first['m']
        base = {k:first[k] for k in ('family','graph_seed','sampling_seed','order','n','m','input_fingerprint','topology_fingerprint')} | {'N':N}
        for clock in CLOCKS:
            values = [row[clock] for row in group[1:]]; mid = median(values)
            row = base | dict(clock=clock, observations=3, minimum_ns=min(values), median_ns=mid,
                              maximum_ns=max(values), median_ns_per_N=Fraction(mid,N))
            cases.append(row); curves.setdefault((*key[:4],clock),[]).append(row)
    adjacent, endpoints = [], []
    for key, curve in sorted(curves.items()):
        curve.sort(key=lambda r:r['n']); require([r['n'] for r in curve] == list(SIZES), 'curve matrix')
        def interval(a,b):
            return dict(zip(('family','graph_seed','sampling_seed','order','clock'),key)) | dict(
                smaller_n=a['n'],larger_n=b['n'],smaller_N=a['N'],larger_N=b['N'],
                input_size_ratio=Fraction(b['N'],a['N']),time_ratio=Fraction(b['median_ns'],a['median_ns']),
                time_per_N_ratio=Fraction(b['median_ns']*a['N'],a['median_ns']*b['N']))
        adjacent.extend(interval(a,b) for a,b in zip(curve,curve[1:])); endpoints.append(interval(curve[0],curve[-1]))
    for key, group in sorted(work_groups.items()):
        first = group[0]; N=first['n']+first['m']
        for counter,value in first['work'].items():
            work.append(dict(zip(IDENTITY,key)) | dict(m=first['m'],N=N,counter=counter,value=value,value_per_N=Fraction(value,N)))
    tables=dict(plain_raw=plain_raw,cases=cases,adjacent_growth=adjacent,endpoint_growth=endpoints,work_counters=work)
    require({k:len(v) for k,v in tables.items()} == analysis['tables'] == dict(plain_raw=144,cases=72,adjacent_growth=48,endpoint_growth=24,work_counters=1170), 'table counts')
    cells=sum(compare_csv(args.analysis,analysis,name,table) for name,table in tables.items())
    for path,value in bound.items():
        require(digest(path) == value, 'input changed before publication')
    args.output.mkdir(parents=True,exist_ok=False)
    for name, table in (('adjacent-exact',adjacent),('endpoints-exact',endpoints)):
        with (args.output/(name+'.csv')).open('x',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(table[0]));writer.writeheader();writer.writerows(table)
    result=dict(schema='kkt_larger_prefix_independent_arithmetic_v1',validation='pass',raw_rows=216,
                plain_timed_per_clock=108,checked_csv_cells=cells,tables={k:len(v) for k,v in tables.items()},
                input_sha256=bound,output_sha256={p.name:digest(p) for p in args.output.iterdir()},
                limitation='Root strict native/resource/source replay is prerequisite, not duplicated here. No experiment imports, native execution, fit, plots or causal claims.')
    (args.output/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('validation','raw_rows','checked_csv_cells','tables')}))


if __name__ == '__main__':
    main()
