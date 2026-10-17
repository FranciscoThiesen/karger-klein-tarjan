from pathlib import Path
from fractions import Fraction as F
import csv, hashlib, json

HERE=Path(__file__).resolve().parent
DATA=Path('/private/tmp/kkt-colocated-stable-base-rusage-analysis01')
info=json.loads((DATA/'analysis.json').read_text())
assert info['validation']=='pass'
for name,h in info['output_sha256'].items():
    assert hashlib.sha256((DATA/name).read_bytes()).hexdigest()==h
def read(name): return list(csv.DictReader((DATA/(name+'.csv')).open()))
pairs,cases,endpoints=read('pairs'),read('cases'),read('endpoints')
names={'leaf_hierarchy4':'Hierarchy','leaf_shuffled4':'Shuffled weights','gnm_random':'Random'}
metrics=('instructions_per_N','cycles_per_instruction','cycles_per_N','cpu_ns_per_N','wall_ns_per_N')
def ratio(r,k):return F(r['stable_base_over_reference_coherent_'+k+'_exact'])
def label(r):return names[r['family']]+' G'+str(1 if r['graph_seed']=='19000013' else 2)
def link(path):return '../../benchmark/results/colocated-stable-base-2026-10-17/'+path
def table(header,rows):return '| '+' | '.join(header)+' |\n| '+' | '.join(['---']*len(header))+' |\n'+''.join('| '+' | '.join(row)+' |\n' for row in rows)
largest=[r for r in pairs if r['n']=='1048576']
counts=[sum(ratio(r,k)<1 for r in pairs) for k in metrics]
lc=[sum(ratio(r,k)<1 for r in largest) for k in metrics]
text=f'''# Stable metadata base: fewer instructions, mixed execution costs

**This was a busy-host diagnostic, not a certified speedup.** The one-minute load on this 16-logical-CPU machine was 161.39 before capture, then 36.49 and 19.43 at two sparse mid-run observations, and 8.09 after completion. These are not per-child observations or a measure of external load alone. Every observation remains in the [host records]({link('host-context01/before.json')}); [mid01]({link('host-context01/mid01.json')}), [mid02]({link('host-context01/mid02.json')}), [after]({link('host-context01/after.json')}).

Caching the co-located array's base pointer reduced observed instructions/N in **{counts[0]} of 24 cases**, by {100*(1-max(ratio(r,metrics[0]) for r in pairs)):.2f}–{100*(1-min(ratio(r,metrics[0]) for r in pairs)):.2f}%. Cycles/N fell in {counts[2]}, CPU/N in {counts[3]}, and wall/N in {counts[4]}. At 1M vertices, cycles improved in {lc[2]} of six cases, but both clocks improved in only {lc[3]}. This removes a real instruction dependency; it does not establish a broad runtime improvement or tame the scaling curve.

The baseline is the **current co-located vector-reference implementation**, parent `8dcc1201f9b81b95384e2e44e0d18748bdbfd21b`. This is not a direct comparison with scalar metadata or the selected prefix implementation. Only the verifier object differs between the paired executables; seven production objects and the original counter main are identical. Assertions remain enabled, and no public default changes.

The source replaces a borrowed vector reference with its stable typed `Slot*` base. Actual disassembly confirms one fewer dependent base load in both hot add and lookup functions. Six object callers retain identical instruction words and relocation targets; linked calls and caller frames were checked. The constructor also changes: it grows from 584 to 592 bytes, and its reset loop reloads the stored base and size. That tradeoff is part of this experiment. Owner lifetime, allocation/alignment, sequential reset, guard ordering, query order and fallback remain unchanged. [Root code review]({link('native-gates01/codegen/ROOT_REVIEW.md')}), [independent review]({link('native-gates01/codegen/REVIEW.md')}).

## Full retained comparison

Ratios are stable base / current co-located; values below one are lower observations. N=n+m. I/N and C/N use coherent sums over the same two measured calls; C/I uses those sums, so C/N=(I/N)(C/I) exactly. CPU and wall clocks have narrower boundaries than the task user/kernel counter envelope.

'''
text+=table(['Input','n','I/N','C/I','C/N','CPU/N','wall/N'],[[label(r),f"{int(r['n']):,}"]+[f'{float(ratio(r,k)):.6f}' for k in metrics] for r in pairs])
text+=f'''
[All paired values]({link('analysis01/pairs.csv')}) and [all raw-call summaries]({link('analysis01/calls.csv')}) retain warmups, repeat variation, P subsets and clock disagreement. No overhead subtraction or confidence interval is applied.

![All 24 paired counter comparisons]({link('figures01/paired-counter-cost.png')})

The protocol retains three families, four vertex counts (1K,16K,256K,1M), two graph seeds and sampler 3001. Hierarchy and shuffled inputs have m=32n; random has m=16n. Shuffling changes core weights while retaining physical topology, labels and edge order. G1=19000013 runs ascending sizes and G2=19000043 descending; seed and size order remain confounded. There are 48 serial children, 12 AB/12 BA pairs, one warmup and two measured calls per child: all 144 calls are retained, with only the 48 declared warmups excluded from summaries. Two calls in one process are dependent observations. [Capture declaration and receipts]({link('capture01/capture.json')}).

## Absolute largest cases

Reference → candidate. Times are two-call means in seconds; these values expose the denominators behind the ratios.

'''
case_map={(r['policy'],r['family'],r['graph_seed'],r['n']):r for r in cases}
rows=[]
for r in largest:
    a,b=[case_map[(p,r['family'],r['graph_seed'],r['n'])] for p in ('reference','stable_base')]
    vals=[]
    for k in metrics[:3]:vals.append(' → '.join(f"{float(F(v['coherent_'+k+'_exact'])):.3f}" for v in (a,b)))
    for k in ('cpu','wall'):vals.append(' → '.join(f"{int(v['sum_'+k+'_ns'])/2e9:.6f}" for v in (a,b)))
    rows.append([label(r)]+vals)
text+=table(['Input','I/N','C/I','C/N','CPU seconds','Wall seconds'],rows)
text+='\n## Both growth ranges\n\nEach value is high/low per-N growth, reference → candidate. A slower low-size baseline can make growth look flatter; the full paired table above remains essential. These four-size diagnostics are not Google Benchmark fits.\n'
for lo in ('1024','16384'):
    text+=f'\n{int(lo):,} → 1,048,576 vertices:\n\n'
    rows=[]
    for r in largest:
        vals=[]
        for k in metrics:
            selected=[next(x for x in endpoints if x['policy']==p and x['family']==r['family'] and x['graph_seed']==r['graph_seed'] and x['n_lo']==lo) for p in ('reference','stable_base')]
            vals.append(' → '.join(f"{float(F(x['coherent_'+k+'_growth_exact'])):.3f}" for x in selected))
        rows.append([label(r)]+vals)
    text+=table(['Input','I/N','C/I','C/N','CPU/N','wall/N'],rows)
text+=f'\n[All adjacent changes]({link("analysis01/adjacent.csv")}) and [both endpoint ranges]({link("analysis01/endpoints.csv")}) remain available.\n'
text+='\n## Limits and validation\n\n'
disagreements=[r for r in pairs if any((ratio(r,'cycles_per_N')<1)!=(ratio(r,k)<1) for k in ('cpu_ns_per_N','wall_ns_per_N'))]
text+=f'Cycles and at least one clock disagree in direction in {len(disagreements)} cases: '+', '.join(label(r)+f"/{int(r['n']):,}" for r in disagreements)+'. Counts of cycles, elapsed CPU time and P-core subsets are different measurements. Their ratios do not establish core frequency, cache level, throttling or a causal explanation.\n\n'
text+='Hierarchy G1/1K is a particularly clear execution-context mismatch: the reference has 100% P-subset instructions, cycles and task time, while the candidate has 0% in all three. Its 69.24% cycle increase and 24.04% wall-time increase cannot be treated as an isolated effect of the pointer change.\n\n'
for k in ('instructions','cycles','cpu_ns','wall_ns'):
    r=max(cases,key=lambda x:F(x[k+'_repeat_max_over_min_exact']))
    text+=f"The largest {k} max/min−1 spread between the two measured calls is {100*(float(F(r[k+'_repeat_max_over_min_exact']))-1):.2f}% ({r['policy']}, {label(r)}/{int(r['n']):,}). "
text+=f'''

The completed prerequisite gate has 40 build/profile commands, four actual-code listings and 27 correctness commands. Native and ASan+UBSan full-suite output matches the old co-located control byte-for-byte: all 1,344 records and all 65 work fields are exact. Focused helper, plain retention and 21 expected assertion deaths pass. Existing unchanged prerequisite rejection checks are replayed evidence, not new executions. The stable-base patch itself adds no +3V adjustment; that belonged to the earlier scalar/co-location comparison. [Correctness record]({link('native-gates01/correctness/stage.json')}), [root full-output join]({link('native-gates01/correctness/ROOT_FULL_OUTPUT_JOIN.json')}).

The strict analysis replayed its completed prerequisites and all 48 child receipts. Root independently reconstructed all 120 paired metric ratios directly from the raw rows and matched the exports. Independent reconstruction of all five CSVs is recorded separately in the [raw arithmetic audit]({link('independent-audit01/NOTE.md')}); [root ratio review]({link('root-audit01/ROOT_RATIO_REVIEW.json')}); [strict analysis]({link('analysis01/analysis.json')}). No native activity is implied by arithmetic review.

No new Google Benchmark fit was run, and this comparison does not change the earlier distinction: selected-prefix instructions grew approximately linearly while execution cost per instruction rose. The stable-base result remains a mixed diagnostic, with every loss and both clocks retained. It is not adopted as a general performance improvement.
'''
(HERE/'RESULTS.md').write_text(text)
(HERE/'PREPARATION.json').write_text(json.dumps({'scope':'completed strict-analysis-derived report; independent raw audit and visual review required before archive','files':{n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ('RESULTS.md','make_report.py')},'analysis_sha256':hashlib.sha256((DATA/'analysis.json').read_bytes()).hexdigest()},indent=2)+'\n')
print('report lines',len(text.splitlines()),'SHA',hashlib.sha256(text.encode()).hexdigest())
