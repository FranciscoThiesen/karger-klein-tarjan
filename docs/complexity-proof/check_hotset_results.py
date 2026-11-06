#!/usr/bin/env python3
"""Independently recompute hotset aggregates from closed raw captures using fractions.

No project analyzer, native binary, probability model or plotting package is imported.
The result tree may be relocated: paths in its manifests are mapped relative to
that experiment's original root. Both captures remain separate.
"""
from pathlib import Path
import argparse,csv,hashlib,json,math
from fractions import Fraction
from collections import defaultdict

METRICS=('cpu_ns','wall_ns','instructions','cycles')
SIZES=(16384,32768,65536,131072,262144,524288,1048576)
SEEDS=(19000013,19000043)

def require(ok,message):
    if not ok:raise ValueError(message)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())

def check(result_root,order):
    analysis=result_root/('analysis-'+order+'01')
    manifest=load(analysis/'analysis.json')
    original_root=Path(manifest['capture']).parent
    def relocated(path):
        return result_root/Path(path).relative_to(original_root)
    for path,digest in manifest['input_sha256'].items():
        require(sha(relocated(path))==digest,'raw input hash: '+path)
    for name,digest in manifest['output_sha256'].items():
        require(sha(analysis/name)==digest,'analysis export hash: '+name)
    capture=relocated(manifest['capture'])
    campaign=load(capture/'continuous-campaign.json')
    require(campaign['validation']=='pass' and campaign['timing_quality']=='observations_accepted' and not campaign['campaign_aborted'] and campaign['completed_children']==14,'closed accepted capture required')
    recipe=load(relocated(campaign['recipe_context']['recipe_path']))
    require(len(recipe['commands'])==14,'fourteen recipe children required')
    groups=defaultdict(list);calls=warmups=0;fixture_keys=set()
    for command in recipe['commands']:
        base=capture/'children'/command['label']
        receipt=load(base.with_suffix('.json'))
        require(receipt['exit_code']==0 and receipt['validation']=='pass' and receipt['group_empty'] and not receipt['native_process_may_still_be_running'] and receipt['timing_quality']=='observations_accepted','child receipt failure')
        stream=base.with_suffix('.stdout');error=base.with_suffix('.stderr')
        require(sha(stream)==receipt['stdout_sha256'] and sha(error)==receipt['stderr_sha256'] and error.read_bytes()==b'','child output hash/stderr')
        rows=[json.loads(line) for line in stream.read_text().splitlines()]
        require(len(rows)==21,'metadata plus twenty calls required')
        meta=rows[0];key=meta['n'],meta['graph_seed']
        require(key not in fixture_keys,'duplicate fixture');fixture_keys.add(key)
        require(meta['hot_vertices']==meta['n']//4 and meta['hot_map_loads']==253*meta['n']//4 and meta['m']==32*meta['n'],'hot-set incidence')
        observed=set()
        for row in rows[1:]:
            calls+=1;warmups+=row['warmup']
            require(row['validation']==row['oracle']=='pass','native oracle failed')
            state=row['round'],row['kernel'],row['mode']
            require(state not in observed,'duplicate call state');observed.add(state)
            require(row['warmup']==(row['round']==-1),'warmup label')
            require(row['m']==meta['m'] and row['n']==meta['n'] and row['graph_seed']==meta['graph_seed'],'call fixture identity')
            require(row['result']==meta['map_checksum'],'checksum result')
            before=row['rusage']['before'];after=row['rusage']['after']
            d={name:after[name]-before[name] for name in ('instructions','cycles','pinstructions','pcycles')}
            require(all(v>=0 for v in d.values()) and d['instructions']>0 and d['cycles']>0,'counter delta')
            d.update({name:row[name] for name in ('cpu_ns','wall_ns','m','hot_occupied_lines','hot_occupied_pages')})
            if not row['warmup']:groups[row['n'],row['graph_seed'],row['kernel'],row['mode']].append(d)
        require(observed=={(r,k,m) for r in range(-1,4) for k in ('map_only','stream') for m in ('original','packed')},'complete arm/round schedule')
    require(fixture_keys=={(n,s) for n in SIZES for s in SEEDS},'complete fixture matrix')
    require((calls,warmups,len(groups))==(280,56,56),'call/warmup/group counts')
    checked=0
    def equal(got,want):
        nonlocal checked
        require(math.isclose(float(got),float(want),rel_tol=1e-12,abs_tol=1e-12),f'numeric mismatch: {got} vs {want}')
        checked+=1
    aggregates=list(csv.DictReader((analysis/'aggregates.csv').open()))
    require(len(aggregates)==56,'aggregate row count')
    for row in aggregates:
        key=int(row['n']),int(row['graph_seed']),row['kernel'],row['mode'];g=groups[key]
        require(len(g)==4,'four measured rounds required')
        for metric in METRICS:
            equal(row[metric+'_per_edge'],Fraction(sum(x[metric] for x in g),sum(x['m'] for x in g)))
            equal(row[metric+'_per_edge_min'],min(Fraction(x[metric],x['m']) for x in g))
            equal(row[metric+'_per_edge_max'],max(Fraction(x[metric],x['m']) for x in g))
        for name in ('hot_occupied_lines','hot_occupied_pages'):
            require(len({x[name] for x in g})==1,'footprint changed during calls');equal(row[name],g[0][name])
        equal(row['p_instruction_share'],Fraction(sum(x['pinstructions'] for x in g),sum(x['instructions'] for x in g)))
        equal(row['p_cycle_share'],Fraction(sum(x['pcycles'] for x in g),sum(x['cycles'] for x in g)))
    pairs=list(csv.DictReader((analysis/'pairs.csv').open()));require(len(pairs)==28,'pair count')
    for row in pairs:
        key=int(row['n']),int(row['graph_seed']),row['kernel'];a=groups[key+('original',)];b=groups[key+('packed',)]
        for metric in METRICS:equal(row[metric+'_packed_over_original'],Fraction(sum(x[metric] for x in b),sum(x[metric] for x in a)))
        equal(row['hot_line_ratio'],Fraction(b[0]['hot_occupied_lines'],a[0]['hot_occupied_lines']))
        equal(row['hot_page_ratio'],Fraction(b[0]['hot_occupied_pages'],a[0]['hot_occupied_pages']))
    growth=list(csv.DictReader((analysis/'growth.csv').open()));require(len(growth)==48,'growth row count')
    for row in growth:
        s=int(row['graph_seed']);k=row['kernel'];mode=row['mode'];lo=int(row['n_low']);hi=int(row['n_high']);a=groups[lo,s,k,mode];b=groups[hi,s,k,mode]
        for metric in METRICS:equal(row[metric+'_per_edge_growth'],Fraction(sum(x[metric] for x in b)*lo,sum(x[metric] for x in a)*hi))
    return {'order':order,'validation':'pass','children':14,'calls':calls,'warmups':warmups,'groups':len(groups),'numeric_cells_independently_recomputed':checked,'analysis_manifest_sha256':sha(analysis/'analysis.json'),'closed_capture_sha256':sha(capture/'continuous-campaign.json')}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--result-root',type=Path,default=Path(__file__).resolve().parents[2]/'benchmark/results/contraction-hotset-2026-11-05')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    results=[check(args.result_root.resolve(),order) for order in ('forward','reverse')]
    report={'schema':'hotset_independent_arithmetic_v1','validation':'pass','method':'exact fraction recomputation from raw stdout; no analyzer imports; campaigns remain separate','checker_sha256':sha(__file__),'campaigns':results,'numeric_cells_total':sum(r['numeric_cells_independently_recomputed'] for r in results),'scope':'Arithmetic and recorded acceptance/hash checks; not an independent native-code or hardware-event proof.'}
    text=json.dumps(report,indent=2)+'\n'
    if args.output:
        with args.output.open('x') as f:f.write(text)
    print(text,end='')
if __name__=='__main__':main()
