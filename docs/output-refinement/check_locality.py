#!/usr/bin/env python3
"""Independent raw-record checks; does not import the benchmark analyzer."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import math

ROOT=Path(__file__).resolve().parents[2]
STUDY=ROOT/'benchmark/results/output-locality-2026-11-07'
ARMS=('original','identity_copy','degree_packed')
ORDERS=((0,1,2),(1,2,0),(2,0,1),(2,1,0),(0,2,1),(1,0,2))

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())
def median(values):
    s=sorted(values)
    return Fraction(s[len(s)//2-1]+s[len(s)//2],2)

def main():
    checked=0; outcomes={}; identities={}; receipts={}
    for config in ('selected','default'):
        for order in ('forward','reverse'):
            folder=STUDY/(config+'-'+order+'01')
            capture=read(folder/'CAPTURE.json')
            analysis=read(Path(str(folder)+'-analysis')/'analysis.json')
            assert capture['status']==analysis['status']=='pass'
            assert capture['kind']=='native' and capture['order']==order and capture['config']==config
            assert analysis['capture_sha256']==sha(folder/'CAPTURE.json')
            expected=48 if config=='selected' else 12
            assert len(capture['cases'])==len(analysis['cases'])==expected
            for case,aggregate in zip(capture['cases'],analysis['cases']):
                assert case['status']=='pass' and case['exit']==0
                raw=folder/(case['name']+'.stdout.jsonl')
                assert sha(raw)==case['stdout_sha256']
                assert sha(folder/(case['name']+'.stderr.txt'))==case['stderr_sha256']
                rows=[json.loads(line) for line in raw.read_text().splitlines()]
                facts=rows[0]; calls=rows[1:-1]
                assert facts==aggregate['facts'] and calls==aggregate['all_calls']
                assert facts['result_contract']=='vector' and facts['reverse']==(order=='reverse')
                assert len(calls)==21 and rows[-1]==dict(type='complete',status='pass',calls=21)
                key=(config,facts['family'],facts['n'],facts['graph_seed'])
                invariant={k:v for k,v in facts.items() if k!='reverse'}
                assert key not in identities or identities[key]==invariant
                identities[key]=invariant
                for i,c in enumerate(calls):
                    round_=i//3-1
                    permutation=ORDERS[0 if round_<0 else round_]
                    if order=='reverse':permutation=permutation[::-1]
                    assert c['call']==i and c['round']==round_ and c['warmup']==(round_<0)
                    assert c['arm']==ARMS[permutation[i%3]] and c['oracle']=='pass'
                    assert c['cpu_ns']>0 and c['wall_ns']>0
                    assert abs(c['wall_ns']-c['continuous_ns'])<10000000+c['wall_ns']//100
                medians={}
                for arm in ARMS:
                    samples=[c for c in calls if c['arm']==arm and not c['warmup']]
                    assert len(samples)==6
                    medians[arm]={clock:median([c[clock+'_ns'] for c in samples]) for clock in ('cpu','wall')}
                for arm in ARMS:
                    stats=aggregate['arms'][arm]
                    samples=[c for c in calls if c['arm']==arm and not c['warmup']]
                    for clock in ('cpu','wall'):
                        values=[c[clock+'_ns'] for c in samples]
                        computed={'median':medians[arm][clock],'min':min(values),'max':max(values),
                                  'ratio':medians[arm][clock]/medians['original'][clock],
                                  'ns_per_item':medians[arm][clock]/(facts['m']+facts['n'])}
                        for name,value in computed.items():
                            assert math.isclose(float(value),stats[clock+'_'+name],rel_tol=1e-12,abs_tol=1e-12)
                            checked+=1
                outcomes[(config,order,facts['family'],facts['n'],facts['graph_seed'])]=all(
                    medians['degree_packed'][clock]/medians['original'][clock]<=Fraction(9,10)
                    for clock in ('cpu','wall'))
            receipts[config+'-'+order]=sha(folder/'CAPTURE.json')
    accepted=[]
    for config,family,n in sorted({(k[0],k[2],k[3]) for k in outcomes}):
        if all(outcomes[(config,o,family,n,s)] for o in ('forward','reverse') for s in (19000013,19000043)):
            accepted.append(dict(config=config,family=family,n=n))
    result=dict(status='pass',numeric_cells_recomputed=checked,raw_calls=2520,
                mirrored_inputs=len(identities),ten_percent_screen_passes=accepted,capture_sha256=receipts,
                scope='Independent arithmetic, schedule, raw hash and recorded oracle/clock checks; no new hardware attribution.')
    (ROOT/'docs/output-refinement/LOCALITY_CHECKS.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':main()
