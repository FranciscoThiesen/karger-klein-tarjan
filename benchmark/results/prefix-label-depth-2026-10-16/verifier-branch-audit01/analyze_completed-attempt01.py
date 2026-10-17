#!/usr/bin/env python3
"""Small independent arithmetic on completed work/phase only; no experiment imports."""
from pathlib import Path
from fractions import Fraction
import csv,hashlib,json
ROOT=Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
BASE=ROOT/'benchmark/results/prefix-label-depth-2026-10-16'
OUT=Path('/tmp/kkt-verifier-arc-audit')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bound={}
def read(p):
 p=Path(p); h=sha(p); v=json.loads(p.read_text()); assert sha(p)==h; bound[str(p)]=h; return v
def rows(item,cap):
 p=Path(item['stdout']);h=sha(p);assert cap['bound_sha256'][str(p)]==h
 rs=[json.loads(s) for s in p.read_text().splitlines()];assert len(rs)==item['rows'];assert sha(p)==h;bound[str(p)]=h
 for i,r in enumerate(rs):
  assert r['validation']=='pass' and r['schema']=='kkt_scaling_diagnostic_v1' and r['repetition']==i and r['warmup'] is (i==0)
  assert all(r[k]==v and type(r[k]) is type(v) for k,v in item['case'].items())
 return rs
def key(r):return tuple(r[k] for k in ('family','n','graph_seed','sampling_seed'))
def exact(row,name,x):row[name+'_exact']=str(x);row[name]=float(x)
def writecsv(name,rs):
 with (OUT/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
c=read(BASE/'full-work01/capture.json');assert c['schema']=='kkt_prefix_full_work_v1' and c['validation']=='pass' and c['native_process_may_still_be_running'] is False
p=read(BASE/'phase01/capture.json');assert p['schema']=='kkt_prefix_capture_v1' and p['mode']=='phase' and p['validation']=='pass' and p['native_process_may_still_be_running'] is False
assert c['build_record_sha256']==p['build_record_sha256']
for name in ('verifier/verifier_v2.cpp','verifier/experimental_compressed_queries.hpp','common/phase_stats.hpp','kkt/kkt.cpp'):
 path=ROOT/name;h=sha(path);assert c['bound_sha256'][str(path)]==h;bound[str(path)]=h
raw={}
for item in c['captures']:
 rs=rows(item,c);k=key(rs[0]);pk=(k,item['policy']);assert pk not in raw;raw[pk]=rs
 assert len(rs)==2 and rs[0]['work']==rs[1]['work'] and len(rs[0]['work'])==65
 assert all(type(v)is int and 0<=v<2**64 for v in rs[0]['work'].values())
expected={(f,2**s,g,3001) for f in ('leaf_hierarchy4','leaf_shuffled4','gnm_random') for s in range(10,21) for g in (19000013,19000043)}
assert set(raw)=={(k,policy) for k in expected for policy in ('reference','prefix')} and len(c['captures'])==132
work=[];by={}
for k in sorted(expected):
 a,b=raw[(k,'reference')],raw[(k,'prefix')]
 for x,y in zip(a,b):
  assert all(x[t]==y[t] for t in ('n','m','input_fingerprint','topology_fingerprint'))
  for field,value in x['work'].items():
   extra=3*x['work']['lca_vertices'] if field=='initialized_slots' else 2*x['work']['lca_vertices'] if field=='lca_block_scan_visits' else 0
   assert y['work'][field]==value+extra
 r=b[1];w=r['work'];N=r['n']+r['m'];A=w['verifier_arc_visits'];L=w['verifier_calls'];V=w['verifier_vertices'];F=w['verifier_forest_edges'];C=w['verifier_components'];T=w['verifier_tree_calls'];FB=w['fbt_output_vertices'];M=w['verifier_edges'];Mt=w['verifier_tree_edges']
 assert w['kkt_calls']==2*L+1 and w['sampling_calls']==L
 assert w['verifier_tree_vertices']-T==F and w['fbt_calls']==T and w['lca_calls']==T
 # Compressed path construction and answer allocation each visit every FBT vertex.
 vp=w['verifier_vertex_visits']-2*FB;assert A%2==0;Fd=A//2
 assert vp>=0 and (vp+Fd)%3==0;Vd=(vp+Fd)//3;Cd=Vd-Fd
 # KKT enters verifier only with n>=2 and a nonempty query graph.
 # Empty sampled forests contribute V but neither F nor C.
 Ve=V-F-C;assert Ve>=0
 De=L-C+Cd
 # Here all nonzero Ve are exactly two: hence one empty early-return call.
 assert Ve in (0,2);E=Ve//2;D=De-E;Lc=L-D-E
 assert 0<=D<=L and 0<=Lc<=L and 0<=Vd<=V and (A>0)==(D>0)
 assert w['verifier_tree_vertices']==V-Ve-(C-T)
 # R is exactly disconnected query-graph scan plus its within-component output scan.
 R=w['verifier_edge_visits']-2*(FB-T)-2*Mt-A
 assert R>=0 and (R>0)==(D>0)
 Md=None if E else (R+M-Mt)//2
 if not E:
  assert (R+M-Mt)%2==0 and 0<=Md<=M and 0<=R-Md<=Md
 Td=T-Lc;assert Td==D # All observed nonempty disconnected forests have one nontrivial component.
 row=dict(family=k[0],n=k[1],m=r['m'],N=N,graph_seed=k[2],sampling_seed=k[3],input_fingerprint=r['input_fingerprint'],topology_fingerprint=r['topology_fingerprint'],verifier_calls=L,connected_tree_calls=Lc,disconnected_forest_calls=D,empty_forest_calls=E,verifier_vertices=V,verifier_forest_edges=F,verifier_components=C,verifier_tree_calls=T,verifier_tree_vertices=w['verifier_tree_vertices'],verifier_arc_visits=A,disconnected_vertices=Vd,disconnected_forest_edges=Fd,disconnected_components=Cd,disconnected_nontrivial_components=Td,isolated_forest_vertices=C-T,empty_forest_vertices=Ve,verifier_query_edges=M,tree_query_edges=Mt,disconnected_query_edges='' if Md is None else Md,disconnected_query_edges_lower=(R+1)//2 if Md is None else Md,disconnected_query_edges_upper=min(R,M) if Md is None else Md,disconnected_scan_plus_remap_edges=R)
 exact(row,'arc_visits_per_N',Fraction(A,N));exact(row,'disconnected_vertices_per_N',Fraction(Vd,N));exact(row,'partition_scan_plus_remap_per_N',Fraction(R,N))
 exact(row,'arc_share_of_twice_verifier_forest',Fraction(A,2*F))
 work.append(row);by[k]=row
writecsv('all-66-work.csv',work)
phase=[];rawphase=[];seen=set()
for item in p['captures']:
 rs=rows(item,p);k=key(rs[0]);policy=item['policy'];assert (k,policy) not in seen;seen.add((k,policy));w=by[k];N=w['N']
 for r in rs:
  assert all(r[t]==w[t] for t in ('m','input_fingerprint','topology_fingerprint'))
  assert r['phases']['partition']['calls']==w['verifier_calls']
  assert r['phases']['tree_setup']['calls']==2*w['verifier_tree_calls']
  assert r['phases']['query_gather']['calls']==w['verifier_tree_calls']
  assert r['phases']['fbt']['calls']==w['verifier_tree_calls']
  assert r['phases']['lca_build']['calls']==(2 if policy=='prefix' else 1)*w['verifier_tree_calls']
  z={t:r[t] for t in ('family','n','m','graph_seed','sampling_seed','repetition','warmup')};z.update(policy=policy,N=N,partition_ns=r['phases']['partition']['wall_ns'],total_wall_ns=r['wall_ns'],partition_calls=r['phases']['partition']['calls']);rawphase.append(z)
 timed=rs[1:];assert len(timed)==3
 part=sum(r['phases']['partition']['wall_ns'] for r in timed);total=sum(r['wall_ns'] for r in timed)
 row={t:w[t] for t in ('family','n','m','N','graph_seed','sampling_seed','connected_tree_calls','disconnected_forest_calls','empty_forest_calls')};row.update(policy=policy,partition_sum_ns=part,total_wall_sum_ns=total,timed_calls=3)
 exact(row,'mean_partition_ns_per_N',Fraction(part,3*N));exact(row,'partition_share_of_mean_total',Fraction(part,total))
 exact(row,'minimum_trial_partition_share',min(Fraction(r['phases']['partition']['wall_ns'],r['wall_ns']) for r in timed));exact(row,'maximum_trial_partition_share',max(Fraction(r['phases']['partition']['wall_ns'],r['wall_ns']) for r in timed))
 phase.append(row)
assert seen=={(k,policy) for k in expected if k[1] in (1024,16384,262144,1048576) for policy in ('reference','prefix')} and len(phase)==48
writecsv('all-48-policy-phase.csv',phase);writecsv('all-192-phase-calls.csv',rawphase)
endpoints=[]
for f in ('leaf_hierarchy4','leaf_shuffled4','gnm_random'):
 for g in (19000013,19000043):
  low=by[(f,16384,g,3001)];high=by[(f,1048576,g,3001)];a=Fraction(low['arc_visits_per_N_exact']);b=Fraction(high['arc_visits_per_N_exact'])
  lo=next(r for r in phase if r['family']==f and r['graph_seed']==g and r['n']==16384 and r['policy']=='prefix');hi=next(r for r in phase if r['family']==f and r['graph_seed']==g and r['n']==1048576 and r['policy']=='prefix')
  row=dict(family=f,graph_seed=g,arc_growth_exact=str(b/a) if a else 'undefined_zero_baseline',arc_growth=float(b/a) if a else '',partition_mean_per_N_growth_exact=str(Fraction(hi['mean_partition_ns_per_N_exact'])/Fraction(lo['mean_partition_ns_per_N_exact'])))
  row['partition_mean_per_N_growth']=float(Fraction(row['partition_mean_per_N_growth_exact']));endpoints.append(row)
writecsv('16k-to-1m-endpoints.csv',endpoints)
assert all(sha(path)==h for path,h in bound.items())
record=dict(schema='kkt_verifier_arc_completed_scalar_audit_v1',validation='pass',scope='Independent scalar/source audit of already-completed captures; not an owned-capture revalidation or timing experiment.',inputs_sha256=bound,script_sha256=sha(__file__),tables={'work':len(work),'policy_phase':len(phase),'phase_calls':len(rawphase),'endpoints':len(endpoints)},output_sha256={p.name:sha(p) for p in OUT.glob('*.csv')},empty_cases=[{k:r[k] for k in ('family','n','graph_seed','empty_forest_calls','empty_forest_vertices','disconnected_forest_calls')} for r in work if r['empty_forest_calls']],execution=dict(experiment_imports=False,native=False,partial_google_reads=False))
(OUT/'audit.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'tables':record['tables'],'empty_cases':record['empty_cases'],'endpoints':endpoints,'largest_hierarchy':[r for r in work if r['family']=='leaf_hierarchy4' and r['n']==1048576]},indent=2))
