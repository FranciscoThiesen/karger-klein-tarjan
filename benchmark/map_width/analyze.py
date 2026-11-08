#!/usr/bin/env python3
"""Retain all map-width observations and summarize each campaign separately."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    capture = json.loads((args.capture/'CAPTURE.json').read_text())
    assert capture['status'] == 'pass' and len(capture['cases']) == 66
    args.output.mkdir(parents=True,exist_ok=False)
    summary = dict(status='incomplete',kind=capture['kind'],order=capture['order'],
        base_revision=capture['base_revision'],capture_sha256=sha(args.capture/'CAPTURE.json'),cases=[])
    flat = []
    for case in capture['cases']:
        assert case['status'] == 'pass'
        path = args.capture/(case['name']+'.stdout.jsonl')
        assert sha(path) == case['stdout_sha256']
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        facts = rows[0]
        if capture['kind'] == 'work':
            assert rows[1]['equivalence'] == 'pass'
            summary['cases'].append(dict(facts=facts,work=rows[1])); continue
        calls = [r for r in rows if r['type'] == 'call']
        assert len(calls) == 21 and [r['call'] for r in calls] == list(range(21))
        current = dict(facts=facts,calls=calls,arms={})
        for arm in ('baseline','wide_refactor','narrow'):
            samples = [r for r in calls if r['arm'] == arm and not r['warmup']]
            assert len(samples) == 6 and sorted(r['round'] for r in samples) == list(range(6))
            assert all(r['oracle'] == 'pass' for r in samples)
            current['arms'][arm] = {clock+'_'+stat:fn([r[clock+'_ns'] for r in samples])
                for clock in ('cpu','wall') for stat,fn in (('median',statistics.median),('min',min),('max',max))}
        for arm,values in current['arms'].items():
            for clock in ('cpu','wall'):
                values[clock+'_ratio'] = values[clock+'_median']/current['arms']['baseline'][clock+'_median']
                values[clock+'_ratio_to_wide'] = values[clock+'_median']/current['arms']['wide_refactor'][clock+'_median']
                values[clock+'_ns_per_item'] = values[clock+'_median']/(facts['n']+facts['m'])
            flat.append(dict(family=facts['family'],n=facts['n'],m=facts['m'],seed=facts['graph_seed'],arm=arm,**values))
        current['passes_case_screen'] = all(current['arms']['narrow'][clock+'_ratio'] <= 0.90 for clock in ('cpu','wall'))
        summary['cases'].append(current)
    if capture['kind'] == 'native':
        growth = []
        for family,seed,arm in sorted({(r['family'],r['seed'],r['arm']) for r in flat}):
            group = sorted([r for r in flat if (r['family'],r['seed'],r['arm']) == (family,seed,arm)],key=lambda r:r['n'])
            for lower,upper in zip(group,group[1:]):
                growth.append(dict(family=family,seed=seed,arm=arm,lower_n=lower['n'],upper_n=upper['n'],
                    input_growth=(upper['n']+upper['m'])/(lower['n']+lower['m']),
                    cpu_growth=upper['cpu_median']/lower['cpu_median'],wall_growth=upper['wall_median']/lower['wall_median']))
        summary['adjacent_growth'] = growth
        summary['host_idle_certified'] = False
        summary['max_recorded_load1'] = max(r['load1'] for c in summary['cases'] for r in c['calls'])
        with (args.output/'summary.csv').open('w') as stream:
            writer = csv.DictWriter(stream,fieldnames=list(flat[0])); writer.writeheader(); writer.writerows(flat)
        lines = ['# Map-width results','',f'Campaign: `{capture["order"]}`. Six measured calls per arm; all conversion costs included. Returned-vector destruction is excluded equally. Ranges span two graph seeds and are not confidence intervals.','',
                 '| Family | n | Narrow/baseline CPU | Narrow/baseline wall | Narrow/wide CPU | Wide/baseline CPU |','|---|---:|---:|---:|---:|---:|']
        for family,n in sorted({(r['family'],r['n']) for r in flat}):
            values = [r for r in flat if r['family']==family and r['n']==n and r['arm']=='narrow']
            spans = [f'{min(r[c+"_ratio"] for r in values):.3f}–{max(r[c+"_ratio"] for r in values):.3f}×' for c in ('cpu','wall')]
            wide = [r for r in flat if r['family']==family and r['n']==n and r['arm']=='wide_refactor']
            width_span = f'{min(r["cpu_ratio_to_wide"] for r in values):.3f}–{max(r["cpu_ratio_to_wide"] for r in values):.3f}×'
            refactor_span = f'{min(r["cpu_ratio"] for r in wide):.3f}–{max(r["cpu_ratio"] for r in wide):.3f}×'
            lines.append(f'| {family} | {n:,} | {spans[0]} | {spans[1]} | {width_span} | {refactor_span} |')
        (args.output/'SUMMARY.md').write_text('\n'.join(lines)+'\n')
    summary['status'] = 'pass'
    (args.output/'analysis.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(capture['kind'],capture['order'],len(summary['cases']),'cases analyzed')


if __name__ == '__main__': main()
