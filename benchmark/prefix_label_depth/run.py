#!/usr/bin/env python3
"""Bounded, paired prefix-label depth experiment. Old evidence remains immutable."""
import argparse
import importlib.util
import json
import re
from pathlib import Path
import signal
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location('prefix_base', ROOT/'benchmark/scaling_investigation/candidates/run_candidate.py')
helper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(helper)
base = helper.base
require, sha, write, read, add = base.require, base.sha, base.write, helper.read, helper.add
identity, exact, policy_order = helper.identity, helper.exact, helper.policy_order
check_receipt, raw_rows = helper.check_receipt, helper.raw_rows
# Exact accepted composed/depth sibling parent; never infer a different HEAD.
REVISION = '92ff6eb3e4cc33e1d082f0b05f1985465314aa23'
PARENT_POLICY = 'composed'
EXPECTED_ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
POLICIES = ('reference', 'prefix')
KINDS = ('reference', 'work', 'phase')
VARIANTS = {p+'-'+k: (p, k) for k in KINDS for p in POLICIES}
VARIANTS.update({'old_parent-'+k: ('old_parent', k) for k in ('reference','work')})
CHANGED = {'verifier/verifier_v2.cpp'}
ADDED = {'verifier/experimental_prefix_label_depth.hpp'}
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
GRAPH_SEEDS = (19000013, 19000043)
CHILD_SECONDS = 300
CAMPAIGN_SECONDS = 7200
_contract_spec = importlib.util.spec_from_file_location('prefix_contract', HERE/'contract.py')
contract = importlib.util.module_from_spec(_contract_spec); _contract_spec.loader.exec_module(contract)


def inventory():
    result = base.source_inventory()
    for path in (Path(helper.__file__), Path(__file__), HERE/'PROTOCOL.md', HERE/'CODEGEN.md', HERE/'test_run.py',
                 HERE/'prefix_label_depth_test.cpp', HERE/'contract.py', HERE/'test_contract.py'):
        add(result, path)
    return result


def defines(policy, kind, source):
    return contract.defines(PARENT_POLICY,policy,kind,source,base.VARIANTS)


def require_bound_parent(check_head=False):
    require(re.fullmatch(r'[0-9a-f]{40}', REVISION) is not None,
            'unresolved accepted parent revision; no build is authorized by this preparation')
    require(PARENT_POLICY == 'composed', 'unresolved accepted parent policy')
    require(ROOT == EXPECTED_ROOT, 'install the new package in the declared isolated worktree')
    if check_head:
        require(base.bounded_output(['/usr/bin/git','rev-parse','HEAD']).strip() == REVISION,
                'new worktree HEAD differs from the explicitly bound accepted parent commit')


def paired_objects(variants):
    for kind in KINDS:
        a, b = [{Path(p).name: h for p, h in variants[policy+'-'+kind]['objects'].items()}
                for policy in POLICIES]
        require(set(a) == set(b) and {key for key in a if a[key] != b[key]} == {'verifier_v2.o'},
                'paired object identity drift')
    for kind in ('reference','work'):
        old, reference = [{Path(p).name: h for p, h in variants[policy+'-'+kind]['objects'].items()}
                          for policy in ('old_parent', 'reference')]
        require(set(old) == set(reference) and {key for key in old if old[key] != reference[key]} <= {'verifier_v2.o'},
                'old-parent control changed other objects')


def snapshot(out):
    """Archive exact parent native files and reject unrelated production changes."""
    require_bound_parent()
    paths = sorted(({str(p.relative_to(ROOT)) for p in ROOT.glob('*/*.hpp')} | set(base.SOURCES))-ADDED)
    require(all((ROOT/name).is_file() for name in ADDED), 'missing declared added header')
    require(base.bounded_output(['/usr/bin/git','ls-tree','--name-only',REVISION,'--',*sorted(ADDED)]).strip()=='',
            'declared added header already exists in parent')
    copies, altered = {}, []
    for name in paths:
        text = base.bounded_output(['/usr/bin/git', 'show', REVISION+':'+name])
        target = out/'parent-source'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream: stream.write(text)
        copies[str(target)] = sha(target)
        if sha(ROOT/name) != copies[str(target)]: altered.append(name)
    require(set(altered) == CHANGED, 'unexpected production delta from accepted parent')
    return dict(revision=REVISION, policy=PARENT_POLICY, source_sha256=copies, changed_paths=sorted(altered), added_paths=sorted(ADDED))


def build(out):
    require_bound_parent(check_head=True)
    out.mkdir(parents=True, exist_ok=False)
    current = inventory(); parent = snapshot(out)
    sdk = base.bounded_output(['/usr/bin/arch', '-arm64', '/usr/bin/xcrun', '--show-sdk-path']).strip()
    compiler = base.bounded_output(['/usr/bin/arch', '-arm64', '/usr/bin/clang++', '--version'])
    require('Apple clang' in compiler and 'Target: arm64-' in compiler, 'wrong native compiler')
    flags = base.BASE_FLAGS + ['-isysroot', sdk]
    records, variants = [], {}
    status = dict(schema='kkt_prefix_build_v1', validation='running', source_sha256=current,
                  parent=parent, sdk=sdk, compiler=compiler, base_flags=flags, variants=variants, commands=records)
    try:
        for name, (policy, kind) in VARIANTS.items():
            folder = out/name; folder.mkdir(); objects = []
            for index, source in enumerate(base.SOURCES+['benchmark/scaling_investigation/diagnostic.cpp']):
                base.recheck(current); base.recheck(parent['source_sha256'])
                if policy == 'old_parent' and source != 'verifier/verifier_v2.cpp':
                    objects.append(str(out/('reference-'+kind)/(Path(source).stem+'.o')))
                    continue
                obj = folder/(Path(source).stem+'.o'); objects.append(str(obj))
                src = out/'parent-source'/source if policy == 'old_parent' else ROOT/source
                include = ['-I'+str(out/'parent-source')] if policy == 'old_parent' else []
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
    require_bound_parent()
    path = Path(path).resolve(); record, digest = read(path); out = path.parent
    require(record['schema'] == 'kkt_prefix_build_v1' and record['validation'] == 'pass' and 'error' not in record, 'bad prefix build')
    require(record['source_sha256'] == inventory(), 'current source inventory drift')
    require(record['parent']['revision'] == REVISION and record['parent']['policy']==PARENT_POLICY
            and set(record['parent']['changed_paths']) == CHANGED and set(record['parent']['added_paths'])==ADDED,
            'parent identity drift')
    native = ({str(p.relative_to(ROOT)) for p in ROOT.glob('*/*.hpp')} | set(base.SOURCES))-ADDED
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
            if policy == 'old_parent' and source != 'verifier/verifier_v2.cpp':
                objects.append(str(out/('reference-'+kind)/(Path(source).stem+'.o'))); continue
            obj = folder/(Path(source).stem+'.o'); objects.append(str(obj))
            src = out/'parent-source'/source if policy == 'old_parent' else ROOT/source
            include = ['-I'+str(out/'parent-source')] if policy == 'old_parent' else []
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



def schedule(mode):
    screen = (1024,16384,262144,1048576)
    if mode == 'smoke': return cases_for((1024,),GRAPH_SEEDS[:1]),('old_parent','reference','prefix'),'work',1
    if mode == 'work': return cases_for(screen),('old_parent','reference','prefix'),'work',1
    if mode == 'timing': return cases_for(screen),POLICIES,'reference',3
    if mode == 'phase': return cases_for(screen),POLICIES,'phase',3
    if mode == 'control': return cases_for((1024,1048576),GRAPH_SEEDS[:1]),('old_parent','reference','prefix'),'reference',3
    raise ValueError('unknown capture mode')


def declaration_for(mode):
    cases,policies,kind,reps = schedule(mode)
    return dict(mode=mode,cases=cases,policies=list(policies),instrumentation=kind,repetitions=reps,warmups=1,
                input_prefix='unchanged tuple conversion + solver + temporary input destruction',
                global_limit_seconds=CAMPAIGN_SECONDS,child_limit_seconds=CHILD_SECONDS,rss_limit_bytes=12*1024**3,
                order='G1 sizes ascending; G2 descending; two-policy alternation or three-policy rotation by case',
                uncertainty='graph seed and size order confounded; one sampling seed; paired labels are separate processes')


def equal_work(rows):
    require(set(base.work_fields())==set(contract.WORK_FIELDS),'65-field schema drift')
    return contract.equal_work(rows)


def validate_codegen_prerequisite(gate,build_path,record,bound):
    """Revalidate the archived review, not merely a handcrafted gate pass bit."""
    source=HERE/'correctness.py'; declared=gate['bound_sha256']
    require(declared.get(str(source.resolve()))==sha(source), 'correctness validator source not bound')
    review=gate.get('dispatch_review')
    require(type(review) is dict and type(review.get('record')) is str
            and Path(review['record']).is_absolute(), 'missing archived dispatch review')
    path=Path(review['record']).resolve()
    require(review['record']==str(path) and declared.get(str(path))==review.get('sha256')==sha(path),
            'dispatch review path/hash omitted or changed')
    spec=importlib.util.spec_from_file_location('prefix_prerequisite_review',source)
    checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    proof={}; actual=checker.check_dispatch_review(path,build_path,record,proof)
    checker.check_macro_prerequisites(gate,build_path,record,proof)
    require(exact(actual,review),'dispatch review metadata differs from actual archived proof')
    require(all(declared.get(p)==h for p,h in proof.items()),'correctness gate omitted dispatch evidence')
    add(bound,source,declared[str(source.resolve())])
    for p,h in proof.items(): add(bound,p,h)


def prerequisites(paths, build_path, record, bound, mode):
    seen = set()
    for path in paths:
        gate,digest = read(path); add(bound,path,digest)
        require(gate['validation'] == 'pass' and 'error' not in gate,'failed correctness prerequisite')
        if gate.get('schema') == 'kkt_prefix_capture_v1':
            require(gate['mode'] in ('smoke','work'), 'timing gate is not a work capture')
            checked,_,gate_bound = load(path)
            require(checked['build_record_sha256'] == sha(build_path),'work gate different build')
            for p,h in gate_bound.items(): add(bound,p,h)
            seen.add(checked['mode'])
        else:
            require(gate.get('schema') == 'kkt_prefix_correctness_v1' and gate['native_pass'] is True
                    and gate['sanitizers_pass'] is True and gate['owned_groups_empty'] is True
                    and gate.get('focused_exact_prefix_pass') is True
                    and gate.get('macro_prerequisites_pass') is True
                    and gate.get('dispatch_codegen_pass') is True
                    and gate.get('native_process_may_still_be_running') is False
                    and gate.get('build_record') == str(build_path.resolve())
                    and gate.get('build_record_sha256') == sha(build_path),
                    'incomplete native/sanitizer gate')
            require(gate['source_sha256'] == record['source_sha256'], 'correctness tested different sources')
            require(type(gate['bound_sha256']) is dict and bool(gate['bound_sha256']), 'unbound correctness evidence')
            validate_codegen_prerequisite(gate,build_path,record,bound)
            for p,h in gate['bound_sha256'].items(): add(bound,p,h)
            seen.add('correctness')
    needed = {'smoke','work','correctness'}
    require(seen == needed, 'missing or extra correctness gates: '+str(needed-seen))
    base.recheck(bound)


def command_for(record, case, policy, kind, reps):
    return ['/usr/bin/arch','-arm64',record['variants'][policy+'-'+kind]['binary'],case['family'],str(case['n']),str(case['graph_seed']),str(case['sampling_seed']),str(reps)]


def capture(out, build_path, mode, gates):
    out.mkdir(parents=True,exist_ok=False)
    record,bound = check_build(build_path)
    if mode in ('timing','phase','control'): prerequisites(gates,build_path,record,bound,mode)
    cases,policies,kind,reps = schedule(mode); historical = base.historical_inputs()
    add(bound,base.GOOGLE_CAPTURE,base.GOOGLE_SHA)
    declaration = declaration_for(mode); write(out/'declaration.json',declaration); add(bound,out/'declaration.json')
    captures=[]; deltas=[]; started=time.monotonic_ns()
    status=dict(schema='kkt_prefix_capture_v1',validation='running',mode=mode,build_record=str(build_path.resolve()),
                build_record_sha256=sha(build_path),gates=[str(p.resolve()) for p in gates],declaration=declaration,
                started_monotonic_ns=started,captures=captures)
    previous=started
    try:
        for index,case in enumerate(cases):
            work={}; phase_rows={}
            for policy in policy_order(policies,index):
                base.recheck(bound); remaining=CAMPAIGN_SECONDS-(time.monotonic_ns()-started)/1e9
                require(remaining>0,'campaign deadline')
                label=f'{index:03d}-{policy}'; command=command_for(record,case,policy,kind,reps)
                base.run_owned(command,out,label,timeout=min(CHILD_SECONDS,remaining))
                require(time.monotonic_ns()-started<=CAMPAIGN_SECONDS*1e9,'campaign deadline')
                receipt=check_receipt(out/(label+'.json'),command,bound)
                require(previous<=receipt['started_monotonic_ns']<=receipt['finished_monotonic_ns']<=time.monotonic_ns(),
                        'overlapping/out-of-order child receipt during capture')
                previous=receipt['finished_monotonic_ns']
                values=raw_rows(out/(label+'.stdout'),case,kind,reps,historical[identity(case)],bound)
                add(bound,out/(label+'.stderr'),receipt['stderr_sha256'])
                require(sha(out/(label+'.stdout'))==receipt['stdout_sha256'],'raw/receipt mismatch')
                if kind=='work': work[policy]=values[0]['work']
                if kind=='phase': phase_rows[policy]=values
                captures.append(dict(case=case,policy=policy,variant=policy+'-'+kind,label=label,rows=len(values),
                                     stdout=str(out/(label+'.stdout')),receipt=str(out/(label+'.json'))))
                write(out/'progress.json',dict(validation='in_progress',completed=len(captures),total=len(cases)*len(policies)))
                print(f'{mode}: {len(captures)}/{len(cases)*len(policies)}',flush=True)
            if kind=='work': deltas.append(equal_work(work))
            if kind=='phase': contract.phase_counts(phase_rows)
        if kind=='work': require(any(delta>0 for delta in deltas),'no positive prefix dispatch witness in declared matrix')
        base.recheck(bound); require(time.monotonic_ns()-started<=CAMPAIGN_SECONDS*1e9,'campaign deadline')
        status['validation']='pass'
    except BaseException as error:
        status.update(validation='failed',error=repr(error)); raise
    finally:
        finished=time.monotonic_ns()
        status.update(finished_monotonic_ns=finished,duration_s=(finished-started)/1e9,bound_sha256=bound,
                      native_process_may_still_be_running=base._launch_blocked,prefix_vertex_witnesses=deltas)
        write(out/'capture.json',status)


def load(path):
    """Return (checked capture, all raw rows with policy/variant/case_index, hashes)."""
    path=Path(path).resolve(); info,digest=read(path)
    require(info['schema']=='kkt_prefix_capture_v1' and info['validation']=='pass'
            and info['native_process_may_still_be_running'] is False and 'error' not in info,'incomplete prefix capture')
    record,bound=check_build(Path(info['build_record']))
    require(sha(info['build_record'])==info['build_record_sha256'],'build record drift')
    if info['mode'] in ('timing','phase','control'):
        prerequisites(info['gates'],Path(info['build_record']),record,bound,info['mode'])
    add(bound,base.GOOGLE_CAPTURE,base.GOOGLE_SHA)
    declaration,declaration_hash=read(path.parent/'declaration.json'); add(bound,path.parent/'declaration.json',declaration_hash)
    require(exact(declaration,declaration_for(info['mode'])) and exact(info['declaration'],declaration),'declaration drift')
    begin,end=info['started_monotonic_ns'],info['finished_monotonic_ns']
    require(base.uint(begin) and base.uint(end) and 0<=end-begin<=CAMPAIGN_SECONDS*1e9,'invalid campaign interval')
    expected=base.historical_inputs(); cases,policies,kind,reps=schedule(info['mode'])
    matrix=[(i,c,p) for i,c in enumerate(cases) for p in policy_order(policies,i)]
    required=set(bound)
    for index,case,policy in matrix:
        required.update(str(path.parent/(f'{index:03d}-{policy}'+suffix)) for suffix in ('.stdout','.stderr','.json'))
    require(required<=set(info['bound_sha256']),'capture omitted required bound artifacts')
    for p,h in info['bound_sha256'].items(): add(bound,p,h)
    require(len(info['captures'])==len(matrix),'incomplete captured matrix')
    rows=[]; work={}; phase_rows={}; previous=begin
    for (index,case,policy),item in zip(matrix,info['captures']):
        label=f'{index:03d}-{policy}'; raw=path.parent/(label+'.stdout'); receipt_path=path.parent/(label+'.json')
        require(exact(item['case'],case) and item['policy']==policy and item['variant']==policy+'-'+kind
                and item['label']==label and type(item['rows']) is int and item['rows']==reps+1,'capture identity/order drift')
        require(Path(item['stdout'])==raw and Path(item['receipt'])==receipt_path,'child path substitution')
        receipt=check_receipt(receipt_path,command_for(record,case,policy,kind,reps),bound)
        require(previous<=receipt['started_monotonic_ns']<=receipt['finished_monotonic_ns']<=end,
                'overlapping/out-of-order/outside-campaign child receipts')
        previous=receipt['finished_monotonic_ns']
        values=raw_rows(raw,case,kind,reps,expected[identity(case)],bound)
        require(sha(raw)==receipt['stdout_sha256'],'raw/receipt mismatch'); add(bound,raw.with_suffix('.stderr'),receipt['stderr_sha256'])
        if kind=='work': work.setdefault(index,{})[policy]=values[0]['work']
        if kind=='phase': phase_rows.setdefault(index,{})[policy]=values
        rows.extend(dict(row,policy=policy,variant=policy+'-'+kind,case_index=index) for row in values)
    if kind=='phase':
        for index in range(len(cases)): contract.phase_counts(phase_rows[index])
    deltas=[equal_work(work[i]) for i in range(len(cases))] if kind=='work' else []
    require(info['prefix_vertex_witnesses']==deltas,'prefix delta metadata mismatch')
    if kind=='work': require(any(delta>0 for delta in deltas),'no positive prefix dispatch witness')
    require(type(info['duration_s']) in (int,float) and info['duration_s']==(end-begin)/1e9,'invalid campaign duration')
    add(bound,path,digest); base.recheck(bound)
    return info,rows,bound


def main():
    parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest='action',required=True)
    b=sub.add_parser('build'); b.add_argument('output',type=Path)
    c=sub.add_parser('capture'); c.add_argument('output',type=Path); c.add_argument('--build',required=True,type=Path)
    c.add_argument('--mode',choices=['smoke','work','timing','phase','control'],required=True)
    c.add_argument('--gate',action='append',type=Path,default=[])
    r=sub.add_parser('check'); r.add_argument('capture',type=Path)
    args=parser.parse_args(); prior=signal.getsignal(signal.SIGTERM)
    def stopped(signum,frame): raise KeyboardInterrupt('prefix controller received SIGTERM')
    signal.signal(signal.SIGTERM,stopped)
    try:
        if args.action=='build': build(args.output.resolve())
        elif args.action=='capture': capture(args.output.resolve(),args.build.resolve(),args.mode,args.gate)
        else:
            info,rows,_=load(args.capture.resolve()); print(f'PASS {info["mode"]}: {len(info["captures"])} children, {len(rows)} rows')
    finally: signal.signal(signal.SIGTERM,prior)


if __name__=='__main__': main()
