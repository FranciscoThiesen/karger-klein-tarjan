#!/usr/bin/env python3
"""Report the complete fixed-prefix size extension; no native launches."""
import argparse
import csv
import hashlib
import importlib.util
import json
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
DRIVER = ROOT/'benchmark/larger_prefix/run.py'
CLOCKS = ('wall_ns', 'cpu_ns')
FIELDS = ('family', 'graph_seed', 'sampling_seed', 'order', 'n', 'm', 'N',
          'input_fingerprint', 'topology_fingerprint')


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def csv_write(path, rows):
    require(bool(rows), 'empty output table')
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def tables(rows):
    """All clocks and both size orders; warmup rows are kept but never fitted."""
    require(len(rows) == 216, 'complete 54-child capture required')
    plain = [r for r in rows if r['kind'] == 'reference']
    work = [r for r in rows if r['kind'] == 'work']
    require(len(plain) == 144 and len(work) == 72, 'profile matrix differs')
    groups = defaultdict(list)
    raw = []
    for row in plain:
        key = (row['family'], row['graph_seed'], row['sampling_seed'], row['order'], row['n'])
        groups[key].append(row)
        raw.append({k: row[k] for k in ('case_index', 'family', 'graph_seed', 'sampling_seed',
                                      'order', 'n', 'm', 'input_fingerprint', 'topology_fingerprint',
                                      'repetition', 'warmup', *CLOCKS)} | {'N': row['n']+row['m']})
    require(len(groups) == 36, '36 plain input/order processes required')
    cases = []
    for key, group in sorted(groups.items()):
        require(len(group) == 4 and sum(r['warmup'] for r in group) == 1,
                'one warmup and three measured calls required')
        measured = [r for r in group if not r['warmup']]
        require(sorted(r['repetition'] for r in measured) == [1, 2, 3], 'repetition labels differ')
        first = group[0]
        base = {k: first[k] for k in FIELDS if k != 'N'}
        base['N'] = first['n']+first['m']
        for clock in CLOCKS:
            values = [r[clock] for r in measured]
            median = statistics.median(values)
            cases.append(base | dict(clock=clock, observations=3, minimum_ns=min(values),
                         median_ns=median, maximum_ns=max(values), median_ns_per_N=median/base['N']))
    curves = defaultdict(list)
    for row in cases:
        curves[tuple(row[k] for k in ('family', 'graph_seed', 'sampling_seed', 'order', 'clock'))].append(row)
    adjacent, endpoints = [], []
    for key, curve in sorted(curves.items()):
        curve.sort(key=lambda r: r['n'])
        require([r['n'] for r in curve] == [2**20, 2**21, 2**22], 'three declared sizes required')
        def interval(a, b):
            return dict(zip(('family', 'graph_seed', 'sampling_seed', 'order', 'clock'), key)) | dict(
                smaller_n=a['n'], larger_n=b['n'], smaller_N=a['N'], larger_N=b['N'],
                input_size_ratio=b['N']/a['N'], time_ratio=b['median_ns']/a['median_ns'],
                time_per_N_ratio=(b['median_ns']*a['N'])/(a['median_ns']*b['N']))
        adjacent.extend(interval(a,b) for a,b in zip(curve,curve[1:]))
        endpoints.append(interval(curve[0],curve[-1]))
    require(len(cases)==72 and len(adjacent)==48 and len(endpoints)==24, 'clock/interval matrix differs')
    work_groups = defaultdict(list)
    for row in work:
        work_groups[(row['family'], row['graph_seed'], row['sampling_seed'], row['n'])].append(row)
    require(len(work_groups)==18, '18 work inputs required')
    work_rows = []
    for key, group in sorted(work_groups.items()):
        first = group[0]
        require(len(group)==4 and all(r['work']==first['work'] for r in group), 'unstable work counters')
        require(len(first['work'])==65, '65 logical counters required')
        for counter,value in first['work'].items():
            work_rows.append(dict(zip(('family','graph_seed','sampling_seed','n'), key)) | dict(
                m=first['m'], N=first['n']+first['m'], counter=counter, value=value,
                value_per_N=value/(first['n']+first['m'])))
    return dict(plain_raw=raw, cases=cases, adjacent_growth=adjacent,
                endpoint_growth=endpoints, work_counters=work_rows)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args()
    require(args.capture.is_absolute() and args.output.is_absolute(), 'absolute artifact paths required')
    reporting_inputs={str(Path(__file__).resolve().with_name(name)):sha(Path(__file__).with_name(name))
                      for name in ('analyze.py','test_analyze.py','README.md')}
    # Replay the complete frozen production/build/correctness/raw/resource proof once.
    spec=importlib.util.spec_from_file_location('larger_prefix_report_driver', DRIVER)
    driver=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    info,rows,bound=driver.load(args.capture)
    bound=dict(bound)
    for path,digest in reporting_inputs.items():
        require(path not in bound or bound[path]==digest, 'conflicting reporting source binding')
        bound[path]=digest
    result=tables(rows)
    args.output.mkdir(parents=True, exist_ok=False)
    for name,table in result.items():
        csv_write(args.output/(name+'.csv'),table)
    (args.output/'all_raw_rows.json').write_text(json.dumps(rows,indent=2)+'\n')
    out=dict(schema='larger_prefix_analysis_v1', validation='pass', native_execution=False,
             capture=str(args.capture), capture_sha256=sha(args.capture),
             driver_sha256=sha(DRIVER), analysis_sha256=sha(__file__),
             revision=info['revision'], rows=216, plain_warmups=36, plain_timed=108,
             work_rows=72, tables={k:len(v) for k,v in result.items()},
             output_sha256={p.name:sha(p) for p in sorted(args.output.iterdir())},
             note='Fixed accepted prefix policy. Work clocks excluded. No Google fit, policy comparison, hardware attribution or asymptotic proof. Repetitions share processes; size orders share serial history.',
             replayed_inputs=len(bound), input_sha256=bound)
    for path,digest in bound.items():
        require(sha(path)==digest, 'input changed during analysis: '+path)
    (args.output/'analysis.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:out[k] for k in ('validation','rows','plain_timed','tables')}))


if __name__=='__main__':
    main()
