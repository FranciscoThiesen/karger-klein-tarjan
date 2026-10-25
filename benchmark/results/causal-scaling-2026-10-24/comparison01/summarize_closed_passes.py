import csv,json,hashlib,collections
from fractions import Fraction as F
from pathlib import Path
B=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/results/causal-scaling-2026-10-24')
M=('instructions_per_N','cycles_per_instruction','cycles_per_N','cpu_ns_per_N','wall_ns_per_N','cycles_per_cpu_ns')
H=('family','graph_seed','n'); I=('family','graph_seed','sampling_seed','n','m','input_fingerprint','topology_fingerprint','N')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def rows(p):return list(csv.DictReader(p.open()))
def key(r):return tuple(r[k] for k in H)
def exact(r,k):return F(r[k+'_exact'])
def put(r,k,v):r[k+'_exact']=str(v);r[k]=float(v)
def dump(p,o):p.write_text(json.dumps(o,indent=2)+'\n')
def csvout(p,rr):
 with p.open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rr[0]),lineterminator='\n');w.writeheader();w.writerows(rr)
proofs=[read(B/f'analysis{x:02}/analysis.json') for x in (1,2)]
captures=[read(B/f'pass{x:02}/capture.json') for x in (1,2)]
assert captures[0]['source_sha256']==captures[1]['source_sha256'] and captures[0]['build_sha256']==captures[1]['build_sha256']
for index,proof in enumerate(proofs,1):
 assert proof['validation']=='pass' and proof['pass_index']==index and proof['passes_pooled'] is False
 for filename,digest in proof['output_sha256'].items():assert sha(B/f'analysis{index:02}'/filename)==digest
 assert sha(B/f'pass{index:02}/capture.json')==proof['capture_sha256']
P=[rows(B/f'analysis{x:02}/pairs.csv') for x in (1,2)];C=[rows(B/f'analysis{x:02}/cases.csv') for x in (1,2)]
T=[rows(B/f'analysis{x:02}/curves.csv') for x in (1,2)];D=[rows(B/f'analysis{x:02}/choices.csv') for x in (1,2)]
lookup={key(r):r for r in P[0]}; paired=[]
for b in P[1]:
 a=lookup[key(b)];assert all(a[k]==b[k] for k in I)
 assert a['order']!=b['order'] and all(int(a[p+'_launch_index'])+int(b[p+'_launch_index'])==47 for p in ('reference','fused'))
 r={k:b[k] for k in I};r.update(pass01_order=a['order'],pass02_order=b['order'])
 for k in M:
  av,bv=[exact(x,'fused_over_reference_'+k) for x in (a,b)]
  put(r,'pass01_fused_over_reference_'+k,av);put(r,'pass02_fused_over_reference_'+k,bv)
  put(r,'pass02_over_pass01_pair_ratio_'+k,bv/av);r[k+'_direction_agrees']=(av<1)==(bv<1)
 paired.append(r)
clook={key(r)+(r['policy'],):r for r in C[0]};changed=[]
for b in C[1]:
 a=clook[key(b)+(b['policy'],)];assert all(a[k]==b[k] for k in I)
 assert int(a['launch_index'])+int(b['launch_index'])==47
 r={k:b[k] for k in I};r.update(policy=b['policy'],pass01_launch_index=int(a['launch_index']),pass02_launch_index=int(b['launch_index']))
 for k in M:
  av,bv=exact(a,k),exact(b,k);put(r,'pass01_'+k,av);put(r,'pass02_'+k,bv);put(r,'pass02_over_pass01_'+k,bv/av)
 changed.append(r)
O=B/'comparison01';O.mkdir(exist_ok=False)
csvout(O/'paired_effect_reproducibility.csv',paired);csvout(O/'same_policy_reproducibility.csv',changed)
all24={k:dict(lower=sum(exact(r,'fused_over_reference_'+k)<1 for r in P[1]),minimum=min(float(r['fused_over_reference_'+k]) for r in P[1]),maximum=max(float(r['fused_over_reference_'+k]) for r in P[1])) for k in M}
losses=[{k:r[k] for k in H}|{k:float(r['fused_over_reference_'+k]) for k in M} for r in P[1] if any(exact(r,'fused_over_reference_'+k)>=1 for k in ('cycles_per_N','cpu_ns_per_N','wall_ns_per_N'))]
growth=[];fits=[]
for policy in ('reference','fused'):
 for interval in ('1K_to_1M','16K_to_1M'):
  rr=[r for r in T[1] if r['policy']==policy and r['interval']==interval]
  growth.append(dict(policy=policy,interval=interval,metrics={k:[min(float(r[k+'_growth']) for r in rr),max(float(r[k+'_growth']) for r in rr)] for k in M}))
  for metric in ('instructions','cycles','cpu_ns','wall_ns'):
   rr=[r for r in D[1] if r['policy']==policy and r['interval']==interval and r['metric']==metric]
   fits.append(dict(policy=policy,interval=interval,metric=metric,models=dict(collections.Counter(r['best_model'] for r in rr)),rms_percent_range=[min(float(r['best_normalized_rms_percent']) for r in rr),max(float(r['best_normalized_rms_percent']) for r in rr)]))
s=dict(schema='kkt_causal_scaling_pass_summary_v1',validation='pass',pass_index=2,analysis_sha256=sha(B/'analysis02/analysis.json'),input_sha256={n+'.csv':sha(B/'analysis02'/(n+'.csv')) for n in ['pairs','cases','curves','choices']},all24=all24,growth=growth,descriptive_fit_choices=fits,losses=losses,host_load_1m_range=[min(float(r[k]) for r in C[1] for k in ('before_load_1m','after_load_1m')),max(float(r[k]) for r in C[1] for k in ('before_load_1m','after_load_1m'))],busy_children_by_load_above_logical_cpus=sum(r['before_busy']=='True' or r['after_busy']=='True' for r in C[1]),scope='One separately preserved campaign; two measured calls per child, no confidence interval or hypothesis test; descriptive fits only.')
dump(B/'analysis02/SUMMARY.json',s)
labels={'leaf_hierarchy4':'Hierarchy','leaf_shuffled4':'Shuffled','gnm_random':'Random'}
lines=['# Causal scaling: second guarded pass','',f"Complete analysis SHA `{s['analysis_sha256']}`. All 144 calls remain (48 warmups, 96 measured); 24 paired comparisons use coherent two-call totals with N=n+m.",'','Fusion reduces I/N, C/N and CPU/N on all 24 cases; wall/N falls on 23. CPI rises on all 24. The sole wall loss is shuffled G1/1K: wall 1.006454, CPU 0.997989 and cycles 0.973567. No case is removed.','', '| Family | Seed | n | I/N ratio | C/I ratio | C/N ratio | CPU/N ratio | Wall/N ratio |','|---|---:|---:|---:|---:|---:|---:|---:|']
for r in P[1]:lines.append('| '+labels[r['family']]+' | '+('G1' if r['graph_seed']=='19000013' else 'G2')+' | '+r['n']+' | '+' | '.join(f"{float(r['fused_over_reference_'+k]):.6f}" for k in M[:5])+' |')
lines+=['','All six 1M cases improve: C/N 0.961846–0.978888, CPU/N 0.957816–0.975920 and wall/N 0.957779–0.976122. P-time share is at least 99.9435% and P-cycle share at least 99.9652% on these largest cases. This bounds one composition confound, not all frequency/core/cache-state differences.','', 'Reference 16K→1M I/N changes by 0.987531–1.020280 while CPI grows 1.432747–1.540498 and C/N 1.414882–1.562869. Fused I/N grows 1.000650–1.021467, CPI 1.506812–1.598279 and C/N 1.512438–1.614749. Fusion retains the cost-per-instruction scaling issue.','', 'Every instruction fit chooses N and every cycles/CPU/wall fit chooses N lg N, for both policies and both declared spans. These three/four-size fits use the fixed Google Benchmark 1.5.2 no-intercept absolute-residual formula, not a new Google Benchmark execution or proof of asymptotic complexity. Individual calls share a process; model choice and residuals are descriptive, not independent statistical samples.','', 'Sampled one-minute host load spans 5.782–8.447 on 16 logical CPUs; no child crosses that simple busy threshold, which does not prove a quiet machine. Largest within-process instruction spread is 4.0568%, and cycle spread 13.2798%, both reference hierarchy G2/16K. No clock or counter is adjusted.','', 'Full tables: [calls](calls.csv), [cases](cases.csv), [pairs](pairs.csv), [curves](curves.csv), [fits](fits.csv), [choices](choices.csv), [residuals](residuals.csv), [summary JSON](SUMMARY.json). See the separately preserved [two-pass comparison](../comparison01/SUMMARY.md); no observations are pooled.']
(B/'analysis02/SUMMARY.md').write_text('\n'.join(lines)+'\n')
repro={}
for k in M:
 vals=[exact(r,'pass02_over_pass01_pair_ratio_'+k) for r in paired]
 repro[k]=dict(direction_agreement=sum(r[k+'_direction_agrees'] for r in paired),lower_both=sum(exact(r,'pass01_fused_over_reference_'+k)<1 and exact(r,'pass02_fused_over_reference_'+k)<1 for r in paired),ratio_of_ratios_minimum=float(min(vals)),ratio_of_ratios_maximum=float(max(vals)))
summary=dict(schema='kkt_causal_scaling_separate_pass_reproducibility_v1',validation='pass',passes_pooled=False,source_sha256=captures[0]['source_sha256'],same_build_sha256=captures[0]['build_sha256'],analysis_sha256={str(B/f'analysis{x:02}/analysis.json'):sha(B/f'analysis{x:02}/analysis.json') for x in (1,2)},input_sha256={str(B/f'analysis{x:02}'/(n+'.csv')):sha(B/f'analysis{x:02}'/(n+'.csv')) for x in (1,2) for n in ('pairs','cases','curves','choices')},matched_input_fingerprints=24,mirrored_policy_launch_indices=48,reproducibility=repro,output_sha256={n:sha(O/n) for n in ('paired_effect_reproducibility.csv','same_policy_reproducibility.csv')},scope='Descriptive replication under complementary orders; no pooling, confidence interval, random-independent sample assumption, frequency, hardware-miss or asymptotic claim. Inter-pass gap unmonitored.')
dump(O/'comparison.json',summary)
lines=['# Separate-pass reproducibility','', 'Both complete passes use the same source map and build. All 24 identities, including full graph fingerprints, match; all 48 policy processes have complementary launch positions (indices sum to 47), and every AB/BA pair reverses. Each pass retains its own warmups, measurements, ratios and fits. The inter-pass gap was not guarded.','', '| Quantity | Lower in pass01 | Lower in pass02 | Lower in both | Same direction |','|---|---:|---:|---:|---:|']
for k in M[:5]:lines.append(f"| {k} | {sum(exact(r,'fused_over_reference_'+k)<1 for r in P[0])}/24 | {sum(exact(r,'fused_over_reference_'+k)<1 for r in P[1])}/24 | {repro[k]['lower_both']}/24 | {repro[k]['direction_agreement']}/24 |")
lines+=['','All six largest inputs improve in cycles, CPU and wall under both launch orders. Their separate ratios are:','', '| Family | Seed | C/N pass01 | C/N pass02 | CPU/N pass01 | CPU/N pass02 | Wall/N pass01 | Wall/N pass02 |','|---|---|---:|---:|---:|---:|---:|---:|']
for r in paired:
 if int(r['n'])==1048576:lines.append('| '+labels[r['family']]+' | '+('G1' if r['graph_seed']=='19000013' else 'G2')+' | '+' | '.join(f"{r[f'pass{p:02}_fused_over_reference_'+k]:.6f}" for k in ('cycles_per_N','cpu_ns_per_N','wall_ns_per_N') for p in (1,2))+' |')
lines+=['','The few sign changes are confined to 1K: random G1 changes from a cycles/CPU/wall loss in pass01 to a gain in pass02; shuffled G1 changes from a wall gain to a 0.6454% wall loss. The largest-case cycle benefit remains positive but varies in magnitude, e.g. hierarchy G1 ratio 0.956196→0.978888 and random G1 0.986926→0.963986. Complementary order makes an explanation based only on always launching one policy first less plausible; it does not isolate policy effects from period drift, allocation state, thermal/frequency behavior or host interference.','', 'The instruction reduction repeats across every input (about 8.6–10.8% in each pass). CPI is higher under fusion throughout, so it offsets part of that instruction reduction. All descriptive I fits select N, and all cycles/CPU/wall fits N lg N, in each pass, policy and span. More directly, reference 16K→1M I/N stays within approximately −1.25% to +2.16% across the separate results, while CPI growth remains approximately +43.27% to +56.83%. That is evidence for rising execution cost per instruction over these sizes; it is not direct evidence of a particular cache or TLB level.','', 'Do not turn the 96 timed calls per pass into 96 independent samples. Two calls share each child process; there are only two separately ordered campaigns and six family/seed curves. No confidence interval or p-value is provided. The stable reference hierarchy G2/16K instruction-repeat anomaly remains about 4% in both passes; total-task instruction counters include kernel activity, so the cause is unresolved.','', 'Exact matched comparisons: [paired effects](paired_effect_reproducibility.csv), [same-policy changes](same_policy_reproducibility.csv), [hashes and counts](comparison.json). Separate summaries: [pass01](../analysis01/SUMMARY.md), [pass02](../analysis02/SUMMARY.md).']
(O/'SUMMARY.md').write_text('\n'.join(lines)+'\n')
(O/'summarize_closed_passes.py').write_bytes(Path(__file__).read_bytes())
for p in [B/'analysis02/SUMMARY.md',B/'analysis02/SUMMARY.json',O/'comparison.json',O/'SUMMARY.md']:
 print(str(p.relative_to(B)),sha(p))
print(json.dumps(repro,indent=2))
