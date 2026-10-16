#!/usr/bin/env python3
"""Bounded counts-only LCA branch diagnostic. Prepared source, no timing claims."""
import argparse
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCH = ['/usr/bin/arch', '-arm64']
NATIVE = '/usr/bin/clang++'
SANITIZER = '/opt/homebrew/opt/llvm/bin/clang++'
OBJDUMP = '/opt/homebrew/opt/llvm/bin/llvm-objdump'
OBSERVER = '-DKKT_DIAGNOSTIC_LCA_BRANCHES'
SAN_FLAGS = ['-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-fno-omit-frame-pointer']
SAN_ENV = {'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1:abort_on_error=1',
           'UBSAN_OPTIONS':'halt_on_error=1:print_stacktrace=1'}
RSS = 12*1024**3
CHILD_SECONDS = 300
BUILD_SECONDS = CORRECTNESS_SECONDS = 3600
CAPTURE_SECONDS = 7200
POLICIES = ('off', 'on')
PROFILES = ('native', 'sanitizer')
MODIFIED = {'verifier/experimental_depth_queries.hpp', 'common/lca_branch_diagnostic.hpp'}
PACKAGED = ('run.py','parser.py','test_run.py','test_parser.py','PROTOCOL.md','INSTALL.md',
            'diagnostic_wrapper.cpp','focused_test.cpp','driver/diagnostic.cpp',
            'DESIGN.md','RUN_DESIGN.md','INDEPENDENT_SOURCE_REVIEW.md','INDEPENDENT_GATE_DESIGN_REVIEW.md',
            'INDEPENDENT_PARSER_REVIEW.md','diagnostic.patch',
            'before/verifier/experimental_depth_queries.hpp','before/common/phase_stats.hpp',
            'before/common/work_stats.hpp','after/verifier/experimental_depth_queries.hpp',
            'after/common/lca_branch_diagnostic.hpp','after/common/phase_stats.hpp','after/common/work_stats.hpp')


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result


def require(ok, why):
    if not ok: raise RuntimeError(why)


def cases(small=False):
    sizes = (1024,) if small else (1024,16384,262144,1048576)
    return [dict(family=f,n=n,graph_seed=g,sampling_seed=3001)
            for gi,g in enumerate((19000013,19000043))
            for n in (sizes if gi == 0 else tuple(reversed(sizes)))
            for f in ('leaf_hierarchy4','leaf_shuffled4','gnm_random')]


def inventory(parent):
    return {str(HERE/name):parent.sha(HERE/name) for name in PACKAGED}


def merge(parent, target, source):
    for path,digest in source.items(): parent.add(target,path,digest)


def prerequisites(paths):
    """Bind accepted bytes/objects, not an inferred new repository commit."""
    parent = module('lca_branch_packed_parent',ROOT/'benchmark/packed_minimum/run.py')
    google = module('lca_branch_packed_google',ROOT/'benchmark/packed_minimum/google.py')
    build_path = Path(paths['accepted_build']).resolve()
    build,bound = parent.check_build(build_path)
    work_info,work_rows,proof = parent.load(Path(paths['work']).resolve()); merge(parent,bound,proof)
    require(work_info['mode']=='work' and work_info['build_record']==str(build_path)
            and work_info['build_record_sha256']==parent.sha(build_path),'work prerequisite uses another build')
    correctness_path = Path(paths['correctness']).resolve()
    gate,digest = parent.read(correctness_path); parent.add(bound,correctness_path,digest)
    require(gate.get('schema')=='kkt_packed_correctness_v1' and gate.get('validation')=='pass'
            and 'error' not in gate and all(gate.get(k) is True for k in
            ('native_pass','sanitizers_pass','owned_groups_empty'))
            and gate.get('native_process_may_still_be_running') is False
            and gate.get('build_record')==str(build_path)
            and gate.get('build_record_sha256')==parent.sha(build_path)
            and gate.get('source_sha256')==build['source_sha256'], 'incomplete exact accepted correctness gate')
    require(type(gate.get('bound_sha256')) is dict and gate['bound_sha256'],'unbound accepted correctness')
    merge(parent,bound,gate['bound_sha256'])
    google_path = Path(paths['google']).resolve()
    google_info,_,proof = google.load(google_path); merge(parent,bound,proof)
    google_build,_ = parent.read(google_info['build_record'])
    require(google_build['candidate_build']==str(build_path)
            and google_build['candidate_build_sha256']==parent.sha(build_path),'completed Google uses another build')
    expected = {}
    parser = module('lca_branch_parser',HERE/'parser.py')
    for case in cases():
        values = [r for r in work_rows if r['policy']=='packed' and parent.identity(r)==parent.identity(case)]
        values.sort(key=lambda r:r['repetition'])
        require(len(values)==2 and [r['repetition'] for r in values]==[0,1]
                and values[0]['work']==values[1]['work'],'missing two accepted packed work rows')
        # load() has already validated the raw capture and adds analysis labels.
        # Project only the literal original schema; never pass its extra labels
        # to the independent exact-schema parser.
        require(all(parser.RAW_FIELDS <= set(r) for r in values),'accepted raw schema missing fields')
        expected[parent.identity(case)] = [{k:r[k] for k in parser.RAW_FIELDS} for r in values]
    merge(parent,bound,inventory(parent))
    for name in ('verifier/experimental_depth_queries.hpp','common/phase_stats.hpp','common/work_stats.hpp'):
        require(parent.sha(HERE/'before'/name)==build['source_sha256'][str(ROOT/name)],'original header snapshot differs')
    for name in ('common/phase_stats.hpp','common/work_stats.hpp'):
        require(parent.sha(HERE/'after'/name)==build['source_sha256'][str(ROOT/name)],'shared observer header snapshot differs')
    require(parent.sha(HERE/'driver/diagnostic.cpp')==build['source_sha256'][str(ROOT/'benchmark/scaling_investigation/diagnostic.cpp')],
            'driver snapshot differs from accepted driver')
    parent.base.recheck(bound)
    return dict(parent=parent,base=parent.base,build=build,build_path=build_path,bound=bound,
                expected=expected,parser=parser,paths={k:str(Path(v).resolve()) for k,v in paths.items()})


def overlay_sources(context, out, create=False):
    parent,build = context['parent'],context['build']
    expected = {}
    for original,digest in build['source_sha256'].items():
        path = Path(original)
        if path.is_relative_to(ROOT) and path.suffix in ('.cpp','.hpp'):
            expected[str(path.relative_to(ROOT))] = (path,digest)
    require('verifier/verifier_v2.cpp' in expected and 'verifier/experimental_depth_queries.hpp' in expected,
            'accepted source inventory missing verifier')
    expected.update({name:(HERE/'after'/name,parent.sha(HERE/'after'/name)) for name in MODIFIED})
    result = {}
    for relative,(source,digest) in sorted(expected.items()):
        destination = out/'overlay'/relative
        if create:
            destination.parent.mkdir(parents=True,exist_ok=True)
            with destination.open('xb') as stream: stream.write(source.read_bytes())
        require(parent.sha(destination)==digest,'source overlay changed: '+relative)
        result[str(destination)] = digest
    actual = {str(p) for p in (out/'overlay').rglob('*') if p.is_file()}
    require(actual==set(result),'extra/missing source overlay files')
    original = {str(Path(p).relative_to(ROOT)):h for p,h in build['source_sha256'].items()
                if Path(p).is_relative_to(ROOT) and Path(p).suffix in ('.cpp','.hpp')}
    differences = {name for name,(_,h) in expected.items() if original.get(name)!=h}
    require(differences==MODIFIED,'overlay has unrelated source changes')
    return result


def recipe(context, out):
    """Deterministic argv/output plan; actual owned receipts are separate facts."""
    parent,base,build = context['parent'],context['base'],context['build']
    steps,variants = [],{}
    def step(profile,label,argv,*,product=None,role='command',timeout=300,rss=RSS):
        steps.append(dict(profile=profile,label=label,command=argv,product=str(product) if product else None,
                          role=role,max_seconds=timeout,rss_bytes=rss))
    def compile(profile,compiler,flags,label,source,macros):
        obj=out/profile/(label+'.o')
        step(profile,'compile-'+label,ARCH+[compiler]+flags+macros+['-c',str(source),'-o',str(obj)],
             product=obj,timeout=180,rss=4*1024**3)
        return obj
    def link(profile,compiler,label,objects,sanitized):
        binary=out/profile/label
        step(profile,'link-'+label,ARCH+[compiler,'-isysroot',build['sdk'],'-L'+build['sdk']+'/usr/lib']
             +(SAN_FLAGS if sanitized else [])+list(map(str,objects))+['-Wl,-stack_size,0x20000000','-o',str(binary)],
             product=binary,timeout=60)
        step(profile,'file-'+label,['/usr/bin/file','-b',str(binary)],role='file',timeout=30)
        step(profile,'loads-'+label,['/usr/bin/otool','-l',str(binary)],role='loads',timeout=30)
        return binary
    accepted=context['build_path'].parent/'packed-work'
    for profile,compiler in (('native',NATIVE),('sanitizer',SANITIZER)):
        sanitized=profile=='sanitizer'
        flags=['-I'+str(out/'overlay')]+list(build['base_flags'])
        require(flags.count('-O3')==1 and not any('NDEBUG' in f for f in flags),'unexpected accepted flags')
        if sanitized:
            flags[flags.index('-O3')]='-O1';flags+=['-g']+SAN_FLAGS
        step(profile,'compiler-version',ARCH+[compiler,'--version'],role='compiler',timeout=30)
        step(profile,'sdk',ARCH+['/usr/bin/xcrun','--show-sdk-path'],role='sdk',timeout=30)
        objects={}
        for source in base.SOURCES:
            if source=='verifier/verifier_v2.cpp': continue
            objects[source]=(compile(profile,compiler,flags,Path(source).stem,ROOT/source,parent.defines('packed','work',source))
                             if sanitized else accepted/(Path(source).stem+'.o'))
        off=(compile(profile,compiler,flags,'verifier-off',ROOT/'verifier/verifier_v2.cpp',parent.defines('packed','work','verifier/verifier_v2.cpp'))
             if sanitized else accepted/'verifier_v2.o')
        on=compile(profile,compiler,flags,'verifier-on',out/'overlay/verifier/verifier_v2.cpp',
                   parent.defines('packed','work','verifier/verifier_v2.cpp')+[OBSERVER])
        main=compile(profile,compiler,flags,'wrapper',HERE/'diagnostic_wrapper.cpp',parent.defines('packed','work','diagnostic_wrapper.cpp'))
        for policy,verifier in (('off',off),('on',on)):
            linked=[verifier if source=='verifier/verifier_v2.cpp' else objects[source] for source in base.SOURCES]+[main]
            binary=link(profile,compiler,'wrapper-'+policy,linked,sanitized)
            variants[profile+'-'+policy]=dict(binary=str(binary),objects=list(map(str,linked)),
                verifier=str(verifier),wrapper=str(main),kkt=str(objects['kkt/kkt.cpp']))
        for ndebug in (False,True):
            label='focused-'+('ndebug' if ndebug else 'assertions')
            obj=compile(profile,compiler,flags,label,HERE/'focused_test.cpp',
                        parent.defines('packed','work','focused_test.cpp')+(['-DNDEBUG'] if ndebug else []))
            binary=link(profile,compiler,label,[obj],sanitized)
            variants[profile+'-'+label]=dict(binary=str(binary),objects=[str(obj)])
    return steps,variants


@contextmanager
def environment(sanitized):
    previous={key:os.environ.get(key) for key in SAN_ENV}
    try:
        for key,value in SAN_ENV.items():
            if sanitized: os.environ[key]=value
            else: os.environ.pop(key,None)
        yield
    finally:
        for key,value in previous.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value


def check_receipt(context,path,command,bound,expected_exit=0,max_seconds=300,rss=RSS):
    """Expected-negative exits are validated as failed native receipts, never rewritten."""
    parent,base=context['parent'],context['base']
    receipt,digest=parent.read(path);parent.add(bound,path,digest)
    require(receipt['command']==command and receipt['cwd']==str(ROOT),'child command/cwd drift')
    require(type(receipt['exit_code']) is int and receipt['exit_code']==expected_exit,'unexpected native exit')
    if expected_exit:
        require(receipt['validation']=='failed' and receipt.get('error')=="RuntimeError('nonzero native exit')",
                'negative child failed for an unintended reason')
    else:
        require(receipt['validation']=='pass' and 'error' not in receipt,'positive child did not pass')
    require('cleanup_error' not in receipt and receipt['group_empty'] is True
            and receipt['native_process_may_still_be_running'] is False,'unknown/surviving native group')
    require(type(receipt['pgid']) is int and receipt['pgid']>0,'invalid process group')
    start,exited,finished=[receipt[k] for k in ('started_monotonic_ns','exit_monotonic_ns','finished_monotonic_ns')]
    require(all(base.uint(x) for x in (start,exited,finished)) and start<=exited<=finished,'child interval')
    require(receipt['duration_s']==(finished-start)/1e9,'child duration drift')
    require(type(receipt['deadline_seconds']) in (int,float) and 0<receipt['deadline_seconds']<=max_seconds
            and exited-start<=receipt['deadline_seconds']*1e9,'child deadline')
    require(receipt['rss_limit_bytes']==rss,'child RSS cap drift')
    cleanup=receipt['cleanup']
    require(cleanup.get('native_exit_known') is True and cleanup.get('group_exit_known') is True
            and cleanup.get('native_process_may_still_be_running') is False
            and type(cleanup.get('returncode')) is int and cleanup['returncode']==expected_exit
            and cleanup.get('process_group')==receipt['pgid'],'cleanup identity/exit mismatch')
    require(cleanup['group_verification']['validation']=='pass'
            and cleanup['group_verification']['members']==[],'final group is not empty')
    failed=0
    peaks=[]
    for item in receipt['observations']:
        require(item['validation'] in ('pass','unavailable'),'poisoned observation')
        failed=failed+1 if item['validation']=='unavailable' else 0
        require(failed<3,'three unavailable resource observations')
        if item['validation']=='pass':
            require(base.uint(item['rss_kib']) and item['rss_kib']*1024<=rss,'RSS ceiling');peaks.append(item['rss_kib']*1024)
    require(type(receipt['rss_samples']) is int and receipt['rss_samples']==len(receipt['observations'])
            and receipt['peak_sampled_group_rss_bytes']==max(peaks,default=0),'resource summary drift')
    policy=receipt['environment_policy']
    require(set(policy['removed'])=={'CPATH','LIBRARY_PATH'}
            and set(base.EMPTY_ENVIRONMENT)<=set(policy['required_empty'])
            and all(k in base.EMPTY_ENVIRONMENT or k.startswith('DYLD_') for k in policy['required_empty'])
            and all(x in (None,'') for x in policy['required_empty'].values()),'dirty toolchain environment')
    for suffix,key in (('.stdout','stdout_sha256'),('.stderr','stderr_sha256')):
        parent.add(bound,Path(path).with_suffix(suffix),receipt[key])
    return receipt


class Campaign:
    def __init__(self,context,out,limit):
        self.context,self.out,self.limit=context,out,limit
        self.started=time.monotonic_ns();self.previous=self.started;self.commands=[]
    def child(self,profile,label,command,*,expected_exit=0,max_seconds=300,rss=RSS):
        context=self.context;parent,base=context['parent'],context['base'];bound=context['bound']
        base.recheck(bound);remaining=self.limit-(time.monotonic_ns()-self.started)/1e9
        require(remaining>0,'campaign deadline')
        timeout=min(max_seconds,remaining);folder=self.out/profile;folder.mkdir(parents=True,exist_ok=True)
        effective={k:os.environ.get(k) for k in SAN_ENV}
        require(effective==({**SAN_ENV} if profile=='sanitizer' else dict.fromkeys(SAN_ENV)), 'sanitizer environment mismatch')
        try:
            base.run_owned(command,folder,label,timeout=timeout,rss_cap=rss)
        except RuntimeError as error:
            if not expected_exit or str(error)!='nonzero native exit': raise
        require(not base._launch_blocked and not base.sampler().poisoned,'unsafe continuation')
        receipt_path=folder/(label+'.json')
        receipt=check_receipt(context,receipt_path,command,bound,expected_exit,max_seconds,rss)
        require(receipt['deadline_seconds']==timeout,'actual timeout differs')
        now=time.monotonic_ns()
        require(self.previous<=receipt['started_monotonic_ns']<=receipt['finished_monotonic_ns']<=now
                and now-self.started<=self.limit*1e9,'nonserial or late campaign child')
        self.previous=receipt['finished_monotonic_ns']
        self.commands.append(dict(profile=profile,label=label,command=command,expected_exit=expected_exit,
            max_seconds=max_seconds,rss_bytes=rss,receipt=str(receipt_path),sanitizer_environment=effective))
        return receipt_path.with_suffix('.stdout').read_text(),receipt_path.with_suffix('.stderr').read_text()


def validate_campaign(context,info,out,limit,expected_steps):
    parent,base=context['parent'],context['base'];bound=context['bound']
    begin,end=info['started_monotonic_ns'],info['finished_monotonic_ns']
    require(base.uint(begin) and base.uint(end) and 0<=end-begin<=limit*1e9,'campaign interval')
    require(len(info['commands'])==len(expected_steps),'incomplete command matrix')
    previous=begin
    for saved,step in zip(info['commands'],expected_steps):
        expected=dict(profile=step['profile'],label=step['label'],command=step['command'],
            expected_exit=step.get('expected_exit',0),max_seconds=step['max_seconds'],rss_bytes=step['rss_bytes'],
            receipt=str(out/step['profile']/(step['label']+'.json')),
            sanitizer_environment=SAN_ENV if step['profile']=='sanitizer' else dict.fromkeys(SAN_ENV))
        require(parent.exact(saved,expected),'command matrix/order/environment drift')
        receipt=check_receipt(context,Path(saved['receipt']),saved['command'],bound,
                              saved['expected_exit'],saved['max_seconds'],saved['rss_bytes'])
        require(previous<=receipt['started_monotonic_ns']<=receipt['finished_monotonic_ns']<=end,'overlapping/outside child')
        previous=receipt['finished_monotonic_ns']


def checked_profile(context,step,stdout,stderr):
    # Compiler/linker diagnostics are retained verbatim and actual exit zero is
    # required by the owned receipt. Inspection commands have exact profiles.
    if step['role']!='command':require(stderr=='','profile inspection wrote diagnostics')
    if step['role']=='compiler':
        if step['profile']=='native':require(stdout==context['build']['compiler'],'native compiler changed')
        else:require(re.search(r'\bclang version 22(?:\.|\s)',stdout) and 'Target: arm64-' in stdout
                     and 'Apple clang' not in stdout,'sanitizer compiler changed')
    elif step['role']=='sdk':require(stdout.strip()==context['build']['sdk'],'SDK changed')
    elif step['role']=='file':require(stdout=='Mach-O 64-bit executable arm64\n','non-native binary')
    elif step['role']=='loads':
        require(re.findall(r'\bcmd LC_MAIN\b(?:(?!Load command).)*?\bstacksize (\d+)',stdout,re.S)==['536870912'],
                'missing/duplicate 512 MiB stack')


def finish_record(context,campaign,info,path):
    finished=time.monotonic_ns()
    late=info.get('validation')=='pass' and finished-campaign.started>campaign.limit*1e9
    if late:info.update(validation='failed',error="RuntimeError('campaign finalization exceeded deadline')")
    info.update(finished_monotonic_ns=finished,bound_sha256=context['bound'],
                native_process_may_still_be_running=context['base']._launch_blocked)
    context['parent'].write(path,info)
    require(not late,'campaign finalization exceeded deadline')


def build(out,paths):
    out=Path(out).resolve()
    context=prerequisites(paths);parent=context['parent'];out.mkdir(parents=True,exist_ok=False)
    overlay=overlay_sources(context,out,create=True);merge(parent,context['bound'],overlay)
    for compiler in (NATIVE,SANITIZER):parent.add(context['bound'],compiler)
    steps,variants=recipe(context,out);campaign=Campaign(context,out,BUILD_SECONDS)
    info=dict(schema='kkt_lca_branch_build_v1',validation='running',prerequisites=context['paths'],
        accepted_build_sha256=parent.sha(context['build_path']),source_sha256=inventory(parent),overlay_sha256=overlay,
        started_monotonic_ns=campaign.started,commands=campaign.commands,variants=variants,products_sha256={},
        leak_detection=False,sanitizer_environment=SAN_ENV,identity='Accepted packed build hash and source/object inventory; no inferred commit.')
    parent.write(out/'build.json',info)
    try:
        for step in steps:
            with environment(step['profile']=='sanitizer'):
                stdout,stderr=campaign.child(step['profile'],step['label'],step['command'],max_seconds=step['max_seconds'],rss=step['rss_bytes'])
            checked_profile(context,step,stdout,stderr)
            if step['product']:
                parent.add(context['bound'],step['product']);info['products_sha256'][step['product']]=parent.sha(step['product'])
        context['base'].recheck(context['bound']);info['validation']='pass'
    except BaseException as error:info.update(validation='failed',error=repr(error));raise
    finally:finish_record(context,campaign,info,out/'build.json')


def check_build(path):
    path=Path(path).resolve()
    parent=module('lca_branch_record_reader',ROOT/'benchmark/packed_minimum/run.py')
    info,digest=parent.read(path);out=path.parent
    require(info['schema']=='kkt_lca_branch_build_v1' and info['validation']=='pass'
            and 'error' not in info and info['native_process_may_still_be_running'] is False,'incomplete diagnostic build')
    require(info['leak_detection'] is False and info['sanitizer_environment']==SAN_ENV,'sanitizer build configuration drift')
    context=prerequisites(info['prerequisites']);parent=context['parent']
    require(info['accepted_build_sha256']==parent.sha(context['build_path']) and info['source_sha256']==inventory(parent),
            'diagnostic parent/source identity drift')
    overlay=overlay_sources(context,out);require(overlay==info['overlay_sha256'],'overlay inventory drift')
    merge(parent,context['bound'],overlay)
    for compiler in (NATIVE,SANITIZER):parent.add(context['bound'],compiler)
    steps,variants=recipe(context,out);require(parent.exact(variants,info['variants']),'linked object/binary recipe drift')
    require(set(info['products_sha256'])=={s['product'] for s in steps if s['product']},'missing native build product identities')
    merge(parent,context['bound'],info['products_sha256'])
    validate_campaign(context,info,out,BUILD_SECONDS,steps)
    for step in steps:
        prefix=out/step['profile']/step['label']
        checked_profile(context,step,prefix.with_suffix('.stdout').read_text(),prefix.with_suffix('.stderr').read_text())
    require(set(context['bound'])<=set(info['bound_sha256']),'build omitted evidence')
    merge(parent,context['bound'],info['bound_sha256']);parent.add(context['bound'],path,digest)
    context['base'].recheck(context['bound']);context['diagnostic_build']=info;context['diagnostic_build_path']=path
    return context


def wrapper_command(context,profile,policy,case):
    binary=context['diagnostic_build']['variants'][profile+'-'+policy]['binary']
    return ARCH+[binary,case['family'],str(case['n']),str(case['graph_seed']),str(case['sampling_seed']),'1']


def execution_step(profile,label,command,**extra):
    return dict(profile=profile,label=label,command=command,max_seconds=CHILD_SECONDS,rss_bytes=RSS,**extra)


def correctness_plan(context):
    steps=[]
    for profile in PROFILES:
        for mode in ('assertions','ndebug'):
            binary=context['diagnostic_build']['variants'][profile+'-focused-'+mode]['binary']
            steps.append(execution_step(profile,'focused-'+mode,ARCH+[binary],kind='focused'))
    for index,case in enumerate(cases(small=True)):
        for profile in PROFILES:
            for policy in POLICIES:
                steps.append(execution_step(profile,f'smoke-{index:02d}-{policy}',wrapper_command(context,profile,policy,case),
                                             kind='wrapper',policy=policy,case=case))
    case=cases(small=True)[0]
    for profile in PROFILES:
        for policy in POLICIES:
            command=wrapper_command(context,profile,policy,case)
            for label,argv,code,message in (
                ('argc',command[:-1],2,"branch diagnostic requires the unchanged driver's five arguments and repetitions=1\n"),
                ('repetitions',command[:-1]+['2'],2,"branch diagnostic requires the unchanged driver's five arguments and repetitions=1\n"),
                ('family',command[:3]+['unsupported']+command[4:],1,'diagnostic: unsupported family\n')):
                steps.append(execution_step(profile,'negative-'+policy+'-'+label,argv,kind='negative',
                                             expected_exit=code,expected_stderr=message))
    return steps


def parse_wrapper(context,step,out,stdout,stderr,create=False):
    require(stderr=='','diagnostic wrapper wrote stderr')
    case=step['case'];parent=context['parent']
    raw,sidecar,summary=context['parser'].parse(stdout,case,context['expected'][parent.identity(case)],step['policy']=='on')
    sidecar_path=out/step['profile']/(step['label']+'.sidecar.json')
    sidecar_bytes=(stdout.splitlines()[2]+'\n').encode()
    if create:
        with sidecar_path.open('xb') as stream:stream.write(sidecar_bytes)
    require(sidecar_path.read_bytes()==sidecar_bytes,'sidecar is not the exact third stdout line')
    parent.add(context['bound'],sidecar_path)
    return dict(profile=step['profile'],policy=step['policy'],case=case,label=step['label'],
                sidecar=str(sidecar_path),sidecar_sha256=parent.sha(sidecar_path),summary=summary),sidecar


def validate_executions(context,steps,out,create=False,outputs=None):
    """Recompute focused/smoke/negative gates solely from retained stdout/stderr."""
    parent=context['parent'];focused=[];captures=[];observed={}
    for step in steps:
        prefix=out/step['profile']/step['label']
        stdout,stderr=(outputs[(step['profile'],step['label'])] if outputs is not None else
                       (prefix.with_suffix('.stdout').read_text(),prefix.with_suffix('.stderr').read_text()))
        if step['kind']=='focused':
            context['parser'].check_focused(stdout,stderr);focused.append(stdout)
        elif step['kind']=='negative':
            require(stdout=='' and stderr==step['expected_stderr'],'negative wrapper output drift')
        else:
            item,sidecar=parse_wrapper(context,step,out,stdout,stderr,create)
            captures.append(item);observed[(parent.identity(step['case']),step['profile'],step['policy'])]=sidecar
    require(len(focused)==4 and len(set(focused))==1,'focused profiles differ/incomplete')
    require(len(captures)==24,'incomplete native/sanitizer on/off smoke matrix')
    for case in cases(small=True):
        a,b=[observed[(parent.identity(case),profile,'on')] for profile in PROFILES]
        require(parent.exact(a,b),'native/sanitizer branch recording differs')
    # Zero-LCA cases are legal in the parser; this matrix must nevertheless
    # establish that each query hook is actually reachable in the full solver.
    for branch in range(3):
        require(sum(bucket['queries'][branch] for (identity,profile,policy),sidecar in observed.items()
                    if profile=='native' and policy=='on' for bucket in sidecar['buckets'])>0,
                'smoke did not observe all three query paths')
    return dict(focused_stdout=focused[0],captures=captures,focused_profiles=4,
                positive_wrapper_executions=24,expected_negative_executions=12,
                native_pass=True,sanitizers_pass=True,ndebug_focused_pass=True,
                original_work65_exact=True,observer_off_zero=True,all_three_query_paths_observed=True)


def launch_steps(context,out,limit,steps,info,path,finalize):
    campaign=Campaign(context,out,limit)
    info.update(validation='running',started_monotonic_ns=campaign.started,commands=campaign.commands)
    context['parent'].write(path,info)
    try:
        for step in steps:
            with environment(step['profile']=='sanitizer'):
                campaign.child(step['profile'],step['label'],step['command'],expected_exit=step.get('expected_exit',0),
                               max_seconds=step['max_seconds'],rss=step['rss_bytes'])
        info.update(finalize());context['base'].recheck(context['bound']);info['validation']='pass'
    except BaseException as error:info.update(validation='failed',error=repr(error));raise
    finally:finish_record(context,campaign,info,path)


def bound_record(context,schema):
    parent=context['parent'];path=context['diagnostic_build_path']
    return dict(schema=schema,build_record=str(path),build_record_sha256=parent.sha(path),
                accepted_build_sha256=parent.sha(context['build_path']),source_sha256=inventory(parent),
                timing_usable=False,owned_groups_empty=True)


def correctness(build_path,out):
    context=check_build(build_path);out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    steps=correctness_plan(context);info=bound_record(context,'kkt_lca_branch_correctness_v1')
    launch_steps(context,out,CORRECTNESS_SECONDS,steps,info,out/'correctness.json',
                 lambda:validate_executions(context,steps,out,create=True))


def check_record_identity(context,info,schema):
    parent=context['parent']
    require(info['schema']==schema and info['validation']=='pass' and 'error' not in info
            and info['native_process_may_still_be_running'] is False and info['owned_groups_empty'] is True
            and info['timing_usable'] is False,'incomplete diagnostic record')
    require(info['build_record']==str(context['diagnostic_build_path'])
            and info['build_record_sha256']==parent.sha(context['diagnostic_build_path'])
            and info['accepted_build_sha256']==parent.sha(context['build_path'])
            and info['source_sha256']==inventory(parent),'diagnostic record build/source mismatch')


def bind_checked_record(context,path,info,digest):
    parent=context['parent']
    require(set(context['bound'])<=set(info['bound_sha256']),'record omitted evidence')
    merge(parent,context['bound'],info['bound_sha256']);parent.add(context['bound'],path,digest)
    context['base'].recheck(context['bound'])


def check_correctness(path,context=None):
    path=Path(path).resolve()
    reader=module('lca_branch_correctness_reader',ROOT/'benchmark/packed_minimum/run.py')
    info,digest=reader.read(path)
    context=context or check_build(Path(info['build_record']))
    check_record_identity(context,info,'kkt_lca_branch_correctness_v1')
    steps=correctness_plan(context);validate_campaign(context,info,path.parent,CORRECTNESS_SECONDS,steps)
    actual=validate_executions(context,steps,path.parent)
    require(all(context['parent'].exact(info[k],v) for k,v in actual.items()),'correctness gate/output drift')
    bind_checked_record(context,path,info,digest)
    return context


CODEGEN_CHECKS=('same_block_hook','adjacent_block_hook','middle_block_hook','construction_hook',
                'observer_off_has_no_solver_hooks','accepted_packed_kkt_reused','two_solver_calls_in_scope')


def codegen_artifacts(context):
    variants=context['diagnostic_build']['variants']
    return {'on_verifier':variants['native-on']['verifier'],'off_verifier':variants['native-off']['verifier'],
            'wrapper':variants['native-on']['wrapper'],'on_binary':variants['native-on']['binary'],
            'off_binary':variants['native-off']['binary']}


def check_codegen(path,context):
    """Validate archived real objdump evidence and written review, not a CLI boolean."""
    path=Path(path).resolve();parent=context['parent'];info,digest=parent.read(path)
    require(info['schema']=='kkt_lca_branch_codegen_review_v1' and info['validation']=='pass' and 'error' not in info
            and info['native_process_may_still_be_running'] is False,'incomplete codegen review')
    require(info['build_record']==str(context['diagnostic_build_path'])
            and info['build_record_sha256']==parent.sha(context['diagnostic_build_path'])
            and info['accepted_build_sha256']==parent.sha(context['build_path'])
            and info['source_sha256']==inventory(parent),'codegen review targets another build/source')
    artifacts=codegen_artifacts(context)
    require(set(info['artifacts'])==set(artifacts),'incomplete disassembly artifact set')
    parent.add(context['bound'],OBJDUMP)
    previous=None
    for label,artifact in artifacts.items():
        saved=info['artifacts'][label];artifact=Path(artifact)
        require(saved['path']==str(artifact) and saved['sha256']==parent.sha(artifact),'codegen artifact drift')
        parent.add(context['bound'],artifact,saved['sha256'])
        command=ARCH+[OBJDUMP,'--disassemble','--demangle','--reloc',str(artifact)]
        receipt_path=Path(saved['receipt']).resolve()
        receipt=check_receipt(context,receipt_path,command,context['bound'],max_seconds=300,rss=RSS)
        require(previous is None or previous<=receipt['started_monotonic_ns'],'codegen receipts overlap/out of order')
        previous=receipt['finished_monotonic_ns']
        require(receipt_path.with_suffix('.stdout').stat().st_size>0
                and receipt_path.with_suffix('.stderr').read_text()=='','missing/failed disassembly output')
    kkt=context['diagnostic_build']['variants']['native-on']['kkt']
    require(kkt==context['diagnostic_build']['variants']['native-off']['kkt']
            and info['packed_kkt_object']==kkt and info['packed_kkt_sha256']==parent.sha(kkt),
            'codegen review did not bind reused packed KKT')
    require(set(info['observations'])==set(CODEGEN_CHECKS)
            and all(type(v) is str and len(v.strip())>=40 for v in info['observations'].values()),
            'missing substantive source/linked-code observations')
    require(type(info['reviewers']) is list and len(info['reviewers'])==2
            and len({r['name'] for r in info['reviewers']})==2,'need two distinct reviewers')
    for reviewer in info['reviewers']:
        require(type(reviewer['name']) is str and reviewer['name'].strip(),'missing reviewer identity')
        note=Path(reviewer['notes']).resolve()
        require(note.stat().st_size<=128*1024 and len(note.read_text().strip())>=100,'missing substantive review notes')
        parent.add(context['bound'],note,reviewer['sha256'])
    bind_checked_record(context,path,info,digest)
    return context


def capture_plan(context):
    return [execution_step('native',f'case-{i:02d}',wrapper_command(context,'native','on',case),
                           kind='wrapper',policy='on',case=case) for i,case in enumerate(cases())]


def declaration():
    return dict(cases=cases(),policies=['on'],profile='native',warmups=1,repetitions=1,
                solver_calls_per_child=2,sidecar_aggregation='whole_invocation',timing_usable=False,
                order='G1 sizes ascending; G2 sizes descending; fixed family order',
                work_fields=65,expected_reference='both original accepted packed-work records',
                child_seconds=CHILD_SECONDS,rss_bytes=RSS,campaign_seconds=CAPTURE_SECONDS)


def validate_capture_rows(context,steps,out,create=False):
    captures=[];sidecars=[]
    for step in steps:
        prefix=out/step['profile']/step['label']
        item,sidecar=parse_wrapper(context,step,out,prefix.with_suffix('.stdout').read_text(),
                                   prefix.with_suffix('.stderr').read_text(),create)
        captures.append(item);sidecars.append(sidecar)
    require(len(captures)==24,'incomplete branch-count matrix')
    require(all(sum(b['queries'][branch] for sidecar in sidecars for b in sidecar['buckets'])>0
                for branch in range(3)),'full matrix did not record all query paths')
    return captures,sidecars


def capture(build_path,correctness_path,review_path,out):
    context=check_build(build_path);check_correctness(correctness_path,context);check_codegen(review_path,context)
    parent=context['parent'];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    info=bound_record(context,'kkt_lca_branch_capture_v1')
    info.update(declaration=declaration(),correctness_record=str(Path(correctness_path).resolve()),
                correctness_record_sha256=parent.sha(correctness_path),codegen_review=str(Path(review_path).resolve()),
                codegen_review_sha256=parent.sha(review_path))
    steps=capture_plan(context)
    launch_steps(context,out,CAPTURE_SECONDS,steps,info,out/'capture.json',
                 lambda:dict(captures=validate_capture_rows(context,steps,out,create=True)[0]))


def load(path):
    path=Path(path).resolve();reader=module('lca_branch_capture_reader',ROOT/'benchmark/packed_minimum/run.py')
    info,digest=reader.read(path);context=check_build(Path(info['build_record']))
    check_record_identity(context,info,'kkt_lca_branch_capture_v1');parent=context['parent']
    require(parent.exact(info['declaration'],declaration()),'branch-count declaration drift')
    for key in ('correctness_record','codegen_review'):
        require(info[key+'_sha256']==parent.sha(info[key]),'prerequisite record changed')
    check_correctness(info['correctness_record'],context);check_codegen(info['codegen_review'],context)
    steps=capture_plan(context);validate_campaign(context,info,path.parent,CAPTURE_SECONDS,steps)
    captures,sidecars=validate_capture_rows(context,steps,path.parent)
    require(parent.exact(info['captures'],captures),'derived count summaries drift')
    bind_checked_record(context,path,info,digest)
    return info,sidecars,context['bound']


def main():
    cli=argparse.ArgumentParser(description=__doc__);sub=cli.add_subparsers(dest='action',required=True)
    command=sub.add_parser('build')
    for name in ('accepted-build','work','correctness','google','output'):command.add_argument('--'+name,type=Path,required=True)
    command=sub.add_parser('correctness');command.add_argument('--build',type=Path,required=True);command.add_argument('--output',type=Path,required=True)
    command=sub.add_parser('capture')
    for name in ('build','correctness','codegen-review','output'):command.add_argument('--'+name,type=Path,required=True)
    for action in ('check-build','check-correctness','check'):
        command=sub.add_parser(action);command.add_argument('record',type=Path)
    args=cli.parse_args()
    def interrupted(signum,frame):raise KeyboardInterrupt('signal '+str(signum))
    signal.signal(signal.SIGTERM,interrupted)
    if args.action=='build':build(args.output,{k:str(getattr(args,k).resolve()) for k in ('accepted_build','work','correctness','google')})
    elif args.action=='correctness':correctness(args.build,args.output)
    elif args.action=='capture':capture(args.build,args.correctness,args.codegen_review,args.output)
    elif args.action=='check-build':check_build(args.record)
    elif args.action=='check-correctness':check_correctness(args.record)
    else:load(args.record)
    print(json.dumps(dict(validation='pass',action=args.action,timing_usable=False)))


if __name__=='__main__':main()
