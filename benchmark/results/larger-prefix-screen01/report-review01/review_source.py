from pathlib import Path
import csv,json,hashlib,re
from fractions import Fraction as F
r=Path('/Users/random_person/Desktop/kkt-prefix-label-depth');base=r/'benchmark/results/larger-prefix-screen01';a=base/'independent-audit01';report=r/'docs/prefix-label-depth/LARGER_INSTANCES.md';bound={}
def bind(p):p=Path(p);v=p.read_bytes();bound[str(p)]=hashlib.sha256(v).hexdigest();return v
def rows(n):return list(csv.DictReader(bind(a/n).decode().splitlines()))
s=bind(report).decode();bind(a/'SUMMARY.md');audit=json.loads(bind(a/'audit.json'));summary=json.loads(bind(a/'summary.json'));copy=json.loads(bind(a/'COPY_RECEIPT.json'));analysis=json.loads(bind(base/'analysis01/analysis.json'))
assert all(x['validation']=='pass' for x in [audit,summary,copy,analysis])
for n in ['endpoints-exact.csv','adjacent-exact.csv','order-comparison-exact.csv','work-growth-exact.csv']:
 h=hashlib.sha256((a/n).read_bytes()).hexdigest();expected={**audit['output_sha256'],**summary['output_sha256']}[n];assert h==expected==copy['files'][n]['sha256']
end=rows('endpoints-exact.csv');adj=rows('adjacent-exact.csv');order=rows('order-comparison-exact.csv');work=rows('work-growth-exact.csv');assert [len(x) for x in (end,adj,order,work)]==[24,48,36,1188]
families={'Hierarchy':'leaf_hierarchy4','Shuffled weights':next(f for f in {x['family'] for x in end} if 'shuff' in f),'Random':'gnm_random'}
index={(x['family'],x['graph_seed'],x['order'],x['clock']):F(x['time_per_N_ratio']) for x in end};assert len(index)==24
shown=[]
for line in s.splitlines():
 if not line.startswith('| '):continue
 cols=[x.strip() for x in line.strip('|').split('|')]
 if cols[0] not in families:continue
 family,seed,asc,desc=cols;g={'G1':'19000013','G2':'19000043'}[seed]
 for direction,text in [('ascending',asc),('descending',desc)]:
  q=index[(families[family],g,direction,'wall_ns')];assert text==f'{float(q):.6f}',(line,q)
  shown.append({'family':families[family],'seed':g,'order':direction,'exact':str(q),'displayed':text})
assert len(shown)==12
ranges={}
for table,label in [(end,'endpoints'),(adj,'adjacent')]:
 for clock in ['wall_ns','cpu_ns']:
  vals=[F(x['time_per_N_ratio']) for x in table if x['clock']==clock];assert all(q>1 for q in vals)
  percentages=[(min(vals)-1)*100,(max(vals)-1)*100];formatted=f'{float(percentages[0]):.2f}–{float(percentages[1]):.2f}%';assert formatted in s,formatted
  ranges[label+'_'+clock]={'ratio_min':str(min(vals)),'ratio_max':str(max(vals)),'displayed_percent_range':formatted}
for clock,display in [('wall_ns','44.24%'),('cpu_ns','43.44%')]:
 x=next(x for x in order if x['family']=='leaf_hierarchy4' and x['graph_seed']=='19000043' and x['n']=='4194304' and x['clock']==clock);q=F(x['ascending_over_descending']);assert q==F(x['ascending_median_ns'])/F(x['descending_median_ns']);assert f'{float((q-1)*100):.2f}%'==display and display in s;ranges['hierarchy_G2_order_'+clock]=str(q)
q=[F(x['ascending_over_descending']) for x in order if x['n']=='4194304' and x['clock']=='wall_ns'];assert f'{float(min(q)):.6f}' in s and f'{float(max(q)):.6f}' in s
for field in ['work_proxy','contraction_edge_visits','lca_queries','lca_block_scan_visits']:
 q=[F(x['normalized_ratio']) for x in work if x['counter']==field and x['smaller_n']=='1048576' and x['larger_n']=='4194304'];assert len(q)==6
 p=[(v-1)*100 for v in q] if field!='lca_block_scan_visits' else [(1-v)*100 for v in q];formatted=f'{float(min(p)):.4f}–{float(max(p)):.4f}%';assert formatted in s,formatted;ranges[field]={'exact_ratios':[str(x) for x in q],'displayed_percent_range':formatted}
links=[]
for target in re.findall(r'\]\(([^)]+)\)',s):
 if '://' in target:continue
 p=(report.parent/target.split('#')[0]).resolve();assert p.exists(),p;links.append(str(p))
for p in [r/'benchmark/larger_prefix/diagnostic.cpp',r/'benchmark/larger_prefix/PROTOCOL.md',r/'benchmark/larger_prefix/run.py']:bind(p)
assert audit['raw_rows']==216 and audit['plain_timed_per_clock']==108 and audit['checked_csv_cells']==14490
bind(__file__)
for p,h in bound.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
out=base/'report-review01';out.mkdir(exist_ok=False)
proof={'schema':'kkt_larger_prefix_independent_report_review_v1','validation':'pass','reviewer':'packed_runner','scope':'Exact report arithmetic against already independently audited CSVs and source timing-boundary inspection; not repeated raw/capture/resource validation. No project imports/tests/render/native.','report_sha256':bound[str(report)],'wall_table_cells':shown,'ranges':ranges,'local_links_checked':len(links),'bound_sha256':bound,'errors':[],'review_attempt_note':'Initial inline read incorrectly looked for order/work summary hashes in audit.json rather than summary.json. It stopped before numeric comparisons or output creation (tool c3a324). The corrected reader checks both manifests plus COPY_RECEIPT; no evidence/report source changed.'}
(out/'REVIEW.json').write_text(json.dumps(proof,indent=2)+'\n')
(out/'NOTE.md').write_text('''# Independent larger-instance report review

PASS. The reviewed report is bound by `REVIEW.json`; no report changes were requested or made.

I independently recalculated all12 displayed wall endpoint ratios, both clock endpoint/adjacent percentage ranges, the hierarchy G2 4M order differences (44.24% wall,43.44% CPU), the six-input4M wall order-ratio range, and all four work-growth ranges from the archived exact rational CSVs. Their hashes match the completed audit/summary manifests and copy receipt. All values round as shown. The report retains every family/seed/order and correctly uses N=n+m, including exact edge counts and the1,170-row all65 work table. The separate1,188-row growth table includes proxy plus65 fields over all three intervals.

Source lines102–115 in the bound diagnostic put input conversion,KKT and temporary input destruction inside the timed call; generation/Kruskal/certificate,ID validation,fingerprint checks and returned-result destruction are outside. CPU and wall are distinct clocks, with108 timed observations per clock nested in36 plain processes. The report does not treat the calls as independent machine sessions or claim confidence intervals.

The opt-in selected031/assertions-enabled scope,valid full-solver domain,counted-work limitation and same-input serial-process caveat are accurate. A passing execution does not establish quietness. The44% discrepancy is reported as observed variation,not traversal-order causation. No hardware mechanism,asymptotic proof,competitor crossover or Google fit is asserted. The conditional13-size actual Google extension is explicitly withheld; this review does not release it. Pending figures are not represented as rendered/approved. All local report links resolve.

This is a report/source review against completed evidence,not a new experiment or repeated strict capture replay. No project modules,tests,compiler,profiler,native jobs or renderer were executed. An initial reviewer inline hash-lookup assumption stopped before comparisons/output; REVIEW.json records that harmless review error and the corrected manifest join. No report or input changed.
'''.replace('all12','all 12').replace('wall,43','wall, 43').replace('input4M','input 4M').replace('the1,','the 1,').replace('all65','all 65').replace('separate1,','separate 1,').replace('plus65','plus 65').replace('lines102','lines 102').replace('conversion,KKT','conversion, KKT').replace('certificate,ID','certificate, ID').replace('validation,fingerprint','validation, fingerprint').replace('with108','with 108').replace('in36','in 36').replace('selected031','selected 031').replace('scope,valid','scope, valid').replace('domain,counted','domain, counted').replace('The44','The 44').replace('variation,not','variation, not').replace('mechanism,asymptotic','mechanism, asymptotic').replace('proof,competitor','proof, competitor').replace('conditional13','conditional 13').replace('evidence,not','evidence, not').replace('modules,tests,compiler,profiler,native','modules, tests, compiler, profiler, native'))
(out/'review_source.py').write_bytes(Path(__file__).read_bytes())
for p in [out/'REVIEW.json',out/'NOTE.md']:print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print('REPORT',bound[str(report)],'LINKS',len(links))
