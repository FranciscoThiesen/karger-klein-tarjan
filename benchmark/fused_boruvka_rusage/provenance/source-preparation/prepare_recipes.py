"""Source-only finite recipe assembly: reads receipts/bytes; launches nothing."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds')
OLD=Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
HERE=ROOT/'benchmark/fused_boruvka_rounds'
PREP=Path('/private/tmp/kkt-two-round-fusion-prep')
OUT=ROOT/'.build/fused-boruvka-rounds/attempt01'
BUILD=OLD/'.build/prefix-label-depth/build01'
GATE=OLD/'benchmark/results/prefix-label-depth-2026-10-16/correctness01'
CORE=Path('/private/tmp/kkt-inplace-quotient-gate02')
FULL=Path('/private/tmp/kkt-inplace-quotient-full03')
SDK='/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk'
COMP={'native':'/usr/bin/clang++','sanitizer':'/opt/homebrew/opt/llvm/bin/clang++'}
SAN=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer']
ENV={'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1:abort_on_error=1',
     'UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
NAMES=['boruvka','kruskal','prim','lca','union_find','graph_utils','verifier_v2']
FUSE='-DKKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS'
pins={};sources={};reused={};origins=[];commands=[];new_binaries=[]

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def bind(p,expected=None,target=None):
    p=Path(p).resolve();h=sha(p)
    assert expected is None or h==expected,str(p)
    target=pins if target is None else target
    assert str(p) not in target or target[str(p)]==h
    target[str(p)]=h
    return h
def receipt(p):
    p=Path(p);r=read(p);bind(p)
    assert r['exit_code']==0 and r['validation']=='pass' and r['group_empty'] is True
    assert r['native_process_may_still_be_running'] is False and 'error' not in r
    for suffix,key in [('.stdout','stdout_sha256'),('.stderr','stderr_sha256')]:bind(p.with_suffix(suffix),r[key])
    return r
def product(p,record,expected,profile,kind,role,source_record):
    p=Path(p);r=receipt(record);assert r['command'][r['command'].index('-o')+1]==str(p)
    bind(p,expected);bind(source_record)
    argv=r['command'];source=Path(argv[argv.index('-c')+1]) if '-c' in argv else None
    if source:bind(source)
    reused[str(p)]={'sha256':sha(p),'profile':profile,'instrumentation':kind,'role':role,
        'receipt':str(Path(record).resolve()),'receipt_sha256':sha(record),
        'source_record':str(Path(source_record).resolve()),'source_record_sha256':sha(source_record),
        'source':str(source) if source else None,'command':argv}
    return str(p)
def add(stage,label,argv,check,timeout=180,rss=4*1024**3,expected=0,env=None):
    commands.append({'stage':stage,'label':label,'argv':list(map(str,argv)),'cwd':str(ROOT),
        'receipt_directory':str(OUT/stage),'timeout_seconds':timeout,'rss_limit_bytes':rss,
        'expected_exit':expected,'environment':env or {},'check':check})
def compile_from(record,source,output,label,add_flags=(),remove_flags=()):
    r=receipt(record);old=r['command'];assert '-c' in old
    flags=old[3:old.index('-c')]
    flags=[('-I'+str(ROOT)) if x=='-I'+str(OLD) or x=='-I/Users/random_person/Desktop/kkt-inplace-quotient' else x for x in flags]
    flags=[x for x in flags if x not in remove_flags]
    if '-UNDEBUG' not in flags:flags.append('-UNDEBUG')
    flags+=list(add_flags)
    assert not any(x.startswith('-DNDEBUG') for x in flags)
    argv=old[:3]+flags+['-c',str(source),'-o',str(output)]
    add('build',label,argv,{'type':'empty'})
    bind(source,target=sources)
    origins.append({'label':label,'origin_receipt':str(Path(record).resolve()),'origin_argv':old,
                    'new_argv':argv,'allowed_changes':'source/output/root include, explicit -UNDEBUG, stated WORK/PHASE/test/fusion defines'})
def link(profile,label,objects,output):
    argv=['/usr/bin/arch','-arm64',COMP[profile],'-isysroot',SDK,'-L'+SDK+'/usr/lib']
    if profile=='sanitizer':argv+=SAN
    argv+=objects+['-Wl,-stack_size,0x20000000','-o',str(output)]
    add('build',label,argv,{'type':'empty'},timeout=180)
    new_binaries.append(output)
def profiles():
    for binary in new_binaries:
        add('build','file-'+binary.name,['/usr/bin/file','-b',binary],{'type':'file'},30)
        add('build','loads-'+binary.name,['/usr/bin/otool','-l',binary],{'type':'loads'},30)

# Copy exact focused closure without rewriting its ../after include.
snapshot=HERE/'source-preparation'
assert not snapshot.exists()
snapshot.mkdir()
for sub in ['before','after','focused','solver']:
    shutil.copytree(PREP/sub,snapshot/sub)
for name in ['two_round_fusion.patch','PRODUCTION_PREPARATION.json','ORIGINS.json','SOURCE_CHECKS.json',
             'INDEPENDENT_PRODUCTION_REVIEW.md','INDEPENDENT_PRODUCTION_REVIEW.json']:
    shutil.copyfile(PREP/name,snapshot/name)

b=read(BUILD/'build.json');g=read(GATE/'gate.json');core=read(CORE/'core.json');full=read(FULL/'full.json')
assert all(x['validation']=='pass' for x in [b,g,core,full])
for f in [BUILD/'build.json',GATE/'gate.json',CORE/'core.json',FULL/'full.json']:bind(f)
assert b['sdk']==SDK and g['sdk']==SDK
assert ENV==g['sanitizer_options']

# Reconstruct the existing owner's inventory without importing the owner.
native_sources=['boruvka/boruvka.cpp','kruskal/kruskal.cpp','prim/prim.cpp','lca/lca.cpp',
    'union_find/union_find.cpp','graph_utils/graph_utils.cpp','verifier/verifier_v2.cpp','kkt/kkt.cpp']
owner_helpers=['run_mst_search.py','analyze_mst_search.py','run_crossover.py','analyze_continuation.py',
    'crossover_clocks.py','run_crossover_baselines.py','recover_mst_search.py']
inventory=set(ROOT.glob('*/*.hpp'))|{ROOT/n for n in native_sources}
inventory|={ROOT/'benchmark/scaling_investigation/diagnostic.cpp',ROOT/'benchmark/scaling_investigation/run.py',ROOT/'docs/scaling-investigation/PROTOCOL.md'}
inventory|={ROOT/'benchmark'/n for n in owner_helpers}
for f in inventory:bind(f,target=sources)
for f in snapshot.rglob('*'):
    if f.is_file():bind(f,target=sources)
for name in ['solver_test.cpp','observe.cpp','observation.hpp']:bind(HERE/name,target=sources)
counterpart=[]
for old,h in b['source_sha256'].items():
    p=Path(old);bind(p,h)
    new=ROOT/p.relative_to(OLD)
    if new.suffix in ('.cpp','.hpp','.py') and new.exists():
        bind(new,target=sources)
        changed=new.relative_to(ROOT).as_posix() in ['kkt/kkt.cpp','kkt/experimental_multigraph_contraction.hpp']
        assert changed or sha(new)==h,str(new)
        counterpart.append({'old':old,'new':str(new),'old_sha256':h,'new_sha256':sha(new),'authorized_production_change':changed})

# Four actual compiler/SDK identity commands are fresh; expected bytes come
# from previously completed receipts, not an invented compiler description.
for profile in ['native','sanitizer']:
    for name in ['compiler-version','sdk']:
        p=CORE/('focused-'+profile)/(name+'.json');r=receipt(p)
        add('build',profile+'-'+name,r['command'],{'type':'exact','stdout':p.with_suffix('.stdout').read_text(),
                                                  'stderr':p.with_suffix('.stderr').read_text()},30)

objects={};diag_main={};kkt_templates={}
for kind in ['reference','work','phase']:
    variant='prefix-'+kind;mapping=b['variants'][variant]['objects'];folder=BUILD/variant
    objects['native',kind]=[product(folder/(name+'.o'),folder/('compile-'+str(i)+'.json'),
        mapping[variant+'/'+name+'.o'],'native',kind,name,BUILD/'build.json') for i,name in enumerate(NAMES)]
    diag_main[kind]=product(folder/'diagnostic.o',folder/'compile-8.json',mapping[variant+'/diagnostic.o'],
        'native',kind,'diagnostic-main',BUILD/'build.json')
    kkt_templates['native',kind]=folder/'compile-7.json'
for kind in ['reference','work']:
    folder=GATE/'sanitizer';objs=[]
    for name in NAMES:
        p=folder/f'prefix-{kind}-{name}.o'
        objs.append(product(p,folder/f'compile-prefix-{kind}-{name}.json',g['bound_sha256'][str(p)],
                            'sanitizer',kind,name,GATE/'gate.json'))
    objects['sanitizer',kind]=objs
    kkt_templates['sanitizer',kind]=folder/f'compile-prefix-{kind}-kkt.json'

kkt_objects={};diagnostics={};full_bins={};retention_bins={};helper_bins={};solver_bins={}
for (profile,kind),template in kkt_templates.items():
    for policy in ['reference','fused']:
        out=OUT/'build'/f'{profile}-{kind}-{policy}-kkt.o';kkt_objects[profile,kind,policy]=str(out)
        compile_from(template,ROOT/'kkt/kkt.cpp',out,'compile-'+out.stem,[FUSE] if policy=='fused' else [])
        if profile=='native':
            binary=OUT/'build'/f'native-{kind}-{policy}-diagnostic';diagnostics[kind,policy]=binary
            link(profile,'link-'+binary.name,objects[profile,kind]+[str(out),diag_main[kind]],binary)

historical={}
for profile in ['native','sanitizer']:
    folder=GATE/profile
    for test,kind,binmap,checktype in [('edge_verifier_view_test','work',full_bins,'full'),('retention_control_test','reference',retention_bins,'retention')]:
        main=folder/f'prefix-{test}-main.o'
        main=product(main,folder/f'compile-prefix-{test}-main.json',g['bound_sha256'][str(main)],profile,kind,test+'-main',GATE/'gate.json')
        # The actual source plus all original gate-bound test headers are pinned.
        for old,h in g['bound_sha256'].items():
            if old.startswith(str(OLD)+'/test/') and Path(old).suffix in ('.cpp','.hpp'):bind(old,h)
        for policy in ['reference','fused']:
            binary=OUT/'build'/f'{profile}-{policy}-{checktype}';binmap[profile,policy]=binary
            link(profile,'link-'+binary.name,objects[profile,kind]+[kkt_objects[profile,kind,policy],main],binary)
    historical[profile]={suffix:str(folder/('positive-prefix-edge_verifier_view_test.'+suffix)) for suffix in ['stdout','stderr']}
    hist=folder/'positive-prefix-edge_verifier_view_test.json';receipt(hist)
    for f in historical[profile].values():bind(f)

    # Same WORK+PHASE verifier profile as the prior private solver observation.
    vf=CORE/('focused-'+profile)/'verifier.o'
    verifier=product(vf,CORE/('focused-'+profile)/'compile-verifier.json',core['generated_sha256'][str(vf)],profile,'work+phase','solver-verifier',CORE/'core.json')
    assert '-DKKT_ENABLE_WORK_STATS' in reused[verifier]['command'] and '-DKKT_ENABLE_PHASE_STATS' in reused[verifier]['command']
    # Its selected-prefix verifier/header closure is unchanged; verify both
    # physical trees rather than treating a path difference as equivalence.
    origin_root=Path('/Users/random_person/Desktop/kkt-inplace-quotient')
    for name in ['verifier/verifier_v2.cpp','verifier/verifier_v2.hpp','verifier/experimental_compressed_queries.hpp',
                 'verifier/experimental_depth_queries.hpp','verifier/experimental_prefix_label_depth.hpp','verifier/median_table.hpp',
                 'common/work_stats.hpp','common/phase_stats.hpp','common/edge.hpp','kkt/kkt.hpp']:
        assert (origin_root/name).read_bytes()==(ROOT/name).read_bytes(),name
        bind(origin_root/name);bind(ROOT/name,target=sources)
    # Reuse exact observer compile profile, replacing only source/output/test macro.
    template=CORE/('focused-'+profile)/'compile-verifier.json'
    common=['-DKKT_EXPERIMENT_PACKED_MINIMUM','-DKKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP']
    remove=['-DKKT_EXPERIMENT_PREFIX_LABEL_DEPTH']
    observer_objects=[]
    for policy in ['reference','fused']:
        obj=OUT/'build'/f'{profile}-observe-{policy}.o';observer_objects.append(str(obj))
        extra=common+(['-DKKT_FUSION_TEST_CANDIDATE',FUSE] if policy=='fused' else [])
        compile_from(template,HERE/'observe.cpp',obj,'compile-'+obj.stem,extra,remove)
    solver_main=OUT/'build'/f'{profile}-solver-main.o'
    compile_from(template,HERE/'solver_test.cpp',solver_main,'compile-'+solver_main.stem,common,remove)
    solver=OUT/'build'/f'{profile}-solver';solver_bins[profile]=solver
    link(profile,'link-'+solver.name,observer_objects+[verifier,str(solver_main)],solver)
    helper_main=OUT/'build'/f'{profile}-helper-main.o'
    compile_from(template,snapshot/'focused/focused_test.cpp',helper_main,'compile-'+helper_main.stem,common,remove)
    helper=OUT/'build'/f'{profile}-helper';helper_bins[profile]=helper
    link(profile,'link-'+helper.name,[str(helper_main)],helper)

profiles()
base=next(c['argv'] for c in commands if c['label']=='compile-native-reference-fused-kkt')
for flag,short in [('-DKKT_EXPERIMENT_RETAIN_PARALLEL','retain'),('-DKKT_EXPERIMENT_PACKED_MINIMUM','packed'),('-DKKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP','compose')]:
    argv=[x for x in base[:base.index('-c')] if x!=flag]+['-fsyntax-only',str(ROOT/'kkt/kkt.cpp')]
    add('build','reject-missing-'+short,argv,{'type':'rejection','message':'two-round fusion requires retained parallel, packed minimum and composed quotient map'},expected=1)

for kind in ['reference','phase']:
    for policy in ['reference','fused']:
        for target,suffix in [(kkt_objects['native',kind,policy],'kkt'),(diagnostics[kind,policy],'linked')]:
            add('codegen',f'{kind}-{policy}-{suffix}',
                ['/usr/bin/arch','-arm64','/opt/homebrew/opt/llvm/bin/llvm-objdump','--disassemble','--demangle','--reloc',str(target)],
                {'type':'disassembly'},timeout=60)

certificate={}
for profile in ['native','sanitizer']:
    folder=FULL/('full-'+profile);binary=folder/'certificate'
    certificate[profile]=product(binary,folder/'link-certificate.json',full['generated_sha256'][str(binary)],profile,'plain','standalone-certificate',FULL/'full.json')
    receipt(folder/'file-certificate.json');receipt(folder/'loads-certificate.json');receipt(folder/'run-certificate.json')
    main=folder/'certificate-main.o';r=receipt(folder/'compile-certificate-main.json');bind(main,full['generated_sha256'][str(main)])
    bind(r['command'][r['command'].index('-c')+1])
    for kind,binary in [('helper',helper_bins[profile]),('solver',solver_bins[profile])]:
        add('correctness',profile+'-'+kind,['/usr/bin/arch','-arm64',binary],{'type':kind,'profile':profile},300,12*1024**3,env=ENV if profile=='sanitizer' else {})
    for policy in ['reference','fused']:
        for kind,bins in [('full',full_bins),('retention',retention_bins)]:
            add('correctness',f'{profile}-{policy}-{kind}',['/usr/bin/arch','-arm64',bins[profile,policy]],
                {'type':kind,'profile':profile,'policy':policy},300,12*1024**3,env=ENV if profile=='sanitizer' else {})
    add('correctness',profile+'-certificate',['/usr/bin/arch','-arm64',certificate[profile]],
        {'type':'certificate','profile':profile},300,12*1024**3,env=ENV if profile=='sanitizer' else {})

helper_marker=read(snapshot/'focused/FOCUSED_PREPARATION.json')['positive_marker']
solver_marker=read(snapshot/'solver/PREPARATION.json')['success_marker']
counts={s:sum(c['stage']==s for c in commands) for s in ['build','codegen','correctness']}
assert counts=={'build':79,'codegen':8,'correctness':14},counts
assert len(new_binaries)==18 and len({(c['stage'],c['label']) for c in commands})==len(commands)
for c in commands:
    if '-o' in c['argv']:assert Path(c['argv'][c['argv'].index('-o')+1]).parent==OUT/'build'
assert not OUT.exists()
reuse={'schema':'kkt_fused_boruvka_reused_products_v1','status':'source-bound-existing-products-only','objects':reused,
       'same_source_counterparts':counterpart,'old_build_record_sha256':sha(BUILD/'build.json'),
       'old_correctness_record_sha256':sha(GATE/'gate.json'),'reused_product_count':len(reused)}
(HERE/'REUSED_OBJECTS.json').write_text(json.dumps(reuse,indent=2,sort_keys=True)+'\n')
bind(HERE/'REUSED_OBJECTS.json')
manifest={'schema':'kkt_fused_boruvka_commands_v1','status':'source-only-unexecuted','root':str(ROOT),
    'parent':'883be8c0b7723fc9e0d5aefb51fb84c28c6fe5bf','output':str(OUT),'stages':['build','codegen','correctness'],
    'counts':counts,'stage_seconds':{'build':7200,'codegen':900,'correctness':7200},'pins':pins,'source_bindings':sources,
    'commands':commands,'helper_marker':helper_marker,'solver_marker':solver_marker,'historical_full':historical}
(HERE/'commands.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
recipe_origins={'schema':'kkt_fused_boruvka_recipe_origins_v1','commands_sha256':sha(HERE/'commands.json'),
    'reused_products_sha256':sha(HERE/'REUSED_OBJECTS.json'),'fresh_compile_origins':origins,
    'counts':counts,'fresh_compile_count':18,'new_links':18,'new_binary_inspections':36,
    'identities':4,'prerequisite_rejections':3,'existing_certificate_executions':2,
    'notes':['SDK library directory precedes any default local library search.','No nested old-controller replay; original successful receipts/products are hash-bound.',
             'Fresh reference and fused use same shared seven non-KKT objects per profile.','Plain retention main and production are entirely free of WORK/PHASE.',
             'Historical full streams remain pinned; fresh reference must match exactly.','Four intentional work fields remain in raw full outputs; no projection into the old scaling validator.']}
(HERE/'RECIPE_ORIGINS.json').write_text(json.dumps(recipe_origins,indent=2,sort_keys=True)+'\n')
print(json.dumps({'commands':counts,'pins':len(pins),'sources':len(sources),'reused_products':len(reused),
    'commands_sha256':sha(HERE/'commands.json'),'reuse_sha256':sha(HERE/'REUSED_OBJECTS.json'),'origins_sha256':sha(HERE/'RECIPE_ORIGINS.json')},indent=2))
