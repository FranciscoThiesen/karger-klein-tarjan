#!/usr/bin/env python3
"""Finite root-owned fusion build, codegen and correctness; no capture campaign."""
import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SAN_KEYS=('ASAN_OPTIONS','UBSAN_OPTIONS')
STAGES=('build','codegen','correctness')
LOCAL_FILES=('execute.py','commands.json','README.md','CODEGEN.md','REUSED_OBJECTS.json')
CHANGED=('contraction_edge_visits','contraction_vertex_visits','initialized_slots','edge_materializations')
CHECKS=('matched_selected_prefix_control_and_shared_objects','fused_dispatch_and_guard_closure',
        'no_first_quotient_allocation_or_edge_population','original_position_ties_and_mapped_successors',
        'selected_order_terminal_branches_and_root_fields','stable_final_remap_and_added_map_dependencies',
        'unchanged_verifier_sampling_and_rng_continuation','honest_work_and_phase_scope_changes')

def require(ok,why):
    if not ok: raise RuntimeError(why)

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read(path):
    def unique(pairs):
        out={}
        for key,value in pairs:
            require(key not in out,'duplicate JSON key');out[key]=value
        return out
    before=sha(path)
    value=json.loads(Path(path).read_text(),object_pairs_hook=unique,
        parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
    require(sha(path)==before,'JSON changed during read');return value

def add(bound,path,expected=None):
    key=str(Path(path).resolve());actual=sha(key)
    require(expected is None or actual==expected,'hash mismatch: '+key)
    require(key not in bound or bound[key]==actual,'artifact changed: '+key);bound[key]=actual

def recheck(bound):
    for path,digest in bound.items():require(sha(path)==digest,'artifact drift: '+path)

def stage_folder(m,stage):return Path(m['output'])/stage

def setup():
    m=read(HERE/'commands.json');bound={}
    require(m['schema']=='kkt_fused_boruvka_commands_v1' and m['root']==str(ROOT)
        and m['parent']=='883be8c0b7723fc9e0d5aefb51fb84c28c6fe5bf'
        and tuple(m['stages'])==STAGES,'recipe/root/parent mismatch')
    output=Path(m['output']);require(output.is_absolute() and output.resolve()==output,'noncanonical output')
    for path,h in {**m['pins'],**m['source_bindings']}.items():add(bound,path,h)
    for name in LOCAL_FILES:add(bound,HERE/name)
    for profile in ('native','sanitizer'):
        for key in ('stdout','stderr'):
            path=m['historical_full'][profile][key];require(path in m['pins'],'unbound historical full stream');add(bound,path,m['pins'][path])
    labels=set()
    for item in m['commands']:
        require(item['stage'] in STAGES and item['cwd']==str(ROOT)
            and Path(item['receipt_directory'])==stage_folder(m,item['stage']),'recipe path mismatch')
        key=(item['stage'],item['label']);require(key not in labels,'duplicate command');labels.add(key)
        require(type(item['argv'])is list and all(type(x)is str for x in item['argv'])
            and Path(item['argv'][0]).is_absolute(),'ordered absolute argv required')
        require(type(item['timeout_seconds'])is int and 0<item['timeout_seconds']<=300
            and type(item['rss_limit_bytes'])is int and 0<item['rss_limit_bytes']<=12*1024**3
            and type(item['expected_exit'])is int and item['expected_exit'] in (0,1),'command limits')
        require(set(item['environment'])<=set(SAN_KEYS),'unexpected environment')
    for stage in STAGES:
        require(sum(x['stage']==stage for x in m['commands'])==m['counts'][stage]
            and type(m['stage_seconds'][stage])is int and 0<m['stage_seconds'][stage]<=7200,'stage matrix/limit')
    source=ROOT/'benchmark/scaling_investigation/run.py'
    spec=importlib.util.spec_from_file_location('fusion_existing_owner',source)
    base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
    require(base.ROOT==ROOT,'owner root mismatch')
    for path,h in base.source_inventory().items():
        require(m['source_bindings'].get(path)==h,'unbound owner/source inventory: '+path);add(bound,path,h)
    recheck(bound);return m,base,bound

def receipt(base, item, bound):
    path = Path(item['receipt_directory'])/(item['label']+'.json')
    value = read(path); add(bound, path)
    expected = item['expected_exit']
    require(value['command'] == item['argv'] and value['cwd'] == str(ROOT), 'receipt argv/cwd mismatch')
    require(type(value['exit_code']) is int and value['exit_code'] == expected
            and value['validation'] == ('failed' if expected else 'pass'), 'unexpected actual exit')
    require((value.get('error') == "RuntimeError('nonzero native exit')") if expected else 'error' not in value,
            'unexpected child error')
    require('cleanup_error' not in value and value['group_empty'] is True
            and value['native_process_may_still_be_running'] is False, 'unknown child cleanup')
    require(type(value['pgid']) is int and value['pgid'] > 0, 'invalid owned group')
    start, exited, finish = (value[k] for k in ('started_monotonic_ns','exit_monotonic_ns','finished_monotonic_ns'))
    require(all(base.uint(x) for x in (start, exited, finish)) and start <= exited <= finish
            and value['duration_s'] == (finish-start)/1e9, 'receipt interval')
    require(value['deadline_seconds'] == item['timeout_seconds']
            and value['rss_limit_bytes'] == item['rss_limit_bytes']
            and exited-start <= item['timeout_seconds']*10**9, 'receipt limits')
    clean = value['cleanup']
    require(clean['native_exit_known'] is True and clean['group_exit_known'] is True
            and clean['native_process_may_still_be_running'] is False
            and type(clean['returncode']) is int and clean['returncode'] == expected
            and clean['process_group'] == value['pgid'], 'cleanup identity')
    require(clean['group_verification']['validation'] == 'pass'
            and clean['group_verification']['members'] == [], 'surviving owned group')
    misses, peaks = 0, []
    for event in value['observations']:
        require(event['validation'] in ('pass','unavailable'), 'poisoned sample')
        misses = misses+1 if event['validation'] == 'unavailable' else 0
        require(misses < 3, 'three unavailable resource samples')
        if event['validation'] == 'pass':
            require(base.uint(event['rss_kib']) and event['rss_kib']*1024 <= item['rss_limit_bytes'], 'RSS cap')
            peaks.append(event['rss_kib']*1024)
    require(value['rss_samples'] == len(value['observations'])
            and value['peak_sampled_group_rss_bytes'] == max(peaks, default=0), 'resource summary')
    env = value['environment_policy']
    require(set(env['removed']) == {'CPATH','LIBRARY_PATH'} and set(base.EMPTY_ENVIRONMENT) <= set(env['required_empty'])
            and all(k in base.EMPTY_ENVIRONMENT or k.startswith('DYLD_') for k in env['required_empty'])
            and all(v in (None,'') for v in env['required_empty'].values()), 'unclean toolchain environment')
    for suffix, key in (('.stdout','stdout_sha256'),('.stderr','stderr_sha256')):
        add(bound, path.with_suffix(suffix), value[key])
    return value, path.with_suffix('.stdout').read_text(), path.with_suffix('.stderr').read_text()


def check_output(m,base,item,stdout,stderr):
    c=item['check'];kind=c['type']
    if kind=='exact':require(stdout==c['stdout'] and stderr==c['stderr'],'tool/SDK drift')
    elif kind=='file':require(stdout=='Mach-O 64-bit executable arm64\n' and stderr=='','binary architecture')
    elif kind=='loads':require(re.findall(r'\bcmd LC_MAIN\b(?:(?!Load command).)*?\bstacksize (\d+)',stdout,re.S)==['536870912'] and stderr=='','stack profile')
    elif kind=='rejection':
        msg=re.escape(c['message'])
        require(stdout=='' and re.search(r'(?:^|\n)[^\n]*error: (?:"'+msg+r'"|'+msg+r')(?:\n|$)',stderr),'wrong compiler rejection')
    elif kind=='disassembly':require(bool(stdout.strip()) and stderr=='','empty/diagnostic listing')
    elif kind=='helper':require(stdout==m['helper_marker']+'\n' and stderr=='','helper oracle marker')
    elif kind=='solver':
        lines=stdout.splitlines();require(stderr=='' and len(lines)==5 and stdout.endswith('\n')
            and lines[-1]==m['solver_marker'],'solver oracle marker')
        names=(*CHANGED,'phase_contraction_calls','phase_minimum_scan_calls')
        for line,(policy,api) in zip(lines[:4],(('reference','private'),('fused','private'),('reference','public'),('fused','public'))):
            pattern='OBSERVED fused_boruvka_rounds policy='+policy+' path='+api+''.join(' '+key+r'=(0|[1-9][0-9]*)' for key in names)
            match=re.fullmatch(pattern,line);require(match is not None and all(base.uint(int(v)) for v in match.groups()),'solver observation schema')
    elif kind=='full':full_rows(base,stdout,stderr)
    elif kind=='retention':require(stdout=='PASS simple_cases=28 solver_outputs=819 raw_cases=35 exhaustive_cases=35 rejected_trees=140 rejected_options=10\n'
        and stderr=='crossover_topology_attempts=1\ncrossover_topology_attempts=1\n','retention oracle')
    elif kind=='certificate':require(stdout=='PASS independent MST certificate positive and negative cases\n' and stderr=='','certificate oracle')
    elif kind=='empty':require(stdout=='' and stderr=='','unexpected compiler/linker diagnostics')
    else:raise RuntimeError('unknown output check')

def full_rows(base,stdout,stderr):
    require(stderr=='PASS 1248 positional oracle cases; 1344 independently checked full KKT records\n' and stdout.endswith('\n'),'full solver marker')
    rows=[base.strict_json(line) for line in stdout.splitlines()]
    keys=[(f,o,s) for f in range(56) for o in range(3) for s in (0,1,2,17,401,809,65537,2**32-1)]
    fields=base.work_fields();require(len(rows)==len(keys)==1344 and len(fields)==65,'full solver matrix')
    for row,key in zip(rows,keys):
        require(set(row)=={'fixture','order','seed','fingerprint','ids','stats'}
            and all(type(row[k])is int for k in ('fixture','order','seed'))
            and tuple(row[k] for k in ('fixture','order','seed'))==key
            and base.uint(row['fingerprint']) and type(row['ids'])is list
            and all(type(x)is int and -2**31<=x<2**31 for x in row['ids'])
            and row['ids']==sorted(set(row['ids'])) and set(row['stats'])==set(fields)
            and all(base.uint(x) for x in row['stats'].values()),'full solver record')
    return rows

def compare_positives(m,base):
    results={}
    folder=stage_folder(m,'correctness')
    for item in m['commands']:
        if item['stage']!='correctness':continue
        c=item['check'];key=(c['type'],c.get('profile'),c.get('policy'));require(key not in results,'duplicate positive key');results[key]=(folder/(item['label']+'.stdout')).read_text(),(folder/(item['label']+'.stderr')).read_text()
    expected={(kind,profile,None) for kind in ('helper','solver','certificate') for profile in ('native','sanitizer')}|{(kind,profile,policy) for kind in ('full','retention') for profile in ('native','sanitizer') for policy in ('reference','fused')}
    require(set(results)==expected,'positive execution matrix')
    for kind in ('helper','solver','certificate'):
        require(results[kind,'native',None]==results[kind,'sanitizer',None],kind+' native/sanitizer output differs')
    retention=[results['retention',profile,policy] for profile in ('native','sanitizer') for policy in ('reference','fused')]
    require(all(x==retention[0] for x in retention),'retention policy/profile output differs')
    for policy in ('reference','fused'):
        require(results['full','native',policy]==results['full','sanitizer',policy],'same-policy65-field native/sanitizer mismatch')
    for profile in ('native','sanitizer'):
        reference=full_rows(base,*results['full',profile,'reference']);candidate=full_rows(base,*results['full',profile,'fused'])
        historical=m['historical_full'][profile]
        require(results['full',profile,'reference']==(Path(historical['stdout']).read_text(),Path(historical['stderr']).read_text()),'fresh selected control changed')
        for a,b in zip(reference,candidate):
            require({k:v for k,v in a.items() if k!='stats'}=={k:v for k,v in b.items() if k!='stats'},'full identities/IDs differ')
            require({k:v for k,v in a['stats'].items() if k not in CHANGED}=={k:v for k,v in b['stats'].items() if k not in CHANGED},'full61-field mismatch')

def check_review(m,base,path,bound):
    path=Path(path).resolve();r=read(path)
    require(set(r)=={'schema','validation','commands_sha256','collection_sha256','checks','notes','independent_review'}
        and r['schema']=='kkt_fused_boruvka_manual_review_v1' and r['validation']=='pass'
        and r['commands_sha256']==sha(HERE/'commands.json')
        and r['collection_sha256']==sha(stage_folder(m,'codegen')/'stage.json'),'actual codegen review missing')
    require(set(r['checks'])==set(CHECKS) and all(type(v)is str and len(v.strip())>=40 for v in r['checks'].values()),'substantive observations required')
    for key in ('notes','independent_review'):
        v=r[key];require(set(v)=={'path','sha256','reviewer'} and type(v['reviewer'])is str and bool(v['reviewer']),'review note schema')
        q=Path(v['path']);require(q.is_absolute() and q.resolve()==q and len(q.read_text())>=100,'review note path/content');add(bound,q,v['sha256'])
    require(r['notes']['path']!=r['independent_review']['path'] and r['notes']['reviewer']!=r['independent_review']['reviewer'],'independent reviewers required')
    add(bound,path);recheck(bound);return r

def local_sources():return {name:sha(HERE/name) for name in LOCAL_FILES}

def replay_stage(m,base,stage,bound,record=None):
    folder=stage_folder(m,stage);path=folder/'stage.json';r=read(path) if record is None else record
    require(r['schema']=='kkt_fused_boruvka_stage_v1' and r['stage']==stage and r['validation'] in (('pass',) if record is None else ('running',))
        and 'error' not in r and r['native_process_may_still_be_running'] is False,'incomplete stage')
    require(r['manifest_sha256']==sha(HERE/'commands.json') and r['local_source_sha256']==local_sources(),'stage/source drift')
    expected_prior={s:sha(stage_folder(m,s)/'stage.json') for s in STAGES[:STAGES.index(stage)]}
    require(r['prior_stage_sha256']==expected_prior,'prior-stage drift')
    items=[x for x in m['commands'] if x['stage']==stage]
    require(r['commands_completed']==len(items)==m['counts'][stage],'stage cardinality')
    expected_receipts={str(folder/(x['label']+suffix)) for x in items for suffix in ('.json','.stdout','.stderr')}
    require(set(r['receipt_sha256'])==expected_receipts,'receipt inventory')
    for p,h in r['receipt_sha256'].items():add(bound,p,h)
    start,finish=r['started_monotonic_ns'],r['finished_monotonic_ns']
    require(base.uint(start) and base.uint(finish) and 0<=finish-start<=m['stage_seconds'][stage]*10**9,'stage interval')
    prior=start;generated={}
    for item in items:
        value,stdout,stderr=receipt(base,item,bound)
        require(prior<=value['started_monotonic_ns']<=value['finished_monotonic_ns']<=finish,'nonserial receipt');prior=value['finished_monotonic_ns']
        check_output(m,base,item,stdout,stderr)
        if '-o' in item['argv'] and item['expected_exit']==0:
            artifact=item['argv'][item['argv'].index('-o')+1];require(artifact in r['generated_sha256'],'missing product');generated[artifact]=r['generated_sha256'][artifact];add(bound,artifact,generated[artifact])
    require(r['generated_sha256']==generated,'product inventory')
    if stage=='correctness':
        review=r['manual_review'];require(type(review)is dict and set(review)=={'path','sha256'},'manual binding missing');add(bound,review['path'],review['sha256']);check_review(m,base,review['path'],bound);compare_positives(m,base)
    else:require(r['manual_review'] is None,'unexpected manual binding')
    for p,h in {**m['pins'],**m['source_bindings']}.items():require(r['bound_sha256'].get(p)==h,'stage omits frozen input')
    recheck(bound)
    if record is None:add(bound,path)
    return r

def check(stage):
    m,base,bound=setup()
    for s in STAGES[:STAGES.index(stage)+1]:r=replay_stage(m,base,s,bound)
    return r

@contextmanager
def environment(item):
    old = {k:os.environ.get(k) for k in SAN_KEYS}
    try:
        for k in SAN_KEYS:
            if k in item['environment']: os.environ[k] = item['environment'][k]
            else: os.environ.pop(k,None)
        yield
    finally:
        for k,v in old.items():
            if v is None: os.environ.pop(k,None)
            else: os.environ[k] = v


def run(stage,review_path):
    m,base,bound=setup()
    for prior in STAGES[:STAGES.index(stage)]:replay_stage(m,base,prior,bound)
    manual=None
    if stage=='correctness':
        require(review_path is not None,'actual codegen review required');review_path=Path(review_path).resolve();check_review(m,base,review_path,bound);manual={'path':str(review_path),'sha256':sha(review_path)}
    else:require(review_path is None,'manual review only belongs to correctness')
    folder=stage_folder(m,stage);folder.mkdir(parents=True,exist_ok=False)
    path=folder/'stage.json';start=time.monotonic_ns()
    saved=dict(schema='kkt_fused_boruvka_stage_v1',stage=stage,validation='running',commands_completed=0,
        manifest_sha256=sha(HERE/'commands.json'),local_source_sha256=local_sources(),
        prior_stage_sha256={s:sha(stage_folder(m,s)/'stage.json') for s in STAGES[:STAGES.index(stage)]},
        manual_review=manual,started_monotonic_ns=start,finished_monotonic_ns=None,
        receipt_sha256={},generated_sha256={},bound_sha256=dict(bound),native_process_may_still_be_running=False)
    base.write(path,saved)
    try:
        for item in (x for x in m['commands'] if x['stage']==stage):
            recheck(bound);require(time.monotonic_ns()+item['timeout_seconds']*10**9<=start+m['stage_seconds'][stage]*10**9,'remaining stage budget')
            saved['native_process_may_still_be_running']=True;base.write(path,saved)
            try:
                with environment(item):
                    try:base.run_owned(item['argv'],folder,item['label'],timeout=item['timeout_seconds'],rss_cap=item['rss_limit_bytes'])
                    except RuntimeError as error:
                        if not item['expected_exit'] or str(error)!='nonzero native exit':raise
            finally:
                for suffix in ('.json','.stdout','.stderr'):
                    q=folder/(item['label']+suffix)
                    if q.is_file():add(bound,q);saved['receipt_sha256'][str(q)]=sha(q)
                if '-o' in item['argv']:
                    product=Path(item['argv'][item['argv'].index('-o')+1])
                    if product.is_file():add(bound,product)
            _,stdout,stderr=receipt(base,item,bound);check_output(m,base,item,stdout,stderr)
            if '-o' in item['argv'] and item['expected_exit']==0:
                artifact=item['argv'][item['argv'].index('-o')+1];add(bound,artifact);saved['generated_sha256'][artifact]=sha(artifact)
            require(not base._launch_blocked and not base._sampler.poisoned,'owner cannot safely continue')
            saved['native_process_may_still_be_running']=False;saved['commands_completed']+=1;saved['bound_sha256']=dict(bound);base.write(path,saved)
            print(stage,item['label'],flush=True)
        saved['finished_monotonic_ns']=time.monotonic_ns();saved['bound_sha256']=dict(bound)
        replay_stage(m,base,stage,bound,saved);recheck(bound)
        require(time.monotonic_ns()-start<=m['stage_seconds'][stage]*10**9,'final replay ceiling');saved['validation']='pass'
    except BaseException as error:saved.update(validation='failed',error=repr(error));raise
    finally:
        saved['finished_monotonic_ns']=time.monotonic_ns();saved['bound_sha256']=dict(bound)
        saved['native_process_may_still_be_running']=bool(base._launch_blocked or (base._sampler is not None and base._sampler.poisoned))
        if saved['validation']=='pass' and (saved['native_process_may_still_be_running'] or saved['finished_monotonic_ns']-start>m['stage_seconds'][stage]*10**9):saved.update(validation='failed',error='final ownership/deadline failure')
        base.write(path,saved)
    require(saved['validation']=='pass','stage did not finalize successfully')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('run','check'));parser.add_argument('--stage',choices=STAGES,required=True);parser.add_argument('--review',type=Path);parser.add_argument('--released',action='store_true');args=parser.parse_args()
    require(args.action=='check' or args.released,'root release required')
    previous=signal.getsignal(signal.SIGTERM)
    def stop(signum,frame):raise KeyboardInterrupt('fusion execution stopped')
    signal.signal(signal.SIGTERM,stop)
    try:
        if args.action=='run':run(args.stage,args.review)
        else:check(args.stage);print('PASS saved '+args.stage+' replay; no native commands launched')
    finally:signal.signal(signal.SIGTERM,previous)
