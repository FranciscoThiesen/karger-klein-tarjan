#!/usr/bin/env python3
"""Recompute untimed ratios and structural assertions from every retained row."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    manifest=json.loads((args.capture/'manifest.json').read_text())
    if manifest['status']!='pass':raise RuntimeError('capture did not finish')
    for name,expected in manifest['output_sha256'].items():
        if hashlib.sha256((args.capture/name).read_bytes()).hexdigest()!=expected:raise RuntimeError('capture hash mismatch '+name)
    rows=[]
    for config in ('default','selected'):
        rows += [json.loads(line) for line in (args.capture/(config+'-native.matrix.jsonl')).read_text().splitlines()]
    if len(rows)!=90:raise RuntimeError('missing matrix rows')
    keys={(row['config'],row['arm'],row['n'],row['seed']) for row in rows}
    if len(keys)!=90:raise RuntimeError('duplicate matrix case')
    counters=['kkt_edges','contraction_edges','contraction_edge_visits','verifier_edges','filtered_edges','sampled_edges','sampling_edge_visits','calls','depth']
    controls={}
    for row in rows:
        if row['oracle']!='pass':raise RuntimeError('failed oracle')
        n,m=row['n'],row['m']
        if m!=9*n-1:raise RuntimeError('fixture size')
        if row['arm']=='ties':
            h=0;size=n;expected=0
            while size>1:
                if size%4:raise RuntimeError('not a power of four')
                expected+=8*n+size-1;size//=4;h+=1
            if expected!=8*n*h+(4*n-4)//3-h:raise RuntimeError('closed form mismatch')
            if row['retained_spine_edge_volume']!=expected:raise RuntimeError('spine count mismatch')
            if row['config']=='selected':
                if row['verifier_edges']!=row['filtered_edges']:raise RuntimeError('unexpected raw-tie pruning')
                if row['root_after_two_vertices']!=n//4 or row['root_after_two_edges']!=8*n+n//4-1:raise RuntimeError('root quotient mismatch')
                if row['root_after_two_edges']<=8*row['root_after_two_vertices']:raise RuntimeError('expected-light bound not violated')
                if row['kkt_edges']<expected:raise RuntimeError('spine lower bound violated')
        elif row['arm']=='distinct':controls[row['config'],n,row['seed']]=row
        if row['arm']=='ranked_ties':
            required={'rank_passes':4,'rank_histogram_visits':4*m,'rank_scatter_visits':4*m,
                      'rank_histogram_slots':1024,'rank_prefix_slots':1024,
                      'rank_index_initializations':3*m,'rank_copied_edges':m,'rank_writes':m}
            for field,value in required.items():
                if row[field]!=value:raise RuntimeError('adapter accounting '+field)
    identical=True
    for row in rows:
        if row['arm']=='ranked_ties':
            control=controls[row['config'],row['n'],row['seed']]
            identical &= all(row[field]==control[field] for field in counters)
    groups=[]
    for config in ('default','selected'):
        for arm in ('distinct','ties','ranked_ties'):
            for n in sorted({row['n'] for row in rows}):
                selected=[row for row in rows if (row['config'],row['arm'],row['n'])==(config,arm,n)]
                result={'config':config,'arm':arm,'n':n,'m':selected[0]['m'],'seeds':len(selected)}
                for field in counters:
                    ratios=[row[field]/row['m'] for row in selected]
                    for suffix,fn in [('min',min),('median',statistics.median),('max',max)]:
                        result[field+'_per_m_'+suffix]=fn(ratios)
                groups.append(result)
    with (args.output/'summary.csv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(groups[0]));writer.writeheader();writer.writerows(groups)
    receipt={'status':'pass','rows':len(rows),'production_revision':manifest['production_revision'],
             'capture_manifest_sha256':hashlib.sha256((args.capture/'manifest.json').read_bytes()).hexdigest(),
             'ranked_and_distinct_equal_on_listed_counters':identical,'compared_counters':counters,
             'scope':'Untimed logical counts; raw ties unsupported; adapter work recorded separately; no asymptotic timing fit'}
    (args.output/'CHECKS.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))

if __name__=='__main__':main()
