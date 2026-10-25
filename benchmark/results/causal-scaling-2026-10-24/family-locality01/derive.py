"""Closed metadata + exact finite hypergeometric arithmetic; no graph generation."""
from pathlib import Path
from fractions import Fraction
from decimal import Decimal,localcontext
from math import comb
import csv,hashlib,json
ROOT=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds')
OUT=Path(__file__).resolve().parent
DATA=OUT.parent
SRC=ROOT/'benchmark/contraction_address_replay'
BOUND={}
def raw(p):
 p=Path(p).resolve();b=p.read_bytes();BOUND[str(p)]=hashlib.sha256(b).hexdigest();return b
def read(p):return json.loads(raw(p))
def pin(p,h):assert hashlib.sha256(raw(p)).hexdigest()==h,str(p)
analysis=read(DATA/'contraction-analysis01/analysis.json');audit=read(DATA/'contraction-audit01/AUDIT.json')
assert analysis['validation']==audit['validation']=='pass'
for name,h in analysis['output_sha256'].items():pin(DATA/'contraction-analysis01'/name,h)
for name in ('selected/benchmark/core_attachment_fixtures.hpp','selected/benchmark/continuation_fixtures.hpp','selected/benchmark/crossover_fixtures.hpp','selected/kkt/experimental_multigraph_contraction.hpp','trace.hpp','kernel.cpp','SELECTED_ORIGINS.json','PREPARATION.json'):
 raw(SRC/name)
preparation=read(SRC/'PREPARATION.json')
for name,h in preparation['selected_headers'].items():pin(SRC/name,h)
summary=read(DATA/'contraction01/continuous-campaign.json');assert summary['validation']=='pass' and summary['completed_children']==18
recipe=read(summary['recipe_context']['recipe_path']);pin(summary['recipe_context']['recipe_path'],summary['recipe_context']['recipe_sha256'])
metadata=[]
for i,command in enumerate(recipe['commands']):
 p=DATA/'contraction01/children'/command['label'];r=read(p.with_suffix('.json'));b=raw(p.with_suffix('.stdout'));assert r['stdout_sha256']==hashlib.sha256(b).hexdigest() and r['validation']=='pass'
 m=json.loads(b.splitlines()[0]);assert m['validation']==m['production_quotient_oracle']=='pass';metadata.append(dict(child_index=i,label=command['label'],**m))
assert metadata==read(DATA/'contraction-analysis01/metadata.json') and len(metadata)==18
assert all(m['map_base']%16384==0 and m['geometry']['cache_line_bytes']==128 and m['geometry']['hw_pagesize_bytes']==16384 for m in metadata)
lookup={(m['family'],m['n'],m['graph_seed']):m for m in metadata};joins=[]
equalities=('topology_fingerprint','selected_fingerprint','component_fingerprint','degree_fingerprint','raw_components','active_components','crossing_edges','selected_count','m','max_edge_id')
for n in (16384,262144,1048576):
 for seed in (19000013,19000043):
  a=lookup['leaf_hierarchy4',n,seed];b=lookup['leaf_shuffled4',n,seed]
  assert all(a[k]==b[k] for k in equalities)
  assert a['input_fingerprint']!=b['input_fingerprint'] and a['quotient_fingerprint']!=b['quotient_fingerprint']
  assert a['raw_components']==a['active_components']==n//4 and a['selected_count']==3*n//4 and a['crossing_edges']==125*n//4 and a['m']==32*n
  joins.append({'n':n,'graph_seed':seed,'equal_fields':{k:a[k] for k in equalities},'different_weighted_input_fingerprints':[a['input_fingerprint'],b['input_fingerprint']],'different_weighted_quotient_fingerprints':[a['quotient_fingerprint'],b['quotient_fingerprint']]})
rows=[]
for n in (16384,262144,1048576):
 q=n//4
 for mode,stride in (('dense',1),('padded',16)):
  for block in (128,16384):
   k=block//(4*stride);assert n%k==0
   empty=Fraction(comb(n-q,k),comb(n,k));blocks=n//k;touched=blocks*(1-empty)
   with localcontext() as ctx:
    ctx.prec=60
    emp=Decimal(empty.numerator)/Decimal(empty.denominator);missing=emp*blocks
    footprint=Decimal(touched.numerator)/Decimal(touched.denominator)*block/1048576
    row={'n':n,'center_count':q,'mode':mode,'stride_bytes':4*stride,'block_bytes':block,'label_slots_per_block':k,'blocks_in_address_span':blocks,'empty_probability_exact_expression':f'C({n-q},{k})/C({n},{k})','empty_probability_decimal':str(emp),'expected_empty_blocks_decimal':str(missing),'probability_any_empty_block_union_bound_decimal':str(min(Decimal(1),missing)),'expected_center_containing_blocks_decimal':str(Decimal(touched.numerator)/Decimal(touched.denominator)),'expected_center_block_MiB_decimal':str(footprint)}
   if block==128:
    row['expected_center_block_bytes_exact']=str(touched*block)
   rows.append(row)
pairrows=list(csv.DictReader(raw(DATA/'contraction-analysis01/pairs.csv').decode().splitlines()))
largest=[r for r in pairrows if r['n']=='1048576']
assert len(largest)==6
facts={'q_over_n':str(Fraction(1,4)),'local_edges_over_n':str(Fraction(3,4)),'core_edges_over_n':str(Fraction(125,4)),'center_endpoint_loads_over_n':str(Fraction(253,4)),'leaf_endpoint_loads_over_n':str(Fraction(3,4)),'center_endpoint_fraction':str(Fraction(253,256)),'leaf_endpoint_fraction':str(Fraction(3,256)),'crossing_edge_fraction':str(Fraction(125,128)),'mean_center_endpoint_loads':253,'each_leaf_endpoint_loads':1,'center_payload_bytes_at_1M':1048576}
for p,h in BOUND.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
result={'schema':'kkt_family_locality_source_expectation_v1','validation':'pass','source_scope':'Exact source counts; closed metadata joins; exact mathematical expectation under uniform label permutation, not measured hardware misses or actual seeded occupancy.','source_facts':facts,'uniform_label_footprints':rows,'hierarchy_shuffled_joins':joins,'all_18_map_bases_aligned_to_16KiB':True,'metadata':metadata,'largest_observed_ratios':largest,'inputs_sha256':BOUND,'derivation_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'execution':'Python stdlib arithmetic and reads only; no fixture generation, experiment imports, native execution or active Google data.'}
(OUT/'EVIDENCE.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps({'validation':'pass','metadata':len(metadata),'family_pairs':len(joins),'expectation_rows':len(rows),'evidence_sha256':hashlib.sha256((OUT/'EVIDENCE.json').read_bytes()).hexdigest()}))
