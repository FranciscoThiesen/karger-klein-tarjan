from pathlib import Path
from fractions import Fraction as F
import csv, hashlib, json, math

OUT = Path('/private/tmp/kkt-prefix-retired-fit-review01')
FIT = Path('/private/tmp/kkt-prefix-retired-fit01')
BASE = Path('/private/tmp/kkt-prefix-rusage-analysis01')
bound = {}
def read(p):
    p = Path(p).resolve(); b = p.read_bytes()
    h = hashlib.sha256(b).hexdigest()
    assert str(p) not in bound or bound[str(p)] == h
    bound[str(p)] = h
    return b
def js(p): return json.loads(read(p))
def rows(p): return list(csv.DictReader(read(p).decode().splitlines()))
def close(a, b): assert math.isclose(float(a), float(b), rel_tol=3e-10, abs_tol=1e-18), (a,b)
proof = js(FIT/'analysis.json')
for p,h in proof['input_sha256'].items():
    read(p); assert bound[str(Path(p).resolve())] == h
for name,h in proof['output_sha256'].items():
    read(FIT/name); assert bound[str((FIT/name).resolve())] == h
cap = js('/private/tmp/kkt-prefix-rusage-capture01/capture.json')
calls = {(int(r['case_index']),int(r['repetition'])):r for r in rows(BASE/'calls.csv')}
assert len(calls)==72
metrics = ('instructions','cycles','cpu_ns','wall_ns')
raw = {}; raw_rows=0
identity=('family','n','m','graph_seed','sampling_seed','input_fingerprint','topology_fingerprint')
for entry in cap['captures']:
    b=read(entry['stdout']); assert hashlib.sha256(b).hexdigest()==entry['stdout_sha256']
    rr=[json.loads(x) for x in b.splitlines()]
    assert len(rr)==3
    for rep,r in enumerate(rr):
        c=calls[entry['index'],rep]
        assert r['warmup']==(rep==0) and c['warmup']==str(rep==0)
        assert all(str(r[k])==c[k] for k in identity)
        vals={m:r[m] if m.endswith('_ns') else r['rusage']['after'][m]-r['rusage']['before'][m] for m in metrics}
        assert all(v>0 and v==int(c[m]) for m,v in vals.items())
        assert int(c['N'])==r['n']+r['m']
        raw[r['family'],r['graph_seed'],r['n'],rep]=(r['n']+r['m'],vals,r)
        raw_rows+=1
families=('leaf_hierarchy4','leaf_shuffled4','gnm_random'); seeds=(19000013,19000043)
sizes=(1024,16384,262144,1048576); models=('(1)','lgN','N','NlgN','N^2','N^3')
assert set(raw)=={(f,g,n,r) for f in families for g in seeds for n in sizes for r in range(3)}
case=rows(BASE/'cases.csv'); assert len(case)==24
for r in case:
    f,g,n=r['family'],int(r['graph_seed']),int(r['n'])
    for m in metrics:
        assert sum(raw[f,g,n,k][1][m] for k in (1,2))==int(r['sum_'+m])
        for k in (1,2): assert raw[f,g,n,k][1][m]==int(r[m+'_repeat_'+str(k)])
def x(model,n):
    if model=='lgN': return 1.44269504088896340736*math.log(n)
    if model=='NlgN': return 1.44269504088896340736*n*math.log(n)
    return F(n**{'(1)':0,'N':1,'N^2':2,'N^3':3}[model])
def points(f,g,interval,aggregation,metric):
    ns=sizes if interval=='1K_to_1M' else sizes[1:]
    ns=sorted(ns,reverse=g==seeds[1]); out=[]
    for n in ns:
        N=raw[f,g,n,1][0]; yy=[raw[f,g,n,k][1][metric] for k in (1,2)]
        out.extend((n,N,F(v),k) for k,v in enumerate(yy,1)) if aggregation=='measured_calls' else out.append((n,N,F(sum(yy),2),''))
    return out
calculated={}; exact=0
fitrows=rows(FIT/'fits.csv'); assert len(fitrows)==576
for r in fitrows:
    key=(r['family'],int(r['graph_seed']),r['interval'],r['aggregation'],r['metric'],r['model'])
    assert key not in calculated
    pts=points(*key[:5]); xx=[x(key[-1],N) for n,N,y,rep in pts]; yy=[y for n,N,y,rep in pts]
    a=sum(v*y for v,y in zip(xx,yy))/sum(v*v for v in xx)
    sse=sum((y-a*v)**2 for v,y in zip(xx,yy)); rms2=sse*len(yy)/sum(yy)**2
    close(r['coefficient'],a); close(r['sse'],sse); close(r['normalized_rms'],math.sqrt(rms2)); close(r['normalized_rms_percent'],100*math.sqrt(rms2))
    assert int(r['observations'])==len(pts)
    if isinstance(a,F):
        assert F(r['coefficient_exact'])==a and F(r['sse_exact'])==sse and F(r['normalized_rms_squared_exact'])==rms2
        exact+=1
    calculated[key]=(a,sse,math.sqrt(rms2),pts)
choices=rows(FIT/'choices.csv'); assert len(choices)==96
win={}
for r in choices:
    key=(r['family'],int(r['graph_seed']),r['interval'],r['aggregation'],r['metric'])
    best=min(models,key=lambda m:calculated[key+(m,)][2])
    assert best==r['best_model']; close(r['best_normalized_rms_percent'],100*calculated[key+(best,)][2])
    for m in models: close(r[m+'_rms_percent'],100*calculated[key+(m,)][2])
    win.setdefault(r['metric'],{}).setdefault(best,0); win[r['metric']][best]+=1
res=rows(FIT/'residuals.csv'); assert len(res)==3024
for r in res:
    key=(r['family'],int(r['graph_seed']),r['interval'],r['aggregation'],r['metric'],r['model'])
    a,_,_,pts=calculated[key]
    match=[p for p in pts if p[0]==int(r['n']) and str(p[3])==r['repetition']]
    assert len(match)==1
    n,N,y,rep=match[0]; assert y==F(r['observed_exact'])
    prediction=a*x(key[-1],N); residual=y-prediction
    close(r['predicted'],prediction); close(r['residual'],residual); close(r['squared_residual'],residual**2)
ends=rows(FIT/'endpoints.csv'); assert len(ends)==12
for r in ends:
    f,g=r['family'],int(r['graph_seed']); lo=1024 if r['interval']=='1K_to_1M' else 16384; hi=1048576
    sums=lambda n,m:sum(raw[f,g,n,k][1][m] for k in (1,2))
    growth={m:F(sums(hi,m)*raw[f,g,lo,1][0],sums(lo,m)*raw[f,g,hi,1][0]) for m in metrics}
    for m,v in growth.items(): assert F(r[m+'_per_N_growth_exact'])==v; close(r[m+'_per_N_growth'],v)
    cpi=F(sums(hi,'cycles')*sums(lo,'instructions'),sums(lo,'cycles')*sums(hi,'instructions'))
    assert F(r['cycles_per_instruction_growth_exact'])==cpi and growth['cycles']==growth['instructions']*cpi
    close(r['cycles_per_instruction_growth'],cpi)
for p,h in bound.items(): assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
record={'validation':'pass','scope':'Independent source/formula and completed-data arithmetic; no experiment imports or native execution. Not native gate replay.',
        'raw_rows':raw_rows,'case_sum_rows':len(case),'fits':len(fitrows),'exact_polynomial_fits':exact,'choices':len(choices),'residuals':len(res),'endpoints':len(ends),'model_choice_counts':win,'input_sha256':bound}
(OUT/'REVIEW.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k!='input_sha256'},indent=2))
