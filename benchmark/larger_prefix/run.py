#!/usr/bin/env python3
"""Fixed-prefix size extension. Reuse frozen objects; never alter old evidence."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import signal
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
REVISION = '031062b944b6d060b7549f2d1a0925c8343e5d20'
PINS_SHA = 'bf876ce26542cadd749b1e236646961b31b4fd48e11ebe4f95d73af4dfb227e4'
ARCH = ['/usr/bin/arch', '-arm64']
CXX = '/usr/bin/clang++'
_spec = importlib.util.spec_from_file_location('larger_prefix_contract', HERE/'contract.py')
c = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(c)
require = c.require


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module(path, name):
    previous = list(sys.path)
    try:
        sys.path.insert(0, str(path.parent))
        spec = importlib.util.spec_from_file_location(name, path)
        result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
        return result
    finally: sys.path[:] = previous


def canonical(path):
    value = Path(path)
    require(value.is_absolute() and str(value.resolve()) == str(value), 'canonical absolute artifact path required')
    return value


def source_inventory():
    names = ('run.py', 'contract.py', 'test_run.py', 'diagnostic.cpp', 'before/diagnostic.cpp',
             'PROTOCOL.md', 'INSTALL.md', 'FROZEN_INPUTS.json')
    return {str((HERE/name).resolve()): sha(HERE/name) for name in names}


def frozen():
    """No launches: replay already completed selected-prefix evidence before reuse."""
    require(HERE == ROOT/'benchmark/larger_prefix', 'install at declared larger-prefix location')
    require(sha(HERE/'FROZEN_INPUTS.json') == PINS_SHA, 'frozen input pins drift')
    pins = json.loads((HERE/'FROZEN_INPUTS.json').read_text())
    require(pins['revision'] == REVISION, 'selected prefix revision drift')
    for path, digest in pins['frozen_sha256'].items(): require(sha(path) == digest, 'frozen helper/evidence drift: '+path)
    full = module(ROOT/'benchmark/prefix_label_depth/full_work.py', 'larger_prefix_frozen_work')
    info, rows, bound = full.load(Path(pins['full_work']))
    native = full.candidate
    parent, digest = native.read(pins['native_build'])
    require(info['build_record'] == pins['native_build'] and info['build_record_sha256'] == digest,
            'full-work/native-build join')
    release, _ = native.read(pins['release'])
    require(release['candidate_revision'] == REVISION and release['assertions'] == 'enabled', 'accepted revision/configuration')
    bridge = {}
    for row in rows:
        if row['policy'] != 'prefix' or row['n'] != c.SIZES[0]: continue
        key = c.identity(row)
        value = dict(fixture=tuple(row[k] for k in ('m','input_fingerprint','topology_fingerprint')), work=row['work'])
        require(key not in bridge or c.exact(bridge[key], value), 'historical bridge differs')
        bridge[key] = value
    require(set(bridge) == {c.identity(c.case(f, c.SIZES[0], g)) for g in c.SEEDS for f in c.FAMILIES}, 'six bridge inputs')
    before = (HERE/'before/diagnostic.cpp').read_text()
    require(before == (ROOT/'benchmark/scaling_investigation/diagnostic.cpp').read_text(), 'original driver drift')
    old = 'require(n>=1024 && n<=(1u<<20) && reps>=1 && reps<=12,"size/repetitions outside diagnostic bounds");'
    new = 'require((n==(1u<<20) || n==(1u<<21) || n==(1u<<22)) && reps==3,"size/repetitions outside larger-prefix bounds");'
    guard = '#if defined(NDEBUG) || defined(KKT_ENABLE_PHASE_STATS) || defined(KKT_SCALING_ALLOCATIONS)\n#error "larger-prefix requires assertions and plain or work instrumentation"\n#endif\n'
    require(before.count(old) == 1 and (HERE/'diagnostic.cpp').read_text() == guard+before.replace(old,new), 'driver changed beyond declared bounds/guard')
    for path, digest in {**pins['frozen_sha256'], **source_inventory()}.items(): native.add(bound, path, digest)
    native.base.recheck(bound)
    return native, parent, bridge, bound


def check_receipt(native, path, command, bound, seconds, rss):
    path = canonical(path); value, digest = native.read(path)
    c.receipt(value, command, str(ROOT), seconds, rss)
    native.add(bound, path, digest)
    for suffix, key in (('.stdout','stdout_sha256'),('.stderr','stderr_sha256')):
        native.add(bound, path.with_suffix(suffix), value[key])
        require(sha(path.with_suffix(suffix)) == value[key], 'receipt output hash drift')
    return value


def tool_recipes(out):
    return [(out/'compiler.json', ARCH+[CXX,'--version'],30,1024**3),
            (out/'sdk.json', ARCH+['/usr/bin/xcrun','--show-sdk-path'],30,1024**3)]


def toolchain_matches(parent, out):
    require((out/'compiler.stdout').read_text()==parent['compiler'], 'native compiler identity changed')
    require((out/'sdk.stdout').read_text().strip()==parent['sdk'], 'native SDK changed')


def recipes(parent, out):
    pins = json.loads((HERE/'FROZEN_INPUTS.json').read_text())
    old = Path(pins['native_build']).parent
    for kind in ('reference','work'):
        folder = out/kind; obj = folder/'diagnostic.o'; binary = folder/'diagnostic'
        flags = parent['base_flags']
        require(not any('NDEBUG' in flag for flag in flags), 'assertion configuration drift')
        # Same source-specific recipe as the old main: depth + optional WORK only.
        definitions = ['-DKKT_EXPERIMENT_DEPTH_QUERIES']
        if kind == 'work': definitions.insert(0, '-DKKT_ENABLE_WORK_STATS')
        objects = [old/('prefix-'+kind)/(Path(source).stem+'.o') for source in (
            'boruvka/boruvka.cpp','kruskal/kruskal.cpp','prim/prim.cpp','lca/lca.cpp',
            'union_find/union_find.cpp','graph_utils/graph_utils.cpp','verifier/verifier_v2.cpp','kkt/kkt.cpp')]
        require(all(str(p.relative_to(old)) in parent['variants']['prefix-'+kind]['objects'] for p in objects), 'missing selected production object')
        yield kind, objects, [
            (folder/'compile.json', ARCH+[CXX]+flags+definitions+['-c',str(HERE/'diagnostic.cpp'),'-o',str(obj)],180,4*1024**3),
            (folder/'link.json', ARCH+[CXX,'-isysroot',parent['sdk'],'-L'+parent['sdk']+'/usr/lib']+
             [str(p) for p in objects]+[str(obj),'-Wl,-stack_size,0x20000000','-o',str(binary)],60,12*1024**3),
            (folder/'file.json', ['/usr/bin/file','-b',str(binary)],60,1024**3),
            (folder/'otool.json', ['/usr/bin/otool','-l',str(binary)],60,1024**3)]


def inspect_profile(folder):
    require((folder/'file.stdout').read_text().strip() == 'Mach-O 64-bit executable arm64', 'non-native executable')
    loads = (folder/'otool.stdout').read_text()
    stacks = re.findall(r'\bcmd LC_MAIN\b(?:(?!Load command).)*?\bstacksize (\d+)', loads, re.S)
    require(stacks == ['536870912'], '512 MiB stack missing/duplicated')


def build(out):
    out = canonical(out); native, parent, _, bound = frozen()
    out.mkdir(parents=True, exist_ok=False)
    info = dict(schema='kkt_larger_prefix_build_v1', validation='running', revision=REVISION,
                source_sha256=source_inventory(), parent_build=json.loads((HERE/'FROZEN_INPUTS.json').read_text())['native_build'],
                variants={}, commands=[], bound_sha256=bound)
    native.base.write(out/'build.json',info)
    try:
        previous = 0
        for path,command,seconds,rss in tool_recipes(out):
            native.base.run_owned(command,path.parent,path.stem,timeout=seconds,rss_cap=rss)
            receipt=check_receipt(native,path,command,bound,seconds,rss)
            previous=c.serial(receipt,previous,time.monotonic_ns());info['commands'].append(receipt)
            require(path.with_suffix('.stderr').read_bytes()==b'', 'toolchain diagnostic output')
        toolchain_matches(parent,out)
        for kind, objects, commands in recipes(parent,out):
            for path, command, seconds, rss in commands:
                native.base.recheck(bound)
                native.base.run_owned(command,path.parent,path.stem,timeout=seconds,rss_cap=rss)
                receipt = check_receipt(native,path,command,bound,seconds,rss)
                previous = c.serial(receipt,previous,time.monotonic_ns())
                info['commands'].append(receipt)
                require(path.with_suffix('.stderr').read_bytes() == b'', 'unexpected build/profile diagnostics')
            inspect_profile(out/kind)
            outputs = [out/kind/'diagnostic.o',out/kind/'diagnostic']
            for path in outputs: native.add(bound,path)
            info['variants'][kind] = dict(binary=str(outputs[1]),binary_sha256=sha(outputs[1]),
                main_object=str(outputs[0]),main_object_sha256=sha(outputs[0]),
                reused_objects={str(path):sha(path) for path in objects})
        native.base.recheck(bound); require(not native.base._launch_blocked,'unknown native exit')
        info['validation']='pass'
    except BaseException as error:
        info.update(validation='failed',error=repr(error)); raise
    finally:
        info['native_process_may_still_be_running']=native.base._launch_blocked
        late=info['validation']=='pass' and native.base._launch_blocked
        if late:info.update(validation='failed',error='unknown native exit at finalization')
        native.base.write(out/'build.json',info)
        if late:raise RuntimeError(info['error'])


def check_build(path):
    path=canonical(path); native,parent,bridge,bound=frozen(); info,digest=native.read(path)
    require(info.get('schema')=='kkt_larger_prefix_build_v1' and info.get('validation')=='pass'
            and 'error' not in info and info.get('native_process_may_still_be_running') is False
            and info.get('revision')==REVISION and info.get('source_sha256')==source_inventory(), 'incomplete larger build')
    require(info['parent_build']==json.loads((HERE/'FROZEN_INPUTS.json').read_text())['native_build'], 'parent build path')
    require(set(info['variants'])=={'reference','work'} and len(info['commands'])==10,'build matrix')
    previous=index=0
    for receipt_path,command,seconds,rss in tool_recipes(path.parent):
        receipt=check_receipt(native,receipt_path,command,bound,seconds,rss)
        require(c.exact(receipt,info['commands'][index]),'stored toolchain receipt differs');index+=1
        previous=c.serial(receipt,previous,2**64-1)
        require(receipt_path.with_suffix('.stderr').read_bytes()==b'', 'toolchain diagnostics')
    toolchain_matches(parent,path.parent)
    for kind,objects,commands in recipes(parent,path.parent):
        for receipt_path,command,seconds,rss in commands:
            receipt=check_receipt(native,receipt_path,command,bound,seconds,rss)
            require(c.exact(receipt,info['commands'][index]),'stored build receipt differs');index+=1
            previous=c.serial(receipt,previous,2**64-1)
            require(receipt_path.with_suffix('.stderr').read_bytes()==b'','build diagnostics')
        inspect_profile(path.parent/kind)
        folder=path.parent/kind; value=info['variants'][kind]
        require(value==dict(binary=str(folder/'diagnostic'),binary_sha256=sha(folder/'diagnostic'),
            main_object=str(folder/'diagnostic.o'),main_object_sha256=sha(folder/'diagnostic.o'),
            reused_objects={str(p):sha(p) for p in objects}), 'built artifact identity')
        for p,h in {**value['reused_objects'],value['binary']:value['binary_sha256'],value['main_object']:value['main_object_sha256']}.items(): native.add(bound,p,h)
    require(all(info['bound_sha256'].get(p)==h for p,h in bound.items()),'build omits proof')
    for p,h in info['bound_sha256'].items(): native.add(bound,p,h)
    native.add(bound,path,digest);native.base.recheck(bound)
    return native,info,bridge,bound


def command(build,item):
    x=item['case']
    return ARCH+[build['variants'][item['kind']]['binary'],x['family'],str(x['n']),str(x['graph_seed']),'3001','3']


def read_child(native,out,index,item,build,bridge,ledger,bound,seconds,budget_checked_ns):
    label=f'{index:03d}-{item["kind"]}-{item["order"]}'
    receipt=check_receipt(native,out/(label+'.json'),command(build,item),bound,seconds,c.RSS)
    raw=out/(label+'.stdout'); digest=sha(raw)
    rows=[native.base.strict_json(line) for line in raw.read_text().splitlines()]
    key=c.identity(item['case']); historical=bridge.get(key)
    expected=ledger.get(key) if item['kind']=='reference' else (historical['fixture'] if historical else None)
    require(item['kind']!='reference' or expected is not None,'plain input lacks validated work ledger')
    values=c.fixture(rows,item,expected,historical['work'] if historical and item['kind']=='work' else None)
    native.base.validate_rows(rows,item['case'],item['kind'],3,native.base.work_fields(),values)
    require(sha(raw)==digest==receipt['stdout_sha256'],'raw changed during read')
    require((out/(label+'.stderr')).read_bytes()==b'','unexpected solver diagnostics')
    native.add(bound,raw,digest)
    if item['kind']=='work':
        require(key not in ledger,'duplicate work input');ledger[key]=values
    return dict(index=index,**item,label=label,rows=4,stdout=str(raw),receipt=str(out/(label+'.json')),
                deadline_seconds=seconds,budget_checked_monotonic_ns=budget_checked_ns,stdout_sha256=digest),rows,receipt


def capture(out,build_path):
    out=canonical(out);build_path=canonical(build_path)
    native,build_record,bridge,bound=check_build(build_path)
    out.mkdir(parents=True,exist_ok=False);native.base.write(out/'declaration.json',c.declaration());native.add(bound,out/'declaration.json')
    start=time.monotonic_ns();previous=start;ledger={};items=[]
    info=dict(schema='kkt_larger_prefix_capture_v1',validation='running',revision=REVISION,
              build_record=str(build_path),build_record_sha256=sha(build_path),source_sha256=source_inventory(),
              declaration=c.declaration(),started_monotonic_ns=start,captures=items,bound_sha256=bound)
    native.base.write(out/'capture.json',info)
    try:
        for index,item in enumerate(c.schedule()):
            native.base.recheck(bound); budget_checked=time.monotonic_ns(); seconds=c.remaining_timeout(start,budget_checked)
            label=f'{index:03d}-{item["kind"]}-{item["order"]}'
            native.base.run_owned(command(build_record,item),out,label,timeout=seconds,rss_cap=c.RSS)
            stored,rows,receipt=read_child(native,out,index,item,build_record,bridge,ledger,bound,seconds,budget_checked)
            require(budget_checked <= receipt['started_monotonic_ns'],'budget check after launch')
            previous=c.serial(receipt,previous,time.monotonic_ns());items.append(stored)
            native.base.write(out/'progress.json',dict(validation='running',completed=len(items),total=54))
            print(f'Larger prefix: {len(items)}/54',flush=True)
        require(len(items)==54 and len(ledger)==18,'incomplete larger matrix')
        native.base.recheck(bound);require(not native.base._launch_blocked,'unknown native exit')
        info['validation']='pass'
    except BaseException as error:
        info.update(validation='failed',error=repr(error));raise
    finally:
        okay=c.final_status(info,start,time.monotonic_ns(),native.base._launch_blocked)
        native.base.write(out/'capture.json',info)
        if not okay:raise RuntimeError(info['error'])


def load(path):
    path=canonical(path)
    # Load its build path using the frozen strict JSON reader after pin verification.
    native,_,_,_=frozen();info,digest=native.read(path)
    require(info.get('schema')=='kkt_larger_prefix_capture_v1' and info.get('validation')=='pass'
            and 'error' not in info and info.get('owned_groups_empty') is True
            and info.get('native_process_may_still_be_running') is False,'incomplete larger capture')
    native,build_record,bridge,bound=check_build(canonical(info['build_record']))
    require(info['build_record_sha256']==sha(info['build_record']) and info['revision']==REVISION
            and info['source_sha256']==source_inventory(),'capture build/source drift')
    declared,dh=native.read(path.parent/'declaration.json');native.add(bound,path.parent/'declaration.json',dh)
    require(c.exact(declared,c.declaration()) and c.exact(info['declaration'],declared),'schedule declaration drift')
    start,finish=info['started_monotonic_ns'],info['finished_monotonic_ns']
    require(c.uint(start) and c.uint(finish) and start<=finish<=start+c.CAMPAIGN_SECONDS*10**9
            and type(info['duration_s']) in (int,float) and info['duration_s']==(finish-start)/1e9,'campaign interval')
    c.validate_schedule(info['captures']);previous=start;ledger={};rows=[]
    for index,(item,saved) in enumerate(zip(c.schedule(),info['captures'])):
        seconds=saved['deadline_seconds']
        require(type(seconds) in (int,float) and 0<seconds<=c.CHILD_SECONDS,'child deadline domain')
        checked=saved['budget_checked_monotonic_ns']
        require(c.uint(checked) and previous<=checked and seconds==c.remaining_timeout(start,checked),
                'remaining campaign ceiling differs')
        value,raw,receipt=read_child(native,path.parent,index,item,build_record,bridge,ledger,bound,seconds,checked)
        require(c.exact(value,saved) and checked<=receipt['started_monotonic_ns'],'capture child order/identity/budget check')
        previous=c.serial(receipt,previous,finish)
        rows.extend(dict(row,kind=item['kind'],order=item['order'],case_index=index) for row in raw)
    require(len(ledger)==18 and len(rows)==216,'incomplete full matrix')
    require(all(info['bound_sha256'].get(p)==h for p,h in bound.items()),'capture omits proof')
    for p,h in info['bound_sha256'].items():native.add(bound,p,h)
    native.add(bound,path,digest);native.base.recheck(bound)
    return info,rows,bound


def main():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='action',required=True)
    b=sub.add_parser('build');b.add_argument('output',type=Path);b.add_argument('--released',action='store_true')
    v=sub.add_parser('check-build');v.add_argument('build',type=Path)
    p=sub.add_parser('capture');p.add_argument('output',type=Path);p.add_argument('--build',type=Path,required=True);p.add_argument('--released',action='store_true')
    q=sub.add_parser('check');q.add_argument('capture',type=Path)
    args=parser.parse_args()
    prior=signal.signal(signal.SIGTERM,lambda *unused: (_ for _ in ()).throw(KeyboardInterrupt('larger-prefix terminated')))
    try:
        if args.action=='build':require(args.released,'explicit root release required');build(args.output)
        elif args.action=='capture':require(args.released,'explicit root release required');capture(args.output,args.build)
        elif args.action=='check-build':check_build(args.build);print('PASS selected-prefix object reuse / 10 owned commands')
        else:_,rows,_=load(args.capture);print(f'PASS 54 children / {len(rows)} raw rows')
    finally:signal.signal(signal.SIGTERM,prior)


if __name__=='__main__':main()
