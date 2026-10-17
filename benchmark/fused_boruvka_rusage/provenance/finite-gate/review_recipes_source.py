from pathlib import Path
import json,hashlib,collections,ast
H=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/fused_boruvka_rounds')
R=H.parents[1];read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=read(H/'commands.json');reuse=read(H/'REUSED_OBJECTS.json');orig=read(H/'RECIPE_ORIGINS.json');items=m['commands'];by={x['label']:x for x in items}
assert len(by)==len(items)==101
assert collections.Counter(x['stage'] for x in items)==m['counts']=={'build':79,'codegen':8,'correctness':14}
assert orig['commands_sha256']==sha(H/'commands.json') and orig['reused_products_sha256']==sha(H/'REUSED_OBJECTS.json')
for p,h in {**m['pins'],**m['source_bindings']}.items():assert sha(p)==h,p
# Reuse receipts, original products, complete source joins.
for p,v in reuse['objects'].items():
 assert sha(p)==v['sha256']==m['pins'][p],p
 rec=read(v['receipt']);assert sha(v['receipt'])==v['receipt_sha256']==m['pins'][v['receipt']]
 assert rec['command']==v['command'] and rec['exit_code']==0 and rec['validation']=='pass'
 assert rec['group_empty'] and not rec['native_process_may_still_be_running']
 assert sha(v['source_record'])==v['source_record_sha256']==m['pins'][v['source_record']]
 assert v['command'][v['command'].index('-o')+1]==p
 for ext,key in [('.stdout','stdout_sha256'),('.stderr','stderr_sha256')]:
  stream=str(Path(v['receipt']).with_suffix(ext));assert sha(stream)==rec[key]==m['pins'][stream]
for v in reuse['same_source_counterparts']:
 assert sha(v['new'])==v['new_sha256'] and sha(v['old'])==v['old_sha256']
 if not v['authorized_production_change']:assert v['new_sha256']==v['old_sha256']
 assert v['authorized_production_change']==(Path(v['new']).name in ('kkt.cpp','experimental_multigraph_contraction.hpp'))
# Normalize actual compiler recipes. Only source/output/include and explicit documented policy flags change.
newflags={'-UNDEBUG','-DKKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS','-DKKT_FUSION_TEST_CANDIDATE','-DKKT_ENABLE_WORK_STATS','-DKKT_ENABLE_PHASE_STATS','-DKKT_EXPERIMENT_PACKED_MINIMUM','-DKKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP'}
def skeleton(argv):
 out=[];skip=False
 for i,v in enumerate(argv):
  if skip:skip=False;continue
  if v in ('-c','-o'):out.append(v);out.append('<path>');skip=True
  elif v.startswith('-I'):out.append('<include>')
  elif v in newflags:continue
  elif v in ('-DKKT_TEST_REFERENCE','-DKKT_TEST_INPLACE','-DKKT_EXPERIMENT_INPLACE_QUOTIENT','-DKKT_EXPERIMENT_PREFIX_LABEL_DEPTH'):continue
  else:out.append(v)
 return out
for v in orig['fresh_compile_origins']:
 assert by[v['label']]['argv']==v['new_argv']
 assert read(v['origin_receipt'])['command']==v['origin_argv']
 assert skeleton(v['new_argv'])==skeleton(v['origin_argv']),v['label']
 assert '-UNDEBUG' in v['new_argv']
# Actual source inventory closure is derived from source text, without importing owner.
source=(R/'benchmark/scaling_investigation/run.py').read_text();tree=ast.parse(source)
sources=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCES' for t in x.targets))
basepaths=set(R.glob('*/*.hpp'))|{R/p for p in sources}|{R/'benchmark/scaling_investigation/diagnostic.cpp',R/'benchmark/scaling_investigation/run.py',R/'docs/scaling-investigation/PROTOCOL.md'}
assert all(str(p.resolve()) in m['source_bindings'] for p in basepaths)
# Product graph, compilation/link/profile schedules and sole-policy pivot.
produced={};links=[]
for x in items:
 a=x['argv'];assert x['cwd']==str(R) and x['receipt_directory']==str(Path(m['output'])/x['stage'])
 assert Path(a[0]).is_absolute() and 0<x['timeout_seconds']<=300 and 0<x['rss_limit_bytes']<=12*1024**3
 for p in (v for v in a if v.endswith('.o')):
  if '-o' in a and a[a.index('-o')+1]==p:continue
  assert p in produced or p in reuse['objects'],(x['label'],p)
 if '-o' in a:
  p=a[a.index('-o')+1];assert p not in produced;produced[p]=x
 if x['label'].startswith('link-'):
  links.append(x);assert [v for v in a if v.startswith('-L')]==['-L'+a[a.index('-isysroot')+1]+'/usr/lib']
  assert a.count('-Wl,-stack_size,0x20000000')==1
  profile='sanitizer' if 'sanitizer' in x['label'] else 'native'
  assert ('-fsanitize=address,undefined' in a)==(profile=='sanitizer')
  for p in (v for v in a if v.endswith('.o')):
   if p in reuse['objects']:assert reuse['objects'][p]['profile']==profile
 for key in ('ASAN_OPTIONS','UBSAN_OPTIONS'):
  if x['stage']=='correctness' and x['check']['profile']=='sanitizer':assert key in x['environment']
  else:assert key not in x['environment']
assert len(links)==18
for x in links:
 a=x['argv'];binary=a[a.index('-o')+1]
 assert sum(y['check']['type']=='file' and y['argv'][-1]==binary for y in items)==1
 assert sum(y['check']['type']=='loads' and y['argv'][-1]==binary for y in items)==1
 if 'retention' in x['label']:
  for p in (v for v in a if v.endswith('.o')):
   flags=produced[p]['argv'] if p in produced else reuse['objects'][p]['command']
   assert not any(v in flags for v in ('-DKKT_ENABLE_WORK_STATS','-DKKT_ENABLE_PHASE_STATS'))
 if x['label'].endswith('-solver'):
  ver=next(v for v in a if v.endswith('/verifier.o'));assert 'kkt-inplace-quotient-gate02/focused-' in ver
  flags=reuse['objects'][ver]['command'];assert '-DKKT_ENABLE_WORK_STATS' in flags and '-DKKT_ENABLE_PHASE_STATS' in flags
for stem in ('native-reference','native-work','native-phase'):
 a=by['link-'+stem+'-reference-diagnostic']['argv'];b=by['link-'+stem+'-fused-diagnostic']['argv']
 assert [v for v in a if v.endswith('.o') and not v.endswith('-kkt.o')]==[v for v in b if v.endswith('.o') and not v.endswith('-kkt.o')]
for prof in ('native','sanitizer'):
 for kind in ('full','retention'):
  a=by['link-'+prof+'-reference-'+kind]['argv'];b=by['link-'+prof+'-fused-'+kind]['argv']
  assert [v for v in a if v.endswith('.o') and not v.endswith('-kkt.o')]==[v for v in b if v.endswith('.o') and not v.endswith('-kkt.o')]
for missing,flag in [('retain','-DKKT_EXPERIMENT_RETAIN_PARALLEL'),('packed','-DKKT_EXPERIMENT_PACKED_MINIMUM'),('compose','-DKKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP')]:
 x=by['reject-missing-'+missing];assert flag not in x['argv'] and '-DKKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS' in x['argv'] and '-fsyntax-only' in x['argv'] and x['expected_exit']==1
# Oracle package copied byte-for-byte, including its relative include closure.
p=Path('/private/tmp/kkt-two-round-fusion-prep')
for f in (H/'source-preparation').rglob('*'):
 if f.is_file():assert f.read_bytes()==(p/f.relative_to(H/'source-preparation')).read_bytes(),str(f)
assert m['helper_marker']==read(p/'focused/FOCUSED_PREPARATION.json')['positive_marker']
assert m['solver_marker']==read(p/'solver/PREPARATION.json')['success_marker']
result={'validation':'pass','scope':'independent source/recipe/hash inspection only; no experiment imports, tests or native execution','commands':len(items),'counts':m['counts'],'pins':len(m['pins']),'source_bindings':len(m['source_bindings']),'reused_products':len(reuse['objects']),'source_counterparts':len(reuse['same_source_counterparts']),'fresh_compile_origins':len(orig['fresh_compile_origins']),'new_links':len(links),'reviewed_sha256':{n:sha(H/n) for n in ('commands.json','REUSED_OBJECTS.json','RECIPE_ORIGINS.json')},'reviewer':'packed_runner'}
(H/'INDEPENDENT_RECIPE_REVIEW.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps(result))
