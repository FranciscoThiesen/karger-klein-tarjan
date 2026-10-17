#!/usr/bin/env python3
"""Separate native timing medians; does not reuse instrumented phase clocks."""
from pathlib import Path
from fractions import Fraction as F
import csv,hashlib,json

BASE=Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/results/prefix-label-depth-2026-10-16')
OUT=Path('/tmp/kkt-prefix-scaling-diagnosis');bound={}
def read(p,h=None):
 p=Path(p).resolve();b=p.read_bytes();d=hashlib.sha256(b).hexdigest();assert h is None or d==h
 assert str(p) not in bound or bound[str(p)]==d;bound[str(p)]=d;return b.decode()
def ck(r):return tuple(r[k] for k in ('family','n','graph_seed','sampling_seed'))
def save(name,rows):
 with (OUT/name).open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

read(__file__);phase=json.loads(read(OUT/'analysis.json'));folder=BASE/'timing-analysis01'
m=json.loads(read(folder/'analysis.json'));assert m['validation']=='pass' and m['schema']=='kkt_prefix_analysis_v1' and 'error' not in m
assert m['native_execution'] is False and m['rows_removed']==m['rows_adjusted']==0
cap=Path(m['capture']).resolve();c=json.loads(read(cap,m['input_sha256'][str(cap)]));assert c['validation']=='pass' and c['mode']=='timing' and c['schema']=='kkt_prefix_capture_v1' and 'error' not in c
assert c['build_record_sha256']==phase['build_record_sha256'];read(c['build_record'],c['build_record_sha256'])
families=('leaf_hierarchy4','leaf_shuffled4','gnm_random');graphs=(19000013,19000043);sizes=(1024,16384,262144,1048576);policies=('reference','prefix');clocks=('wall_ns','cpu_ns')
cases=c['declaration']['cases'];wanted={(f,n,g,3001) for f in families for g in graphs for n in sizes}
assert {ck(x) for x in cases}==wanted and len(cases)==24 and c['declaration']['policies']==list(policies) and c['declaration']['repetitions']==3
rows=[];by={}
for item in c['captures']:
 raw=Path(item['stdout']).resolve();rp=Path(item['receipt']).resolve();receipt=json.loads(read(rp,c['bound_sha256'][str(rp)]))
 assert receipt['validation']=='pass' and type(receipt['exit_code']) is int and receipt['exit_code']==0
 parsed=[json.loads(x) for x in read(raw,c['bound_sha256'][str(raw)]).splitlines()];assert len(parsed)==4 and receipt['stdout_sha256']==bound[str(raw)]
 for rep,r in enumerate(parsed):
  assert ck(r)==ck(item['case']) and r['validation']=='pass' and r['warmup'] is (rep==0) and r['repetition']==rep
  assert all(type(r[k]) is int and r[k]>0 for k in clocks);assert r['m']==r['n']*(16 if r['family']=='gnm_random' else 32)
  assert not any(v for e in r['phases'].values() for v in e.values()) and not any(r['work'].values())
  key=(*ck(r),item['policy'],rep);assert key not in by;by[key]=r
  rows.append(dict(r,policy=item['policy'],variant=item['variant'],case_index=cases.index(item['case'])))
assert len(rows)==192 and set(by)=={(*k,p,r) for k in wanted for p in policies for r in range(4)}
assert rows==json.loads(read(folder/'all_raw_rows.json',m['output_sha256']['all_raw_rows.json']))
phase_points=list(csv.DictReader(read(OUT/'all-points.csv',phase['outputs_sha256']['all-points.csv']).splitlines()))
ident={(x['family'],int(x['n']),int(x['graph_seed']),int(x['sampling_seed'])):tuple(int(x[k]) for k in ('m','input_fingerprint','topology_fingerprint')) for x in phase_points}
points=[];index={}
for k in sorted(wanted):
 for p in policies:
  for clock in clocks:
   a=[by[(*k,p,r)] for r in range(4)];assert all(tuple(x[q] for q in ('m','input_fingerprint','topology_fingerprint'))==ident[k] for x in a)
   t=sorted(x[clock] for x in a[1:]);N=a[0]['n']+a[0]['m'];med=t[1];rate=F(med,N)
   row={q:a[0][q] for q in ('family','n','m','graph_seed','sampling_seed','input_fingerprint','topology_fingerprint')};row.update(policy=p,clock=clock,N=N,observations=3,minimum_ns=t[0],median_ns=med,maximum_ns=t[-1],median_ns_per_N=float(rate),median_ns_per_N_exact=str(rate))
   points.append(row);index[(*k,p,clock)]=row
exported=list(csv.DictReader(read(folder/'times.csv',m['output_sha256']['times.csv']).splitlines()));assert len(exported)==96
for r in exported:
 x=index[(r['family'],int(r['n']),int(r['graph_seed']),int(r['sampling_seed']),r['policy'],r['clock'])]
 assert int(r['median_ns'])==x['median_ns'] and float(r['median_ns_per_N'])==x['median_ns_per_N']
end=[]
for f in families:
 for g in graphs:
  for p in policies:
   for clock in clocks:
    for low in sizes[:2]:
     a,b=(index[(f,n,g,3001,p,clock)] for n in (low,sizes[-1]));ratio=F(b['median_ns_per_N_exact'])/F(a['median_ns_per_N_exact'])
     end.append(dict(family=f,graph_seed=g,sampling_seed=3001,policy=p,clock=clock,smallest_n=low,largest_n=sizes[-1],smallest_N=a['N'],largest_N=b['N'],low_ns_per_N=a['median_ns_per_N'],high_ns_per_N=b['median_ns_per_N'],time_per_N_growth=float(ratio),time_per_N_growth_exact=str(ratio)))
assert len(points)==96 and len(end)==48
save('native-timing-points.csv',points);save('native-timing-endpoints.csv',end)
for p,h in bound.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
record=dict(schema='kkt_prefix_native_scaling_v1',validation='pass',native_execution=False,experiment_imports=False,raw_rows=192,points=96,endpoints=48,input_sha256=bound,clock_note='Uninstrumented native elapsed and processCPU separately; medianof3timedcalls; theseare notphase means',scope='Selected raw/hash/arithmetic audit, not full native-gate revalidation',outputs_sha256={n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in ('native-timing-points.csv','native-timing-endpoints.csv')})
(OUT/'native-timing-analysis.json').write_text(json.dumps(record,indent=2)+'\n')
for f in families:
 for g in graphs:
  print(f,g,[(p,clock,low,round(next(r['time_per_N_growth'] for r in end if r['family']==f and r['graph_seed']==g and r['policy']==p and r['clock']==clock and r['smallest_n']==low),4)) for low in (16384,1024) for p in policies for clock in clocks])
