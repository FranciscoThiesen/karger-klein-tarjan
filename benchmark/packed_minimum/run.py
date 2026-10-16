#!/usr/bin/env python3
"""Bounded, paired packed-minimum experiment. Old evidence remains immutable."""
import argparse
import importlib.util
import json
from pathlib import Path
import signal
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location('packed_base', ROOT/'benchmark/scaling_investigation/candidates/run_candidate.py')
helper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(helper)
base = helper.base
require, sha, write, read, add = base.require, base.sha, base.write, helper.read, helper.add
identity, exact, policy_order = helper.identity, helper.exact, helper.policy_order
check_receipt, raw_rows = helper.check_receipt, helper.raw_rows
REVISION = 'b97eece086351554d3824dbc6d679f32d692b2dc'
POLICIES = ('reference', 'packed')
KINDS = ('reference', 'work', 'phase')
VARIANTS = {p+'-'+k: (p, k) for k in KINDS for p in POLICIES}
VARIANTS.update({'old_depth-'+k: ('old_depth', k) for k in ('reference','work')})
CHANGED = {'kkt/kkt.cpp', 'kkt/experimental_multigraph_contraction.hpp'}
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
GRAPH_SEEDS = (19000013, 19000043)
CHILD_SECONDS = 300
CAMPAIGN_SECONDS = 7200


def inventory():
    result = base.source_inventory()
    for path in (Path(helper.__file__), Path(__file__), HERE/'PROTOCOL.md', HERE/'test_run.py',
                 HERE/'packed_minimum_test.cpp'):
        add(result, path)
    return result


def defines(policy, kind, source):
    # Keep header definitions identical across translation units. Only the KKT
    # caller dispatches the template policy, so only that TU needs the switch.
    return base.VARIANTS[kind] + ['-DKKT_EXPERIMENT_DEPTH_QUERIES'] + (
        ['-DKKT_EXPERIMENT_PACKED_MINIMUM'] if policy == 'packed' and source == 'kkt/kkt.cpp' else [])


def paired_objects(variants):
    for kind in KINDS:
        a, b = [{Path(p).name: h for p, h in variants[policy+'-'+kind]['objects'].items()}
                for policy in POLICIES]
        require(set(a) == set(b) and {key for key in a if a[key] != b[key]} == {'kkt.o'},
                'paired object identity drift')
    for kind in ('reference','work'):
        old, reference = [{Path(p).name: h for p, h in variants[policy+'-'+kind]['objects'].items()}
                          for policy in ('old_depth', 'reference')]
        require(set(old) == set(reference) and {key for key in old if old[key] != reference[key]} <= {'kkt.o'},
                'old-depth control changed other objects')


def snapshot(out):
    """Archive exact parent native files and reject unrelated production changes."""
    paths = sorted({str(p.relative_to(ROOT)) for p in ROOT.glob('*/*.hpp')} | set(base.SOURCES))
    copies, altered = {}, []
    for name in paths:
        text = base.bounded_output(['/usr/bin/git', 'show', REVISION+':'+name])
        target = out/'parent-source'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream: stream.write(text)
        copies[str(target)] = sha(target)
        if sha(ROOT/name) != copies[str(target)]: altered.append(name)
    require(set(altered) == CHANGED, 'unexpected production delta from b97eece')
    return dict(revision=REVISION, source_sha256=copies, changed_paths=sorted(altered))


def build(out):
    out.mkdir(parents=True, exist_ok=False)
    current = inventory(); parent = snapshot(out)
    sdk = base.bounded_output(['/usr/bin/arch', '-arm64', '/usr/bin/xcrun', '--show-sdk-path']).strip()
    compiler = base.bounded_output(['/usr/bin/arch', '-arm64', '/usr/bin/clang++', '--version'])
    require('Apple clang' in compiler and 'Target: arm64-' in compiler, 'wrong native compiler')
    flags = base.BASE_FLAGS + ['-isysroot', sdk]
    records, variants = [], {}
    status = dict(schema='kkt_packed_build_v1', validation='running', source_sha256=current,
                  parent=parent, sdk=sdk, compiler=compiler, base_flags=flags, variants=variants, commands=records)
    try:
        for name, (policy, kind) in VARIANTS.items():
            folder = out/name; folder.mkdir(); objects = []
            for index, source in enumerate(base.SOURCES+['benchmark/scaling_investigation/diagnostic.cpp']):
                base.recheck(current); base.recheck(parent['source_sha256'])
                if policy == 'old_depth' and source != 'kkt/kkt.cpp':
                    objects.append(str(out/('reference-'+kind)/(Path(source).stem+'.o')))
                    continue
                obj = folder/(Path(source).stem+'.o'); objects.append(str(obj))
                src = out/'parent-source'/source if policy == 'old_depth' else ROOT/source
                include = ['-I'+str(out/'parent-source')] if policy == 'old_depth' else []
                command = ['/usr/bin/arch', '-arm64', '/usr/bin/clang++']+include+flags+defines(policy, kind, source)+['-c', str(src), '-o', str(obj)]
                records.append(base.run_owned(command, folder, f'compile-{index}', timeout=180, rss_cap=4*1024**3))
            binary = folder/'diagnostic'
            command = ['/usr/bin/arch', '-arm64', '/usr/bin/clang++', '-isysroot', sdk, '-L'+sdk+'/usr/lib']+objects+['-Wl,-stack_size,0x20000000', '-o', str(binary)]
            records.append(base.run_owned(command, folder, 'link', timeout=60))
            variants[name] = dict(policy=policy, instrumentation=kind, binary=str(binary), sha256=sha(binary),
                                  profile=base.binary_profile(binary), objects={str(Path(p).relative_to(out)):sha(p) for p in objects})
        paired_objects(variants); base.recheck(current); base.recheck(parent['source_sha256'])
        status['validation'] = 'pass'
    except BaseException as error:
        status.update(validation='failed', error=repr(error)); raise
    finally: write(out/'build.json', status)


def check_build(path):
    path = Path(path).resolve(); record, digest = read(path); out = path.parent
    require(record['schema'] == 'kkt_packed_build_v1' and record['validation'] == 'pass', 'bad packed build')
    require(record['source_sha256'] == inventory(), 'current source inventory drift')
    require(record['parent']['revision'] == REVISION and set(record['parent']['changed_paths']) == CHANGED,
            'parent identity drift')
    native = {str(p.relative_to(ROOT)) for p in ROOT.glob('*/*.hpp')} | set(base.SOURCES)
    require(set(record['parent']['source_sha256']) == {str(out/'parent-source'/name) for name in native},
            'incomplete parent source snapshot')
    require({name for name in native if sha(ROOT/name) != record['parent']['source_sha256'][str(out/'parent-source'/name)]} == CHANGED,
            'parent/current source delta drift')
    bound = {}; add(bound, path, digest)
    for inventory_ in (record['source_sha256'], record['parent']['source_sha256']):
        for p, h in inventory_.items(): add(bound, p, h)
    require(set(record['variants']) == set(VARIANTS), 'missing build variants')
    flags = base.BASE_FLAGS+['-isysroot', record['sdk']]
    require(record['base_flags'] == flags, 'build flags drift')
    commands = []
    for name, (policy, kind) in VARIANTS.items():
        value = record['variants'][name]; folder = out/name; objects = []
        require(value['policy'] == policy and value['instrumentation'] == kind, 'variant identity drift')
        for index, source in enumerate(base.SOURCES+['benchmark/scaling_investigation/diagnostic.cpp']):
            if policy == 'old_depth' and source != 'kkt/kkt.cpp':
                objects.append(str(out/('reference-'+kind)/(Path(source).stem+'.o'))); continue
            obj = folder/(Path(source).stem+'.o'); objects.append(str(obj))
            src = out/'parent-source'/source if policy == 'old_depth' else ROOT/source
            include = ['-I'+str(out/'parent-source')] if policy == 'old_depth' else []
            commands.append((folder/f'compile-{index}.json', ['/usr/bin/arch', '-arm64', '/usr/bin/clang++']+include+flags+defines(policy,kind,source)+['-c',str(src),'-o',str(obj)]))
        commands.append((folder/'link.json', ['/usr/bin/arch','-arm64','/usr/bin/clang++','-isysroot',record['sdk'],'-L'+record['sdk']+'/usr/lib']+objects+['-Wl,-stack_size,0x20000000','-o',str(folder/'diagnostic')]))
        require(value['binary'] == str(folder/'diagnostic') and set(value['objects']) == {str(Path(p).relative_to(out)) for p in objects}, 'binary/object paths drift')
        require(value['profile']['description'] == 'Mach-O 64-bit executable arm64' and value['profile']['stack_bytes'] == 536870912, 'native profile drift')
        add(bound, value['binary'], value['sha256'])
        for p,h in value['objects'].items(): add(bound,out/p,h)
    require(len(record['commands']) == len(commands) == 64, 'incomplete compile/link receipts')
    for saved, (receipt_path, command) in zip(record['commands'], commands):
        require(check_receipt(receipt_path, command, bound) == saved, 'build receipt mismatch')
        add(bound,receipt_path.with_suffix('.stdout'),saved['stdout_sha256'])
        add(bound,receipt_path.with_suffix('.stderr'),saved['stderr_sha256'])
    paired_objects(record['variants']); base.recheck(bound)
    return record, bound


def cases_for(sizes, graphs=GRAPH_SEEDS):
    return [dict(family=f, n=n, graph_seed=g, sampling_seed=3001)
            for gi,g in enumerate(graphs) for n in (sizes if gi == 0 else tuple(reversed(sizes))) for f in FAMILIES]


def full_cases():
    sizes = tuple(2**i for i in range(10,21))
    return [dict(family=f,n=n,graph_seed=g,sampling_seed=3001,size_order=order)
            for order in ('ascending','descending') for g in GRAPH_SEEDS
            for n in (sizes if order=='ascending' else tuple(reversed(sizes))) for f in FAMILIES]


def schedule(mode):
    screen = (1024,16384,262144,1048576)
    if mode == 'smoke': return cases_for((1024,),GRAPH_SEEDS[:1]),('old_depth','reference','packed'),'work',1
    if mode == 'work': return cases_for(screen),('old_depth','reference','packed'),'work',1
    if mode == 'timing': return cases_for(screen),POLICIES,'reference',3
    if mode == 'phase': return cases_for(screen),POLICIES,'phase',3
    if mode == 'control': return cases_for((1024,1048576),GRAPH_SEEDS[:1]),('old_depth','reference','packed'),'reference',3
    if mode == 'full-work': return full_cases(),POLICIES,'work',1
    if mode == 'full-timing': return full_cases(),POLICIES,'reference',3
    raise ValueError('unknown capture mode')


def declaration_for(mode):
    cases,policies,kind,reps = schedule(mode)
    return dict(mode=mode,cases=cases,policies=list(policies),instrumentation=kind,repetitions=reps,warmups=1,
                input_boundary='unchanged tuple conversion + solver + temporary input destruction',
                global_limit_seconds=CAMPAIGN_SECONDS,child_limit_seconds=CHILD_SECONDS,rss_limit_bytes=12*1024**3,
                order=('both ascending and descending for each graph seed' if mode.startswith('full-') else 'G1 sizes ascending; G2 descending')+'; two-policy alternation or three-policy rotation by case',
                uncertainty=('one sampling seed; paired labels are separate processes' if mode.startswith('full-') else 'graph seed and size order confounded; one sampling seed; paired labels are separate processes'))


def equal_work(rows):
    require(len(rows) in (2,3), 'need every policy work row')
    a = rows[0]
    require(all(set(b) == set(base.work_fields()) for b in rows), 'work counter schema mismatch')
    require(all(a == b for b in rows), 'packed/reference/old-depth work differs')
    require(a['contraction_edges'] > 0 and a['contraction_calls'] > 0, 'missing contraction dispatch workload')


def prerequisites(paths, build_path, record, bound, mode):
    seen = set()
    for path in paths:
        gate,digest = read(path); add(bound,path,digest)
        require(gate['validation'] == 'pass','failed correctness prerequisite')
        if gate.get('schema') == 'kkt_packed_capture_v1':
            require(gate['mode'] in ('smoke','work','full-work'), 'timing gate is not a work capture')
            checked,_,gate_bound = load(path)
            require(checked['build_record_sha256'] == sha(build_path),'work gate different build')
            for p,h in gate_bound.items(): add(bound,p,h)
            seen.add(checked['mode'])
        else:
            require(gate.get('schema') == 'kkt_packed_correctness_v1' and gate['native_pass'] is True
                    and gate['sanitizers_pass'] is True and gate['owned_groups_empty'] is True,
                    'incomplete native/sanitizer gate')
            require(gate['source_sha256'] == record['source_sha256'], 'correctness tested different sources')
            require(type(gate['bound_sha256']) is dict and bool(gate['bound_sha256']), 'unbound correctness evidence')
            for p,h in gate['bound_sha256'].items(): add(bound,p,h)
            seen.add('correctness')
    needed = {'smoke','work','correctness'} | ({'full-work'} if mode == 'full-timing' else set())
    require(seen == needed, 'missing or extra correctness gates: '+str(needed-seen))
    base.recheck(bound)


def command_for(record, case, policy, kind, reps):
    return ['/usr/bin/arch','-arm64',record['variants'][policy+'-'+kind]['binary'],case['family'],str(case['n']),str(case['graph_seed']),str(case['sampling_seed']),str(reps)]


def capture(out, build_path, mode, gates):
    out.mkdir(parents=True,exist_ok=False)
    record,bound = check_build(build_path)
    if mode in ('timing','phase','control','full-timing'): prerequisites(gates,build_path,record,bound,mode)
    cases,policies,kind,reps = schedule(mode); historical = base.historical_inputs()
    add(bound,base.GOOGLE_CAPTURE,base.GOOGLE_SHA)
    declaration = declaration_for(mode); write(out/'declaration.json',declaration); add(bound,out/'declaration.json')
    captures=[]; started=time.monotonic_ns()
    status=dict(schema='kkt_packed_capture_v1',validation='running',mode=mode,build_record=str(build_path.resolve()),
                build_record_sha256=sha(build_path),gates=[str(p.resolve()) for p in gates],declaration=declaration,captures=captures)
    try:
        for index,case in enumerate(cases):
            work=[]
            for policy in policy_order(policies,index):
                base.recheck(bound); remaining=CAMPAIGN_SECONDS-(time.monotonic_ns()-started)/1e9
                require(remaining>0,'campaign deadline')
                label=f'{index:03d}-{policy}'; command=command_for(record,case,policy,kind,reps)
                base.run_owned(command,out,label,timeout=min(CHILD_SECONDS,remaining))
                require(time.monotonic_ns()-started<=CAMPAIGN_SECONDS*1e9,'campaign deadline')
                receipt=check_receipt(out/(label+'.json'),command,bound)
                values=raw_rows(out/(label+'.stdout'),case,kind,reps,historical[identity(case)],bound)
                add(bound,out/(label+'.stderr'),receipt['stderr_sha256'])
                require(sha(out/(label+'.stdout'))==receipt['stdout_sha256'],'raw/receipt mismatch')
                if kind=='work': work.append(values[0]['work'])
                captures.append(dict(case=case,policy=policy,variant=policy+'-'+kind,label=label,rows=len(values),
                                     stdout=str(out/(label+'.stdout')),receipt=str(out/(label+'.json'))))
                write(out/'progress.json',dict(validation='in_progress',completed=len(captures),total=len(cases)*len(policies)))
                print(f'{mode}: {len(captures)}/{len(cases)*len(policies)}',flush=True)
            if kind=='work': equal_work(work)
        base.recheck(bound); require(time.monotonic_ns()-started<=CAMPAIGN_SECONDS*1e9,'campaign deadline')
        status['validation']='pass'
    except BaseException as error:
        status.update(validation='failed',error=repr(error)); raise
    finally:
        status.update(duration_s=(time.monotonic_ns()-started)/1e9,bound_sha256=bound,native_process_may_still_be_running=base._launch_blocked)
        write(out/'capture.json',status)


def load(path):
    """Return (checked capture, all raw rows with policy/variant/case_index, hashes)."""
    path=Path(path).resolve(); info,digest=read(path)
    require(info['schema']=='kkt_packed_capture_v1' and info['validation']=='pass'
            and info['native_process_may_still_be_running'] is False,'incomplete packed capture')
    record,bound=check_build(Path(info['build_record']))
    require(sha(info['build_record'])==info['build_record_sha256'],'build record drift')
    if info['mode'] in ('timing','phase','control','full-timing'):
        prerequisites(info['gates'],Path(info['build_record']),record,bound,info['mode'])
    add(bound,base.GOOGLE_CAPTURE,base.GOOGLE_SHA)
    declaration,declaration_hash=read(path.parent/'declaration.json'); add(bound,path.parent/'declaration.json',declaration_hash)
    require(exact(declaration,declaration_for(info['mode'])) and exact(info['declaration'],declaration),'declaration drift')
    expected=base.historical_inputs(); cases,policies,kind,reps=schedule(info['mode'])
    matrix=[(i,c,p) for i,c in enumerate(cases) for p in policy_order(policies,i)]
    required=set(bound)
    for index,case,policy in matrix:
        required.update(str(path.parent/(f'{index:03d}-{policy}'+suffix)) for suffix in ('.stdout','.stderr','.json'))
    require(required<=set(info['bound_sha256']),'capture omitted required bound artifacts')
    for p,h in info['bound_sha256'].items(): add(bound,p,h)
    require(len(info['captures'])==len(matrix),'incomplete captured matrix')
    rows=[]; work={}
    for (index,case,policy),item in zip(matrix,info['captures']):
        label=f'{index:03d}-{policy}'; raw=path.parent/(label+'.stdout'); receipt_path=path.parent/(label+'.json')
        require(exact(item['case'],case) and item['policy']==policy and item['variant']==policy+'-'+kind
                and item['label']==label and type(item['rows']) is int and item['rows']==reps+1,'capture identity/order drift')
        require(Path(item['stdout'])==raw and Path(item['receipt'])==receipt_path,'child path substitution')
        receipt=check_receipt(receipt_path,command_for(record,case,policy,kind,reps),bound)
        values=raw_rows(raw,case,kind,reps,expected[identity(case)],bound)
        require(sha(raw)==receipt['stdout_sha256'],'raw/receipt mismatch'); add(bound,raw.with_suffix('.stderr'),receipt['stderr_sha256'])
        if kind=='work': work.setdefault(index,[]).append(values[0]['work'])
        rows.extend(dict(row,policy=policy,variant=policy+'-'+kind,case_index=index,
                         **({'size_order':case['size_order']} if 'size_order' in case else {})) for row in values)
    for value in work.values(): equal_work(value)
    require(type(info['duration_s']) in (int,float) and 0<=info['duration_s']<=CAMPAIGN_SECONDS,'invalid campaign duration')
    add(bound,path,digest); base.recheck(bound)
    return info,rows,bound


def main():
    parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest='action',required=True)
    b=sub.add_parser('build'); b.add_argument('output',type=Path)
    c=sub.add_parser('capture'); c.add_argument('output',type=Path); c.add_argument('--build',required=True,type=Path)
    c.add_argument('--mode',choices=['smoke','work','timing','phase','control','full-work','full-timing'],required=True)
    c.add_argument('--gate',action='append',type=Path,default=[])
    r=sub.add_parser('check'); r.add_argument('capture',type=Path)
    args=parser.parse_args(); prior=signal.getsignal(signal.SIGTERM)
    def stopped(signum,frame): raise KeyboardInterrupt('packed controller received SIGTERM')
    signal.signal(signal.SIGTERM,stopped)
    try:
        if args.action=='build': build(args.output.resolve())
        elif args.action=='capture': capture(args.output.resolve(),args.build.resolve(),args.mode,args.gate)
        else:
            info,rows,_=load(args.capture.resolve()); print(f'PASS {info["mode"]}: {len(info["captures"])} children, {len(rows)} rows')
    finally: signal.signal(signal.SIGTERM,prior)


if __name__=='__main__': main()
