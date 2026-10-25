"""Independent raw-library CPU window audit; Python stdlib only."""
import csv
from collections import Counter,defaultdict
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
ROOT=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds')
BASE=ROOT/'benchmark/results/causal-google-2026-10-24'
OUT=Path(__file__).resolve().parent
MODELS=('(1)','lgN','N','NlgN','N^2','N^3')
SIZES=tuple(2**i for i in range(10,21))
BOUND={}
def need(x,why):
 if not x:raise AssertionError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def raw(p):
 p=Path(p).resolve();b=p.read_bytes();BOUND[str(p)]=digest(b);return b
def read(p):return json.loads(raw(p))
def pin(p,h):need(digest(raw(p))==h,'hash mismatch '+str(p))
def close(a,b,why):need(math.isclose(a,b,rel_tol=2e-10,abs_tol=1e-12),why)
def csv_bytes(rows,columns):
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=columns,lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode()
def model_g(name,n):
 if name=='(1)':return 1.0
 if name=='lgN':return 1.44269504088896340736*math.log(float(n))
 if name=='N':return float(n)
 if name=='NlgN':return 1.44269504088896340736*n*math.log(float(n))
 return math.pow(n,{'N^2':2,'N^3':3}[name])
def regress(points,name):
 g=[model_g(name,n) for n,t in points]
 coef=sum(t*x for (n,t),x in zip(points,g))/sum(x*x for x in g)
 errors=[math.pow(t-coef*x,2) for (n,t),x in zip(points,g)]
 sse=sum(errors);mean=sum(t for n,t in points)/len(points)
 return {'model':name,'coefficient':coef,'sse':sse,'rms':math.sqrt(sse/len(points))/mean}

capture=read(BASE/'capture02/capture.json');analysis=read(BASE/'analysis02/analysis.json');window=read(BASE/'window-sensitivity02/analysis.json')
need(capture['validation']==analysis['validation']==window['validation']=='pass','completed artifacts')
need(capture['schema']=='kkt_causal_google_capture_v1' and capture['children']==12 and capture['rows']==1188,'complete capture')
pin(BASE/'capture02/capture.json',analysis['capture_sha256']);pin(BASE/'analysis02/analysis.json',window['analysis_sha256'])
for path,h in window['input_sha256'].items():pin(path,h)
for name,h in window['output_sha256'].items():pin(BASE/'window-sensitivity02'/name,h)
for name,h in analysis['output_sha256'].items():pin(BASE/'analysis02'/name,h)
# Enumerate by length independently, then sort into the exported stable endpoint order.
intervals=sorted((lo,lo+length-1) for length in range(5,12) for lo in range(12-length))
need(len(intervals)==28 and Counter(hi-lo+1 for lo,hi in intervals)=={5:7,6:6,7:5,8:4,9:3,10:2,11:1},'fixed interval enumeration')
need(window['windows']==[{'index':i,'lower_n':SIZES[lo],'upper_n':SIZES[hi],'sizes':hi-lo+1} for i,(lo,hi) in enumerate(intervals)],'declared windows')
fits=[];choices=[];curves=[];raw_points=[];all_counts=Counter();by_window=defaultdict(Counter)
for ci,curve in enumerate(capture['curves']):
 need(curve['index']==ci,'curve index');spec=curve['spec'];identity=dict(curve_index=ci,**spec)
 pin(curve['benchmark_json'],curve['benchmark_sha256']);doc=read(curve['benchmark_json'])
 reports=doc['benchmarks'];need(len(reports)==68,'68 library reports')
 data=[r for r in reports if r['run_type']=='iteration'];need(len(data)==33,'33 callback points')
 big=next(r for r in reports if r.get('aggregate_name')=='BigO');actual_rms=next(r for r in reports if r.get('aggregate_name')=='RMS')['rms']
 need(big['time_unit']=='ns' and big['big_o'] in MODELS,'actual coefficient unit/model')
 expected_n=SIZES if spec['size_order']=='ascending' else SIZES[::-1];points=[];means=defaultdict(list)
 for r,(n,rep) in zip(data,[(n,j) for n in expected_n for j in range(3)]):
  m=(16 if spec['family']=='gnm_random' else 32)*n;N=n+m
  need(r['vertices']==n and r['edges']==m and r['graph_seed']==spec['graph_seed'] and r['sampling_seed']==3001 and r['repetition_index']==rep and r['iterations']==2 and r['time_unit']=='ms','raw callback identity')
  # JSON ms -> original library fitting seconds, preserving report order.
  seconds=r['cpu_time']*0.001;need(seconds>0 and math.isfinite(seconds),'positive CPU')
  points.append((n,N,rep,seconds));means[n].append(r['cpu_time']*1e6)
  raw_points.append(dict(identity,n=n,m=m,N=N,invocation=rep,library_cpu_ms=r['cpu_time'],library_cpu_seconds=seconds))
 need(len(points)==33,'callback count')
 curve_counts=Counter();curve_upper=None
 for wi,(lo,hi) in enumerate(intervals):
  subset=[(N,t) for n,N,rep,t in points if SIZES[lo]<=n<=SIZES[hi]];count=hi-lo+1;need(len(subset)==3*count,'window count')
  options=[regress(subset,name) for name in MODELS]
  winner=options[0]
  for option in options[1:]:
   if option['rms']<winner['rms']:winner=option
  full=(lo,hi)==(0,10)
  if full:
   need(winner['model']==big['big_o'],'actual full11 selected model')
   close(winner['coefficient']*1e9,big['cpu_coefficient'],'actual coefficient');close(winner['rms'],actual_rms,'actual RMS')
  denom=sum(N*N for N,t in subset);largest=(17 if spec['family']=='gnm_random' else 33)*SIZES[hi]
  weight=Fraction(3*largest**2,denom);top2=Fraction(3*(largest**2+(largest//2)**2),denom)
  need(weight==Fraction(4**(count-1),sum(4**j for j in range(count))),'finite geometric largest weight')
  linear=options[2];weighted=sum((N*N/denom)*(t/N) for N,t in subset);close(weighted,linear['coefficient'],'linear weight identity')
  base=dict(identity,clock='library_process_cpu',window_index=wi,lower_size_index=lo,upper_size_index=hi,lower_n=SIZES[lo],upper_n=SIZES[hi],lower_N=(17 if spec['family']=='gnm_random' else 33)*SIZES[lo],upper_N=largest,distinct_sizes=count,observations=len(subset),actual_full11_selected_model=big['big_o'],full11_window=full,scope='Offline window reconstruction; actual full11 label is never replaced.')
  choice=dict(base,window_best_model=winner['model'],best_normalized_rms=winner['rms'],linear_coefficient_ns_per_N=linear['coefficient']*1e9,weighted_mean_time_per_N_ns=weighted*1e9,largest_size_linear_weight=float(weight),largest_size_linear_weight_exact=str(weight),two_largest_sizes_linear_weight=float(top2),two_largest_sizes_linear_weight_exact=str(top2))
  for o in options:
   fits.append(dict(base,model=o['model'],coefficient_ns=o['coefficient']*1e9,squared_residual_sum_ns2=o['sse']*1e18,normalized_rms=o['rms'],normalized_rms_percent=100*o['rms'],best_in_this_window=o['model']==winner['model']))
   choice[o['model']+'_normalized_rms']=o['rms']
  choices.append(choice);all_counts[winner['model']]+=1;by_window[wi][winner['model']]+=1;curve_counts[winner['model']]+=1
  if (lo,hi)==(6,10):curve_upper=choice
 normalized={n:(sum(vals)/3)/((17 if spec['family']=='gnm_random' else 33)*n) for n,vals in means.items()}
 curves.append(dict(identity,actual_full11_model=big['big_o'],all_window_counts={m:curve_counts[m] for m in MODELS},largest_five_choice=curve_upper['window_best_model'],largest_five_N_rms=curve_upper['N_normalized_rms'],largest_five_NlgN_rms=curve_upper['NlgN_normalized_rms'],largest_five_N_over_NlgN_rms=curve_upper['N_normalized_rms']/curve_upper['NlgN_normalized_rms'],largest_five_time_per_N_growth=normalized[SIZES[-1]]/normalized[SIZES[6]],largest_five_time_per_N_min=min(normalized[n] for n in SIZES[6:]),largest_five_time_per_N_max=max(normalized[n] for n in SIZES[6:]),time_per_N_by_size={str(n):normalized[n] for n in SIZES}))
need(len(fits)==2016 and len(choices)==336 and len(raw_points)==396,'all cells')
checks={}
for name,rows in [('model_fits.csv',fits),('window_choices.csv',choices)]:
 original=raw(BASE/'window-sensitivity02'/name);reader=csv.DictReader(io.StringIO(original.decode()));old=list(reader);header=reader.fieldnames
 need(len(old)==len(rows) and all(set(x)==set(header) for x in rows),'CSV shape')
 payload=csv_bytes(rows,header)
 if payload!=original:
  ours=list(csv.DictReader(io.StringIO(payload.decode())))
  for i,(a,b) in enumerate(zip(ours,old)):
   for k in header:need(a[k]==b[k],f'{name} row{i} {k}: {a[k]} != {b[k]}')
  raise AssertionError('serialization '+name)
 (OUT/('recomputed-'+name)).write_bytes(payload);checks[name]=dict(rows=len(rows),columns=len(header),cells=len(rows)*len(header),sha256=digest(payload))
(OUT/'raw-library-cpu-observations.csv').write_bytes(csv_bytes(raw_points,list(raw_points[0])))
window_counts=[dict(window_index=i,lower_n=SIZES[lo],upper_n=SIZES[hi],sizes=hi-lo+1,**{m:by_window[i][m] for m in MODELS}) for i,(lo,hi) in enumerate(intervals)]
(OUT/'window-choice-counts.csv').write_bytes(csv_bytes(window_counts,list(window_counts[0])))
full_w=Fraction(4**10,sum(4**j for j in range(11)));full_two=Fraction(4**10+4**9,sum(4**j for j in range(11)))
need(window['full11_largest_weight_exact']==str(full_w) and window['full11_two_largest_weight_exact']==str(full_two),'summary weights')
for path,h in BOUND.items():need(digest(Path(path).read_bytes())==h,'final input drift '+path)
result={'schema':'kkt_google_window_independent_raw_audit_v1','validation':'pass','auditor_sha256':digest(Path(__file__).read_bytes()),'source':'396 original library process-CPU callback reports; no analyzer or library module imports.','table_checks':checks,'csv_cells_checked':sum(r['cells'] for r in checks.values()),'curve_count':12,'windows_per_curve':28,'fits':2016,'choices':336,'actual_full11_joins':12,'full11_largest_weight_exact':str(full_w),'full11_two_largest_weight_exact':str(full_two),'all_window_choice_counts':{m:all_counts[m] for m in MODELS},'window_choice_counts':window_counts,'curves':curves,'inputs_sha256':BOUND,'limitations':['All 28 overlapping windows retained; model counts are not independent votes.','No refitting of a selected favorable interval; largest-five window is the predefined uppermost contiguous five-size window.','CPU/N endpoint growth and finite model scores do not prove or refute asymptotic linearity or a hardware plateau outside these sizes.','Main capture/ownership/native-certificate audit is separate; this is raw library CPU arithmetic and exact export verification.','No native execution, fixture generation, experiment imports or rendering.']}
(OUT/'AUDIT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:result[k] for k in ('validation','csv_cells_checked','all_window_choice_counts','actual_full11_joins')}));print(json.dumps(curves,indent=2))
