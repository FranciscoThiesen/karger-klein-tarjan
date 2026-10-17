#!/usr/bin/env python3
"""Fresh 24-curve Google Benchmark comparison; no historical times are pooled."""
import argparse
import csv
import re
import importlib.util
from pathlib import Path
import signal
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def module(path, name):
    previous = list(sys.path)
    try:
        sys.path.insert(0, str(path.parent))
        spec = importlib.util.spec_from_file_location(name, path)
        value = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(value)
        return value
    finally:
        sys.path[:] = previous


full_work = module(HERE/'full_work.py', 'prefix_google_full_work')
candidate = full_work.candidate
base = candidate.base
require, sha, write, read, add = base.require, base.sha, base.write, candidate.read, candidate.add
OLD_PACKAGE = ROOT/'benchmark/current_complexity'
trace = module(OLD_PACKAGE/'collect.py', 'depth_google_trace')
analyzer = module(OLD_PACKAGE/'analyze_complexity.py', 'depth_google_schema')
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
POLICIES = ('reference', 'prefix')
GRAPHS, SAMPLER = (19000013, 19000043), 3001
CHILD_SECONDS, CAMPAIGN_SECONDS, RSS = 600, 14400, 12*1024**3
COMMIT = '73d4d5e8d6d449fc8663765a42aa8aeeee844489'


PARENT_ROOT = Path('/Users/random_person/Desktop/kkt-linear-scaling')
PARENT_BUILD = PARENT_ROOT/'.build/scaling-investigation/depth-google-build01/build.json'


def schedule():
    specs = [dict(family=f,algorithm='kkt',graph_seed=g,sampling_seed=SAMPLER,size_order=o)
             for o in ('ascending','descending') for g in GRAPHS for f in FAMILIES]
    return [(policy,spec) for index,spec in enumerate(specs)
            for policy in candidate.policy_order(POLICIES,index)]


def inventory():
    return {str(p):sha(p) for p in (Path(__file__).resolve(),HERE/'GOOGLE_PROTOCOL.md',HERE/'test_google.py',
            HERE/'full_work.py',HERE/'test_full_work.py',HERE/'FULL_WORK_PROTOCOL.md',
            ROOT/'benchmark/retention_control.cpp',OLD_PACKAGE/'current_complexity.cpp',
            OLD_PACKAGE/'collect.py',OLD_PACKAGE/'analyze_complexity.py')}


def historical():
    """Recheck the completed hash-pinned library proof at its original paths.

    Do not import an old controller whose cached helper modules could resolve to
    this worktree. The committed exact build copy pins the prior complete proof;
    no old timing value is used in this experiment.
    """
    archive = ROOT/'benchmark/results/scaling-investigation-2026-10-15/depth-build-evidence01/depth-google-build01/build.json'
    old,digest=read(PARENT_BUILD); require(digest==sha(archive),'old Google build differs from committed exact copy')
    require(old['schema']=='kkt_depth_google_build_v1' and old['validation']=='pass','incomplete old Google build')
    bound={}; add(bound,PARENT_BUILD,digest); add(bound,archive,digest)
    for p,h in old['bound_sha256'].items(): add(bound,p,h)
    parent,parent_digest=read(old['candidate_build'])
    require(parent_digest==old['candidate_build_sha256'] and parent['validation']=='pass','old native build drift')
    add(bound,old['candidate_build'],parent_digest)
    # The pinned original capture names the acquired/built v1.5.2 library and
    # linked schema smoke. Retain every dependency, with no path redirection.
    info,digest=read(base.GOOGLE_CAPTURE)
    require(digest==base.GOOGLE_SHA and info['validation']=='pass','historical Google proof changed')
    add(bound,base.GOOGLE_CAPTURE,digest)
    frozen=info['frozen_protocol']; freeze,freeze_hash=read(info['freeze'])
    require(freeze_hash==info['freeze_sha256'] and candidate.exact(frozen,freeze),'original freeze changed')
    add(bound,info['freeze'],freeze_hash)
    for key in ('bound_sha256','source_sha256','parent_helpers'):
        for p,h in frozen[key].items(): add(bound,p,h)
    original,original_hash=read(frozen['build_record'])
    require(original_hash==frozen['build_record_sha256'] and original['validation']=='pass'
            and original['google_benchmark_commit']==COMMIT,'wrong original library build')
    add(bound,frozen['build_record'],original_hash)
    require(bound.get(original['library'])==original['library_sha256'],'library absent from original proof')
    smoke,smoke_hash=read(frozen['schema_smoke'])
    require(smoke_hash==frozen['schema_smoke_sha256'] and smoke['validation']=='pass','schema smoke changed')
    add(bound,frozen['schema_smoke'],smoke_hash)
    for name in ('current_complexity.cpp','collect.py','analyze_complexity.py'):
        original_path=PARENT_ROOT/'benchmark/current_complexity'/name
        require(sha(OLD_PACKAGE/name)==old['source_sha256'][str(original_path)],'Google main/parser changed')
        add(bound,OLD_PACKAGE/name)
    original_harness=PARENT_ROOT/'benchmark/retention_control.cpp'
    require(sha(ROOT/'benchmark/retention_control.cpp')==old['source_sha256'][str(original_harness)],'included timing harness changed')
    add(bound,ROOT/'benchmark/retention_control.cpp')
    require(len(old['commands'])==3 and all(original['library'] in c for c in old['commands'][1:]),'old linkage differs')
    for label,command_ in zip(('compile-main','link-reference','link-depth'),old['commands']):
        child,d=read(PARENT_BUILD.parent/(label+'.json'))
        require(child['command']==command_ and child['validation']=='pass' and type(child['exit_code']) is int
                and child['exit_code']==0 and child['cwd']==str(PARENT_ROOT) and child['group_empty'] is True
                and child['native_process_may_still_be_running'] is False,'old compile/link lifecycle failed')
        require(bound.get(str(PARENT_BUILD.parent/(label+'.json')))==d,'old compile/link receipt omitted')
    expected=base.historical_inputs();base.recheck(bound)
    return dict(build_commands=old['commands'],working_directory=str(PARENT_ROOT),library=original['library'],
                compiler=parent['compiler'],sdk=parent['sdk']),expected,bound


def directed_sizes(spec):
    require(any(candidate.exact(spec,s) for _,s in schedule()),'undeclared prefix Google curve')
    return trace.SIZES if spec['size_order']=='ascending' else trace.SIZES[::-1]


def curve_command(binary,spec,paths):
    directed_sizes(spec)
    return ['/usr/bin/arch','-arm64',binary,spec['family'],spec['algorithm'],str(spec['graph_seed']),
            str(spec['sampling_seed']),spec['size_order'],str(paths['raw_csv']),str(paths['benchmark_json'])]



def check_rows(path, spec):
    rows, diagnostics = [], []
    with Path(path).open(newline="") as source:
        reader = csv.DictReader(source)
        trace.exact(reader.fieldnames, list(trace.FIELDS), "wrong native trace header")
        for raw in reader:
            require(set(raw) == set(trace.FIELDS) and None not in raw.values(), "malformed native row")
            row = dict(raw)
            for key in set(trace.FIELDS) - trace.TEXT_FIELDS:
                require(re.fullmatch(r"0|[1-9][0-9]*", raw[key]) is not None, "noncanonical integer: " + key)
                row[key] = int(raw[key])
                require(row[key] <= (trace.MAX_NS if key.endswith("_ns") else trace.UINT64_MAX), "integer outside domain")
            rows.append(row)
    expected = [(n, invocation, phase, iteration) for n in directed_sizes(spec) for invocation in range(3)
                for phase, iteration in (("warmup", 0), ("timed", 0), ("timed", 1))]
    require(len(rows) == len(expected) == 99, "incomplete 99-call curve")
    previous_cpu = previous_utc = None; fingerprints = {}
    for row, identity in zip(rows, expected):
        trace.exact(tuple(row[key] for key in ("n", "invocation", "phase", "iteration")), identity, "wrong native call order")
        for key, value in spec.items(): trace.exact(row[key], value, "native curve identity differs: " + key)
        trace.exact(row["validation"], "pass", "native solver certificate failed")
        m = row["n"] * (16 if spec["family"] == "gnm_random" else 32)
        trace.exact(row["m"], m, "wrong edge count"); trace.exact(row["N"], row["n"] + m, "wrong complexity N")
        steady, cpu = row["elapsed_ns"], row["process_cpu_elapsed_ns"]
        require(steady > 0 and cpu > 0 and row["utc_start_ns"] > 0 and row["utc_end_ns"] > 0, "invalid positive clock")
        require(row["process_cpu_end_ns"] - row["process_cpu_start_ns"] == cpu, "CPU interval mismatch")
        require(previous_cpu is None or row["process_cpu_start_ns"] >= previous_cpu, "overlapping CPU intervals")
        previous_cpu = row["process_cpu_end_ns"]
        pair = row["input_fingerprint"], row["topology_fingerprint"]
        require(row["n"] not in fingerprints or fingerprints[row["n"]] == pair, "callback input changed")
        fingerprints[row["n"]] = pair
        utc = row["utc_end_ns"] - row["utc_start_ns"]; threshold4 = max(2_000_000_000, cpu); flags = []
        if utc < 0: flags.append("realtime_reversed_within_call")
        if previous_utc is not None and row["utc_start_ns"] < previous_utc: flags.append("realtime_reversed_between_calls")
        if 4 * (steady - cpu) > threshold4: flags.append("steady_exceeds_process_cpu")
        if 4 * (cpu - steady) > threshold4: flags.append("process_cpu_exceeds_steady")
        if 4 * abs(utc - steady) > threshold4: flags.append("utc_steady_duration_disagreement")
        previous_utc = row["utc_end_ns"]
        diagnostics.append({**spec, **{key: row[key] for key in ("n", "invocation", "phase", "iteration")},
                            "diagnostic_flags": flags, "excluded": False})
    return rows, diagnostics


def objects(build_path, record, policy):
    folder = Path(build_path).parent/(policy+'-reference')
    result = [folder/(Path(source).stem+'.o') for source in base.SOURCES]
    declared = record['variants'][policy+'-reference']['objects']
    require(len(result) == 8 and all(declared[str(p.relative_to(Path(build_path).parent))] == sha(p)
                                    for p in result), 'wrong eight production objects')
    return result


def commands(out, build_path, record, old):
    # Preserve the historical main's exact flags, including its two macro flags.
    # The additional compressed/eighth/depth policies live in the linked objects.
    old_compile = old['build_commands'][0]
    flags = old_compile[:old_compile.index('-c')]
    flags = ['-I'+str(ROOT) if arg == '-I'+old['working_directory'] else arg for arg in flags]
    require(record['compiler'] == old['compiler'] and record['sdk'] == old['sdk'], 'main/library toolchain mismatch')
    require(not any('NDEBUG' in arg for arg in flags+record['base_flags']),
            'prefix Google requires the unchanged assertion-enabled configuration')
    require(all(not any('NDEBUG' in arg for arg in candidate.defines(policy,'reference',source))
                for policy in POLICIES for source in base.SOURCES), 'mixed production assertion state')
    main = out/'current_complexity.o'
    result = [('compile-main', flags+['-c',str(OLD_PACKAGE/'current_complexity.cpp'),'-o',str(main)])]
    for policy in POLICIES:
        result.append(('link-'+policy, flags+list(map(str,objects(build_path,record,policy)))
                       +[str(main),old['library'],'-lpthread','-L'+record['sdk']+'/usr/lib',
                         '-Wl,-stack_size,0x20000000','-o',str(out/policy)]))
    return result


def build(out, build_path, release):
    out.mkdir(parents=True, exist_ok=False)
    record, bound = candidate.check_build(build_path)
    full_work.check_release(release,build_path,record,bound)
    old, _, prior = historical()
    for p,h in prior.items(): add(bound,p,h)
    sources = inventory()
    for p,h in sources.items(): add(bound,p,h)
    result = dict(schema='kkt_prefix_google_build_v1', validation='running',
                  candidate_build=str(build_path), candidate_build_sha256=sha(build_path),
                  release_record=str(release),release_sha256=sha(release),
                  source_sha256=sources, commands=[], variants={})
    try:
        require(base.bounded_output(['/usr/bin/arch','-arm64','/usr/bin/clang++','--version']) == record['compiler'], 'compiler drift')
        require(base.bounded_output(['/usr/bin/arch','-arm64','/usr/bin/xcrun','--show-sdk-path']).strip() == record['sdk'], 'SDK drift')
        for label, command in commands(out,build_path,record,old):
            base.recheck(bound)
            receipt = base.run_owned(command,out,label,timeout=180)
            require(candidate.check_receipt(out/(label+'.json'),command,bound) == receipt, 'build receipt drift')
            add(bound,out/(label+'.stdout'),receipt['stdout_sha256']); add(bound,out/(label+'.stderr'),receipt['stderr_sha256'])
            result['commands'].append(command)
        add(bound,out/'current_complexity.o')
        result['main_object_sha256'] = sha(out/'current_complexity.o')
        for policy in POLICIES:
            binary = out/policy; profile = base.binary_profile(binary)
            require(profile['description']=='Mach-O 64-bit executable arm64' and profile['stack_bytes']==536870912, 'non-native Google binary')
            add(bound,binary)
            result['variants'][policy] = dict(binary=str(binary),sha256=sha(binary),profile=profile,
                                              objects={str(p):sha(p) for p in objects(build_path,record,policy)})
        require(result['variants']['reference']['sha256'] != result['variants']['prefix']['sha256'], 'identical policy binaries')
        base.recheck(bound); result['validation']='pass'
    except BaseException as error:
        result.update(validation='failed',error=repr(error)); raise
    finally:
        result['bound_sha256']=bound; write(out/'build.json',result)


def check_build(path):
    value, digest = read(path)
    require(value['schema']=='kkt_prefix_google_build_v1' and value['validation']=='pass' and 'error' not in value, 'incomplete Google build')
    parent_path = Path(value['candidate_build'])
    record,bound = candidate.check_build(parent_path)
    require(sha(parent_path)==value['candidate_build_sha256'], 'candidate build changed')
    require(sha(value['release_record'])==value['release_sha256'],'Google release changed')
    full_work.check_release(Path(value['release_record']),parent_path,record,bound)
    old,expected,prior = historical()
    for p,h in prior.items(): add(bound,p,h)
    require(value['source_sha256']==inventory(), 'Google recipe/source drift')
    for p,h in value['source_sha256'].items(): add(bound,p,h)
    required=set(bound)
    recipe=commands(path.parent,parent_path,record,old)
    require(value['commands']==[command for _,command in recipe], 'main compile/link recipe drift')
    for label,command in recipe:
        receipt=candidate.check_receipt(path.parent/(label+'.json'),command,bound)
        add(bound,path.parent/(label+'.stdout'),receipt['stdout_sha256'])
        add(bound,path.parent/(label+'.stderr'),receipt['stderr_sha256'])
    add(bound,path.parent/'current_complexity.o',value['main_object_sha256'])
    require(set(value['variants'])==set(POLICIES), 'missing Google policy')
    for policy in POLICIES:
        variant=value['variants'][policy]; binary=path.parent/policy
        require(variant['binary']==str(binary) and variant['objects']=={str(p):sha(p) for p in objects(parent_path,record,policy)}, 'linked object substitution')
        require(variant['profile']['description']=='Mach-O 64-bit executable arm64' and variant['profile']['stack_bytes']==536870912, 'binary profile drift')
        add(bound,binary,variant['sha256'])
    require(value['variants']['reference']['sha256'] != value['variants']['prefix']['sha256'], 'identical policies')
    required.update(bound)
    require(required<=set(value['bound_sha256']), 'build omitted mandatory proof')
    for p,h in value['bound_sha256'].items(): add(bound,p,h)
    add(bound,path,digest); base.recheck(bound)
    return value,record,expected,bound


def declaration():
    return dict(schedule=[dict(policy=p,spec=s) for p,s in schedule()], sizes=list(trace.SIZES),
                child_seconds=CHILD_SECONDS,campaign_seconds=CAMPAIGN_SECONDS,rss_bytes=RSS,
                rows=2376,warmup_rows=792,timed_rows=1584,certificates=792,
                callbacks_per_size=3,timed_calls_per_callback=2,rows_removed=0,rows_adjusted=0)


def receipt(path,command,bound):
    """Same owned-controller facts, separately declared 600 s Google ceiling."""
    value,digest=read(path); add(bound,path,digest)
    require(value['command']==command and value['cwd']==str(ROOT), 'curve argv/cwd drift')
    require(value['validation']=='pass' and type(value['exit_code']) is int and value['exit_code']==0,
            'unsuccessful Google child')
    require(value['group_empty'] is True and value['native_process_may_still_be_running'] is False, 'unknown group')
    require(type(value['pgid']) is int and value['pgid']>0, 'invalid group identity')
    start,exited,finished=[value[k] for k in ('started_monotonic_ns','exit_monotonic_ns','finished_monotonic_ns')]
    require(all(base.uint(x) for x in (start,exited,finished)) and start<=exited<=finished, 'invalid child interval')
    require(type(value['deadline_seconds']) in (int,float) and 0<value['deadline_seconds']<=CHILD_SECONDS
            and exited-start<=value['deadline_seconds']*1e9, 'Google curve deadline')
    require(type(value['rss_limit_bytes']) is int and value['rss_limit_bytes']==RSS, 'RSS ceiling changed')
    env=value.get('environment_policy',{}).get('required_empty')
    require(type(env) is dict and set(base.EMPTY_ENVIRONMENT)<=set(env)
            and all(k in base.EMPTY_ENVIRONMENT or k.startswith('DYLD_') for k in env)
            and all(v in ('',None) for v in env.values()),'incomplete or dirty Google environment proof')
    cleanup=value['cleanup']; final=cleanup['group_verification']
    require(cleanup['native_exit_known'] is True and cleanup['group_exit_known'] is True
            and cleanup['native_process_may_still_be_running'] is False
            and type(cleanup['returncode']) is int and cleanup['returncode']==0
            and type(cleanup['process_group']) is int and cleanup['process_group']==value['pgid']
            and final['validation']=='pass' and final['members']==[], 'incomplete group cleanup')
    failures=0
    for event in value['observations']:
        require(event['validation'] in ('pass','unavailable'), 'poisoned resource sampler')
        failures=failures+1 if event['validation']=='unavailable' else 0
        require(failures<3, 'three unavailable resource observations')
        if event['validation']=='pass': require(base.uint(event['rss_kib']) and event['rss_kib']*1024<=RSS, 'RSS limit')
    return value


def files(out,index):
    return dict(raw_csv=out/f'{index:02d}.csv',benchmark_json=out/f'{index:02d}.benchmark.json')


def curve(out,index,policy,spec,build,expected,bound):
    paths=files(out,index); label=f'curve-{index:02d}'
    command=curve_command(build['variants'][policy]['binary'],spec,paths)
    child=receipt(out/(label+'.json'),command,bound)
    for suffix,key in (('.stdout','stdout_sha256'),('.stderr','stderr_sha256')):
        add(bound,out/(label+suffix),child[key])
    for path in paths.values(): add(bound,path)
    rows,diagnostics=check_rows(paths['raw_csv'],spec)
    certs=trace.certificates(out/(label+'.stderr'),rows)
    document,_=read(paths['benchmark_json'])
    checked=analyzer.validate_curve_library(document,spec,rows)
    for row in rows:
        require((row['input_fingerprint'],row['topology_fingerprint'])==expected[(row['family'],row['n'],row['graph_seed'],row['sampling_seed'])][1:], 'input changed from declared workload')
    trace.fingerprint_matrix(rows)
    base.recheck(bound)
    return dict(policy=policy,spec=spec,label=label,raw_csv=str(paths['raw_csv']),
                benchmark_json=str(paths['benchmark_json']),certificates=certs,
                diagnostics=diagnostics,library_big_o=checked['reports'][-2],library_rms=checked['reports'][-1]),rows,child


def prerequisites(paths,build_path,parent,bound,release,expected):
    require(len(paths)==1,'exactly one complete full-work gate is required')
    info,rows,proof=full_work.load(paths[0])
    require(info['build_record']==str(build_path.resolve()) and info['build_record_sha256']==sha(build_path)
            and info['release_record']==str(Path(release).resolve()) and info['release_sha256']==sha(release),
            'full-work gate names another native build/release')
    matched=full_work.identities(rows)
    require(all(expected.get(key)==value for key,value in matched.items()),'full-work/historical fixture mismatch')
    for p,h in proof.items(): add(bound,p,h)
    base.recheck(bound)
    return matched


def capture(out,build_path,gates):
    out.mkdir(parents=True,exist_ok=False)
    build,parent,expected,bound=check_build(build_path)
    expected=prerequisites(gates,Path(build['candidate_build']),parent,bound,build['release_record'],expected)
    write(out/'declaration.json',declaration()); add(bound,out/'declaration.json')
    start=time.monotonic_ns(); values=[]; children=[]; previous=start
    info=dict(schema='kkt_prefix_google_capture_v1',validation='running',build_record=str(build_path),
              build_record_sha256=sha(build_path),gates=[str(p) for p in gates],declaration=declaration(),
              started_monotonic_ns=start,captures=children)
    try:
        for index,(policy,spec) in enumerate(schedule()):
            base.recheck(bound); remaining=CAMPAIGN_SECONDS-(time.monotonic_ns()-start)/1e9
            require(remaining>0,'Google campaign deadline')
            command=curve_command(build['variants'][policy]['binary'],spec,files(out,index))
            base.run_owned(command,out,f'curve-{index:02d}',timeout=min(CHILD_SECONDS,remaining),rss_cap=RSS)
            item,rows,child=curve(out,index,policy,spec,build,expected,bound)
            require(previous<=child['started_monotonic_ns']<=child['finished_monotonic_ns']<=time.monotonic_ns(),
                    'overlapping/outside curve groups during capture')
            previous=child['finished_monotonic_ns']
            children.append(item); values.extend(rows)
            write(out/'progress.json',dict(validation='in_progress',completed=len(children),total=24))
            print(f'Google curves: {len(children)}/24',flush=True)
        require(len(values)==2376 and len(children)==24,'incomplete Google matrix')
        trace.fingerprint_matrix(values); base.recheck(bound)
        require(time.monotonic_ns()-start<=CAMPAIGN_SECONDS*1e9,'Google campaign deadline')
        info['validation']='pass'
    except BaseException as error:
        info.update(validation='failed',error=repr(error)); raise
    finally:
        finished=time.monotonic_ns(); late=finished-start>CAMPAIGN_SECONDS*1e9
        if late and info['validation']=='pass': info.update(validation='failed',error='Google campaign deadline')
        info.update(finished_monotonic_ns=finished,bound_sha256=bound,
                    native_process_may_still_be_running=base._launch_blocked)
        write(out/'capture.json',info)
        if late: raise RuntimeError('Google campaign deadline')


def load(path):
    info,digest=read(path)
    require(info['schema']=='kkt_prefix_google_capture_v1' and info['validation']=='pass'
            and info['native_process_may_still_be_running'] is False and 'error' not in info, 'failed Google capture')
    build,parent,expected,bound=check_build(Path(info['build_record']))
    require(sha(info['build_record'])==info['build_record_sha256'],'Google build drift')
    expected=prerequisites(info['gates'],Path(build['candidate_build']),parent,bound,build['release_record'],expected)
    actual,dh=read(path.parent/'declaration.json'); add(bound,path.parent/'declaration.json',dh)
    require(candidate.exact(actual,declaration()) and candidate.exact(info['declaration'],actual), 'declaration drift')
    start,end=info['started_monotonic_ns'],info['finished_monotonic_ns']
    require(base.uint(start) and base.uint(end) and 0<=end-start<=CAMPAIGN_SECONDS*1e9,'campaign interval')
    require(len(info['captures'])==24,'missing curve')
    rows=[]; previous=start
    for index,((policy,spec),stored) in enumerate(zip(schedule(),info['captures'])):
        item,values,child=curve(path.parent,index,policy,spec,build,expected,bound)
        require(candidate.exact(item,stored),'curve metadata/raw mismatch')
        require(previous<=child['started_monotonic_ns']<=child['finished_monotonic_ns']<=end,'overlapping/outside curve groups')
        previous=child['finished_monotonic_ns']
        rows.extend(dict(row,policy=policy) for row in values)
    require(set(bound)<=set(info['bound_sha256']),'capture omitted required proof')
    for p,h in info['bound_sha256'].items(): add(bound,p,h)
    require(len(rows)==2376,'wrong row total'); trace.fingerprint_matrix(rows)
    add(bound,path,digest); base.recheck(bound)
    return info,rows,bound


def main():
    parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest='operation',required=True)
    build_parser=sub.add_parser('build'); build_parser.add_argument('output',type=Path)
    build_parser.add_argument('--candidate-build',type=Path,required=True); build_parser.add_argument('--release',type=Path,required=True); build_parser.add_argument('--released',action='store_true')
    cap=sub.add_parser('capture'); cap.add_argument('output',type=Path); cap.add_argument('--build',type=Path,required=True)
    cap.add_argument('--gate',type=Path,action='append',required=True); cap.add_argument('--released',action='store_true')
    check=sub.add_parser('check'); check.add_argument('capture',type=Path)
    args=parser.parse_args(); previous=signal.getsignal(signal.SIGTERM)
    def stopped(signum,frame): raise KeyboardInterrupt('Google controller received SIGTERM')
    signal.signal(signal.SIGTERM,stopped)
    try:
        if args.operation=='check':
            info,rows,_=load(args.capture.resolve()); print('PASS 24 curves / '+str(len(rows))+' native calls')
        else:
            require(args.released,'explicit root release required')
            if args.operation=='build': build(args.output.resolve(),args.candidate_build.resolve(),args.release.resolve())
            else: capture(args.output.resolve(),args.build.resolve(),[p.resolve() for p in args.gate])
    finally: signal.signal(signal.SIGTERM,previous)


if __name__=='__main__': main()
