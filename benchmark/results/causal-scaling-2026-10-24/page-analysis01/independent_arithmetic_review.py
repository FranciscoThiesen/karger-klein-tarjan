import csv,hashlib,json
from fractions import Fraction as F
from pathlib import Path
P=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/results/causal-scaling-2026-10-24/page-analysis01')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((P/'analysis.json').read_text()); C=Path(a['capture'])
assert a['validation']=='pass'
for path,digest in a['input_sha256'].items():assert sha(path)==digest,path
for name,digest in a['output_sha256'].items():assert sha(P/name)==digest,name
fields='user_time_mach system_time_mach instructions cycles user_ptime_mach system_ptime_mach pinstructions pcycles'.split()
counts={'raw_cells':0,'exact_and_float_metric_cells':0,'aggregate_sum_cells':0}
def q(n,d):return F(n,d) if d else None
def metric(t):
 i,c,l,cp,w=t['instructions'],t['cycles'],t['target_loads'],t['cpu_ns'],t['wall_ns']
 u,s,pu,ps=[t[k] for k in ('user_time_mach','system_time_mach','user_ptime_mach','system_ptime_mach')]
 ns=F((u+s)*t['timebase_numer'],t['timebase_denom'])
 return dict(instructions_per_load=q(i,l),cycles_per_load=q(c,l),cycles_per_instruction=q(c,i),cpu_ns_per_load=q(cp,l),wall_ns_per_load=q(w,l),task_ns_per_load=ns/l,cycles_per_cpu_ns=q(c,cp),cycles_per_task_ns=q(c,ns),p_instruction_share=q(t['pinstructions'],i),p_cycle_share=q(t['pcycles'],c),p_time_share=q(pu+ps,u+s),system_time_share=q(s,u+s),system_ptime_share=q(ps,s),user_ptime_share=q(pu,u),cpu_to_wall_ratio=q(cp,w),task_minus_cpu_ns=ns-cp)
def check(r,k,x):
 assert r[k+'_exact']==('' if x is None else str(x)),(k,r[k+'_exact'],x)
 assert (r[k]=='' if x is None else float(r[k])==float(x)),k
 counts['exact_and_float_metric_cells']+=2
raw={};metadata={}
for file in sorted((C/'children').glob('*.stdout')):
 rr=[json.loads(x) for x in file.read_text().splitlines()];m=rr[0]
 metadata[file.stem]=m
 assert len(rr)==11
 assert (m['geometry']['cache_line_bytes'],m['geometry']['getpagesize_bytes'])==(128,16384)
 for r in rr[1:]:
  assert r['validation']==r['oracle']=='pass'
  k=r['active_lines'];mode=r['mode'];f=lambda v:32*v if mode=='dense' else 4096*v+32*((17*v)%128)
  assert r['active_pages']==(k//128 if mode=='dense' else k)
  assert r['address_span_bytes']==4*f(k-1)+128
  assert r['checksum']==r['target_loads']//k*sum(f(v) for v in range(k))
  assert r['target_loads']%k==0 and r['tails']==[r['head']]+[0]*7
  assert r['warm_touch_checksum']==sum(f(v) for v in range(k)) and r['warm_touch_loads']==k
  assert r['mode']==(['dense','sparse'][r['mode_position']] if r['round']<0 else ['dense','sparse'][(r['mode_position']+r['round']%2)%2])
  o=r['rusage'];b,e=o['before'],o['after'];t={k:e[k]-b[k] for k in fields}
  t.update({k:r[k] for k in ('target_loads','cpu_ns','wall_ns')});t.update({k:o[k] for k in ('timebase_numer','timebase_denom')})
  raw[file.stem,r['position']]=(r,t)
assert len(raw)==80 and len(metadata)==8
calls=list(csv.DictReader((P/'calls.csv').open()));agg=list(csv.DictReader((P/'aggregates.csv').open()));pairs=list(csv.DictReader((P/'pairs.csv').open()));rounds=list(csv.DictReader((P/'round_pairs.csv').open()))
assert (len(calls),len(agg),len(pairs),len(rounds))==(80,16,8,40)
groups={};roundgroups={}
for r in calls:
 source,t=raw[r['label'],int(r['position'])]
 for k in fields+['target_loads','cpu_ns','wall_ns','timebase_numer','timebase_denom']:
  assert int(r[k])==t[k];counts['raw_cells']+=1
 for k in fields:
  for side in ('before','after'):assert int(r[side+'_'+k])==source['rusage'][side][k];counts['raw_cells']+=1
 for k,v in metric(t).items():check(r,k,v)
 key=(int(r['seed']),int(r['active_lines']),r['mode']);rn=int(r['round'])
 roundgroups[key+(rn,)]=t
 if rn>=0:groups.setdefault(key,[]).append(t)
 assert (r['warmup']=='True')==(rn<0)
assert sum(r['warmup']=='True' for r in calls)==16
sums={}
for r in agg:
 key=(int(r['seed']),int(r['active_lines']),r['mode']);ts=groups[key];assert len(ts)==4
 s={k:sum(t[k] for t in ts) for k in fields+['target_loads','cpu_ns','wall_ns']}
 s.update(timebase_numer=ts[0]['timebase_numer'],timebase_denom=ts[0]['timebase_denom']);sums[key]=s
 for k,v in s.items():assert int(r[k])==v;counts['aggregate_sum_cells']+=1
 for k,v in metric(s).items():
  check(r,k,v);vs=[metric(t)[k] for t in ts];vs=[x for x in vs if x is not None]
  check(r,k+'_min',min(vs) if vs else None);check(r,k+'_max',max(vs) if vs else None)
  assert int(r[k+'_defined_calls'])==len(vs);counts['aggregate_sum_cells']+=1
for table in (pairs,rounds):
 for r in table:
  base=(int(r['seed']),int(r['active_lines']))
  ts=[sums[base+(mode,)] if table is pairs else roundgroups[base+(mode,int(r['round']))] for mode in ('dense','sparse')]
  d,s=map(metric,ts)
  for k in ('instructions_per_load','cycles_per_load','cycles_per_instruction','cpu_ns_per_load','wall_ns_per_load','task_ns_per_load','cycles_per_cpu_ns','cycles_per_task_ns'):check(r,'sparse_over_dense_'+k,s[k]/d[k] if d[k] else None)
result=dict(validation='pass',scope='Independent direct raw integer/Fraction arithmetic and source read; no experiment imports/native execution; not a second full lifecycle replay.',analysis_sha256=sha(P/'analysis.json'),analysis_source_sha256=a['analysis_source_sha256'],review_source_sha256=sha(__file__),counts=counts,calls=80,warmups=16,measured_calls=64,aggregates=16,pairs=8,round_pairs=40,input_bindings_checked=len(a['input_sha256']),output_sha256=a['output_sha256'],scientific_limit='Same emitted dependent chase and K active lines; changing placement changes pages, span, cache indexing and possible prefetch behavior. Neither hardware TLB misses nor cache misses measured; not a pure TLB or full-KKT causal estimate.')
(P/'INDEPENDENT_ARITHMETIC_REVIEW.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
print('PAIRS',[(r['seed'],r['active_lines'],r['sparse_over_dense_instructions_per_load'],r['sparse_over_dense_cycles_per_load'],r['sparse_over_dense_cpu_ns_per_load']) for r in pairs])
