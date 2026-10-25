"""Raw Google fit interpretation; stdlib only, no analyzer or workload imports."""
from pathlib import Path
from fractions import Fraction
import csv,hashlib,json,math
ROOT=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds')
BASE=ROOT/'benchmark/results/causal-google-2026-10-24'
OUT=Path(__file__).resolve().parent
FORMULA=Path('/Users/random_person/Desktop/kkt-benchmark-dependencies/google-benchmark-v1.5.2-attempt04/src/complexity.cc')
FORMULA_SHA='4ed74169a0db8eed8948448e9f70ce0d60cfa832db4f0afc7bdf6ed448d72b09'
BOUND={}
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(p):
 p=Path(p).resolve();b=p.read_bytes();BOUND[str(p)]=sha(b);return b
def read(p):return json.loads(raw(p))
def pin(p,h):assert sha(raw(p))==h,str(p)
def near(a,b):assert math.isclose(a,b,rel_tol=2e-10,abs_tol=1e-12),(a,b)
def g(N):return 1.44269504088896340736*N*math.log(float(N))
pin(FORMULA,FORMULA_SHA)
capture=read(BASE/'capture02/capture.json');assert capture['validation']=='pass' and capture['children']==12
records=[];details=[]
for i,c in enumerate(capture['curves']):
 assert c['index']==i;pin(c['benchmark_json'],c['benchmark_sha256']);doc=read(c['benchmark_json']);spec=c['spec']
 reports=doc['benchmarks'];iteration=[r for r in reports if r['run_type']=='iteration'];assert len(reports)==68 and len(iteration)==33
 big=next(r for r in reports if r.get('aggregate_name')=='BigO');rms=next(r for r in reports if r.get('aggregate_name')=='RMS')['rms']
 assert big['big_o']=='NlgN' and big['time_unit']=='ns'
 points=[]
 for r in iteration:
  assert r['time_unit']=='ms' and r['iterations']==2 and r['graph_seed']==spec['graph_seed'] and r['sampling_seed']==3001
  n=int(r['vertices']);m=int(r['edges']);assert m==n*(16 if spec['family']=='gnm_random' else 32)
  points.append((n,n+m,r['repetition_index'],r['cpu_time']*0.001))
 assert set(n for n,N,j,t in points)=={2**j for j in range(10,21)}
 assert all(sum(x[0]==2**j for x in points)==3 for j in range(10,21))
 # Through-origin fit in original internal seconds and callback order.
 coefficient=sum(t*g(N) for n,N,j,t in points)/sum(g(N)**2 for n,N,j,t in points)
 near(coefficient*1e9,big['cpu_coefficient'])
 residuals=[t-coefficient*g(N) for n,N,j,t in points]
 absolute_rms=math.sqrt(sum(e*e for e in residuals)/33)
 global_mean=sum(t for n,N,j,t in points)/33
 normalized=absolute_rms/global_mean;near(normalized,rms)
 small=[(N,t) for n,N,j,t in points if n==16384];assert len(small)==3 and len({N for N,t in small})==1
 N16=small[0][0];mean16=sum(t for N,t in small)/3
 # Prediction uses the exported actual Google coefficient, not an offline new fit.
 predicted_ns=big['cpu_coefficient']*g(N16)
 mean_ns=mean16*1e9
 relative=predicted_ns/mean_ns-1
 fweights=sum(N*N for n,N,j,t in points);largest=max(N for n,N,j,t in points)
 linear_top=Fraction(3*largest*largest,fweights);linear_two=Fraction(3*(largest*largest+(largest//2)**2),fweights)
 nonlinear_den=sum(g(N)**2 for n,N,j,t in points)
 nl_top=sum(g(N)**2 for n,N,j,t in points if N==largest)/nonlinear_den
 nl_two=sum(g(N)**2 for n,N,j,t in points if N in (largest,largest//2))/nonlinear_den
 # Contribution of this block's mean bias to normalized SSE, excluding within-size variance.
 block_bias=(mean16-coefficient*g(N16));bias_contribution=3*block_bias**2/(33*global_mean**2)
 record=dict(curve_index=i,**spec,N_16K=N16,actual_selected_model=big['big_o'],exported_coefficient_ns=big['cpu_coefficient'],mean_16K_cpu_ns=mean_ns,predicted_16K_cpu_ns=predicted_ns,overprediction_fraction=relative,overprediction_percent=100*relative,exported_global_normalized_rms=rms,reconstructed_global_normalized_rms=normalized,global_rms_percent=100*rms,global_mean_callback_cpu_ns=global_mean*1e9,absolute_global_rms_ns=absolute_rms*1e9,mean_16K_over_global_mean=mean16/global_mean,mean_bias_16K_normalized_SSE_contribution=bias_contribution,linear_largest_coefficient_weight_exact=str(linear_top),linear_two_largest_coefficient_weight_exact=str(linear_two),selected_NlgN_largest_coefficient_weight=nl_top,selected_NlgN_two_largest_coefficient_weight=nl_two)
 records.append(record)
 for (n,N,j,t),e in zip(points,residuals):details.append(dict(curve_index=i,**spec,n=n,N=N,invocation=j,library_cpu_seconds=t,prediction_seconds=coefficient*g(N),residual_seconds=e,relative_residual=e/t,global_normalized_residual=e/global_mean))
assert len(records)==12 and all(r['overprediction_fraction']>0 for r in records)
for p,h in BOUND.items():assert sha(Path(p).read_bytes())==h,p
for name,rows in [('calculations.csv',records),('residuals.csv',details)]:
 with (OUT/name).open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
result={'schema':'kkt_google_fit_interpretation_v1','validation':'pass','curve_count':12,'raw_callback_count':396,'overprediction_16K_percent_range':[min(r['overprediction_percent'] for r in records),max(r['overprediction_percent'] for r in records)],'global_normalized_RMS_percent_range':[min(r['global_rms_percent'] for r in records),max(r['global_rms_percent'] for r in records)],'linear_coefficient_largest_weight_exact':str(Fraction(4**10,sum(4**j for j in range(11)))),'linear_coefficient_two_largest_weight_exact':str(Fraction(4**10+4**9,sum(4**j for j in range(11)))),'NlgN_largest_coefficient_weight_range':[min(r['selected_NlgN_largest_coefficient_weight'] for r in records),max(r['selected_NlgN_largest_coefficient_weight'] for r in records)],'NlgN_two_largest_coefficient_weight_range':[min(r['selected_NlgN_two_largest_coefficient_weight'] for r in records),max(r['selected_NlgN_two_largest_coefficient_weight'] for r in records)],'inputs_sha256':BOUND,'derivation_sha256':sha(Path(__file__).read_bytes()),'outputs_sha256':{n:sha((OUT/n).read_bytes()) for n in ('calculations.csv','residuals.csv')},'records':records,'scope':'Raw actual selected-prefix Google CPU coefficient and callback reports, completed capture02 only; no imports, native commands or existing artifact changes.'}
(OUT/'CALCULATIONS.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:result[k] for k in ('validation','overprediction_16K_percent_range','global_normalized_RMS_percent_range','NlgN_largest_coefficient_weight_range','NlgN_two_largest_coefficient_weight_range')}))
