#!/usr/bin/env python3
"""Finite main recovery and two separately guarded mixed-size V6 passes."""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GUARD = ROOT/'benchmark/continuous_clock_guard'
OWNER = ROOT/'benchmark/scaling_investigation/run.py'
PARSER = ROOT/'benchmark/fused_boruvka_rusage/provenance/counter-main/parse.py'
OLD = ROOT/'benchmark/results/fused-boruvka-rusage-2026-10-17/build-metadata01/build.json'
MAIN_BUILD = ROOT/'benchmark/results/prefix-rusage-2026-10-17/build-metadata01'
MAIN = ROOT/'benchmark/fused_boruvka_rusage/provenance/counter-main/diagnostic.cpp'
POLICIES = ('reference', 'fused')
SIZES = (1024, 16384, 262144, 1048576)
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
TAG = 'kkt-causal-scaling-2026-10-24-order-v1'
RSS = 12*1024**3
FILES = ('run.py', 'prepare_build.py', 'README.md', 'PINS.json', 'INPUTS.json', 'BUILD_COMMANDS.json')


def need(ok, why):
    if not ok: raise RuntimeError(why)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()


def read(path):
    def pairs(items):
        d = {}
        for k, v in items:
            need(k not in d, 'duplicate JSON key'); d[k] = v
        return d
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs,
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))


def write(path, value):
    with Path(path).open('x') as f: json.dump(value, f, indent=2); f.write('\n')


def canonical(path):
    p = Path(path)
    need(p.is_absolute() and p.resolve() == p, 'canonical absolute path required')
    return p


def recheck(mapping):
    for p, h in mapping.items():
        canonical(p); need(sha(p) == h, 'source/product drift: '+p)


def inventory(): return {str(HERE/n): sha(HERE/n) for n in FILES}


def bindings():
    pins = read(HERE/'PINS.json')['sha256']; recheck(pins)
    return dict(pins, **inventory())


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result


def runtime():
    # Only the direct owner primitives, reviewed guard and pure raw parser.
    # No legacy paired controller, build replay or native command is imported.
    return (module(OWNER, 'causal_direct_owner'),
            module(GUARD/'continuous_guard.py', 'causal_continuous_guard'),
            module(PARSER, 'causal_v6_parser'))


def prepare(build_dir):
    bound = bindings(); old = read(OLD)
    need(old['validation'] == 'pass', 'historical paired build incomplete')
    compile_receipt = read(MAIN_BUILD/'reference/compile.json')
    cmd = list(compile_receipt['command'])
    need(cmd[-4] == '-c' and cmd[-2] == '-o', 'main compile shape')
    cmd[-3] = str(MAIN); cmd[-1] = str(build_dir/'diagnostic.o')
    commands = []
    def add(label, argv):
        commands.append(dict(label=label, argv=argv, timeout=60, rss_cap=RSS))
    add('compiler', ['/usr/bin/arch', '-arm64', '/usr/bin/clang++', '--version'])
    add('sdk', ['/usr/bin/xcrun', '--show-sdk-path'])
    add('compile-main', cmd)
    for policy in POLICIES:
        origin = next(r['command'] for r in old['commands']
                      if r['command'][-1] == old['variants'][policy]['binary'])
        link = [str(build_dir/'diagnostic.o') if x == old['variants'][policy]['main_object'] else x
                for x in origin]
        link[-1] = str(build_dir/(policy+'-diagnostic'))
        add('link-'+policy, link)
        add('file-'+policy, ['/usr/bin/file', '-b', link[-1]])
        add('otool-'+policy, ['/usr/bin/otool', '-l', link[-1]])
    need(len(commands) == 9, 'nine finite build commands')
    return dict(schema='kkt_causal_build_plan_v1', output=str(build_dir),
                commands=commands, bound_sha256=bound, historical_build_sha256=sha(OLD),
                scope='same main source/flags, new source/output paths; nine production objects unchanged')


def receipt(folder, item):
    label = item['label']; p = folder/(label+'.json'); r = read(p)
    need(r['schema'] == 'kkt_continuous_owned_v1' and r['validation'] == 'pass'
         and r['timing_quality'] == 'observations_accepted' and not r['clock_reasons']
         and 'error' not in r and 'cleanup_error' not in r, 'failed continuous child')
    need(r['command'] == item['argv'] and r['cwd'] == str(ROOT)
         and type(r['pgid']) is int and r['pgid'] > 1 and type(r['exit_code']) is int
         and r['exit_code'] == 0 and r['group_empty'] is True
         and r['native_process_may_still_be_running'] is False, 'child identity/ownership')
    need(r['deadline_seconds'] == item['timeout'] and r['rss_limit_bytes'] == item['rss_cap']
         and r['peak_sampled_group_rss_bytes'] <= item['rss_cap'], 'resource declaration')
    need(r['cleanup']['native_exit_known'] is True and r['cleanup']['group_exit_known'] is True
         and r['cleanup']['native_process_may_still_be_running'] is False, 'cleanup unknown')
    for suffix in ('stdout', 'stderr'):
        need(sha(folder/(label+'.'+suffix)) == r[suffix+'_sha256'], 'stream hash mismatch')
    need((folder/(label+'.stderr')).read_bytes() == b'', 'native stderr')
    need(0 <= r['started_continuous_ns'] <= r['exit_observed_continuous_ns']
         <= r['finished_continuous_ns']
         < r['started_continuous_ns']+item['timeout']*10**9, 'child continuous interval')
    return r


def check_clock(summary, records, guard):
    need(summary['validation'] == 'pass' and not summary['campaign_aborted']
         and summary['timing_quality'] == 'observations_accepted', 'campaign clock rejection')
    samples = summary['samples']; need(samples, 'missing clock samples')
    stream = iter(s['raw'] for s in samples)
    clock = guard.ClockGuard(summary['campaign_budget_ns']//10**9, reader=lambda: next(stream))
    owners = {}
    last = -1
    for r in records:
        need(last <= r['started_continuous_ns'], 'overlapping children')
        last = r['finished_continuous_ns']
        for s in r['clock_samples']:
            need(s['index'] not in owners and samples[s['index']] == s, 'child/campaign clock join')
            owners[s['index']] = r
    for s in samples:
        r = owners.get(s['index'])
        if r is not None and not s['label'].endswith(':before_launch'):
            clock.observe(s['label'], r['started_continuous_ns'], r['deadline_seconds']*10**9)
        else: clock.observe(s['label'])
        need(clock.samples[-1] == s, 'clock evidence replay differs')
    clock.require_ready()
    for k, v in clock.summary().items(): need(summary[k] == v, 'clock summary differs')
    for r in records: need(r['campaign_origin'] == clock.origin, 'different campaign origin')


def host():
    return dict(utc_ns=time.time_ns(), load_average=list(os.getloadavg()), logical_cpus=os.cpu_count())


def sequence(out, commands, seconds, validate):
    base, guard, parser = runtime(); clock = guard.ClockGuard(seconds)
    records = []; context = []; error = None
    out.mkdir(parents=True, exist_ok=False)
    try:
        clock.observe('campaign_start'); clock.require_ready()
        for index, item in enumerate(commands):
            before = host(); recheck(item['bound_sha256'])
            r = guard.run_owned(base, item['argv'], out, item['label'], clock,
                                item['timeout'], item['rss_cap'])
            records.append(r)
            context.append(dict(index=index, before=before, after=host()))
            validate(index, item, receipt(out, item), parser, base)
            recheck(item['bound_sha256'])
            clock.observe(item['label']+':validated'); clock.require_ready()
            print(f'completed {index+1}/{len(commands)} {item["label"]}', flush=True)
    except BaseException as e:
        error = e; clock.aborted = True
    finally:
        clock.observe('campaign_before_publication')
        try: clock.require_ready()
        except BaseException as e:
            if error is None: error = e
        s = clock.summary(); s.update(validation='pass' if error is None else 'failed',
                                     completed_children=len(records), host=context)
        if error is not None: s['error'] = repr(error)
        write(out/'continuous-campaign.json', s)
    if error is not None: raise error
    return records, s


def profile(out, label):
    if label == 'compiler':
        need((out/'compiler.stdout').read_bytes() == (MAIN_BUILD/'compiler.stdout').read_bytes(),
             'compiler changed; root review required')
    elif label == 'sdk':
        need((out/'sdk.stdout').read_bytes() == (MAIN_BUILD/'sdk.stdout').read_bytes(),
             'SDK changed; root review required')
    elif label.startswith('file-'):
        text = (out/(label+'.stdout')).read_text()
        need('arm64' in text and 'Mach-O 64-bit executable' in text and 'x86_64' not in text, 'not native arm64')
    elif label.startswith('otool-'):
        text = (out/(label+'.stdout')).read_text()
        need(re.search(r'stacksize\s+(?:0x0*20000000|536870912)\b', text), '512 MiB stack missing')


def validate_recovery(receipts):
    """Admit root's completed guarded nine-command recovery without relaunching."""
    manifest = read(HERE/'BUILD_COMMANDS.json'); products = canonical(manifest['output'])
    need(manifest['commands'] == prepare(products)['commands'], 'recovery recipe differs')
    need(manifest['source_and_object_sha256'] == read(HERE/'PINS.json')['sha256'], 'recovery inputs differ')
    summary = read(receipts/'continuous-campaign.json'); context = summary['recipe_context']
    recipe_path = canonical(context['recipe_path']); need(sha(recipe_path)==context['recipe_sha256'], 'root recipe drift')
    recipe = read(recipe_path)
    need(recipe['schema']=='kkt_continuous_recipe_v1' and recipe['released'] is True
         and recipe['commands']==manifest['commands']
         and 0 < recipe['campaign_seconds'] <= 7200
         and summary['campaign_budget_ns']==recipe['campaign_seconds']*10**9
         and summary['completed_children']==9, 'root recovery declaration')
    for key in ('helper_sha256','owner_sha256','native_inputs_sha256'):recheck(context[key])
    need(all(context['native_inputs_sha256'].get(p)==h for p,h in manifest['source_and_object_sha256'].items()), 'root build omits source bindings')
    records=[]
    for c in manifest['commands']:
        records.append(receipt(receipts/'children',c));profile(receipts/'children',c['label'])
    guard=module(GUARD/'continuous_guard.py','causal_build_check_guard')
    check_clock(summary,records,guard)
    return manifest,products,recipe_path


def seal_build(receipts):
    manifest,products,recipe_path=validate_recovery(receipts)
    record=dict(schema='kkt_causal_build_v1',validation='pass',receipts=str(receipts),
          manifest_sha256=sha(HERE/'BUILD_COMMANDS.json'),source_sha256=inventory(),
          recipe_path=str(recipe_path),recipe_sha256=sha(recipe_path),
          variants={p:dict(binary=str(products/(p+'-diagnostic')),binary_sha256=sha(products/(p+'-diagnostic'))) for p in POLICIES},
          main_sha256=sha(products/'diagnostic.o'),
          receipt_sha256={c['label']:sha(receipts/'children'/(c['label']+'.json')) for c in manifest['commands']},
          clock_sha256=sha(receipts/'continuous-campaign.json'),
          historical_main_sha256=read(OLD)['variants']['reference']['main_object_sha256'],
          historical_artifact_identity_claim=False)
    write(receipts/'build.pending.json',record)
    check_build(receipts/'build.pending.json')
    write(receipts/'build.json',record)
    print(receipts/'build.json')


def check_build(path):
    info = read(path); receipts = canonical(info['receipts'])
    need(info['schema'] == 'kkt_causal_build_v1' and info['validation'] == 'pass', 'build incomplete')
    need(info['source_sha256']==inventory() and info['manifest_sha256']==sha(HERE/'BUILD_COMMANDS.json'), 'build source drift')
    manifest,products,recipe_path=validate_recovery(receipts)
    need(info['recipe_path']==str(recipe_path) and info['recipe_sha256']==sha(recipe_path), 'build recipe drift')
    for c in manifest['commands']:
        need(sha(receipts/'children'/(c['label']+'.json'))==info['receipt_sha256'][c['label']], 'receipt drift')
    need(sha(receipts/'continuous-campaign.json') == info['clock_sha256'], 'build clock drift')
    need(sha(products/'diagnostic.o') == info['main_sha256'], 'main object drift')
    for p in POLICIES:
        need(info['variants'][p]['binary'] == str(products/(p+'-diagnostic')) and
             sha(products/(p+'-diagnostic')) == info['variants'][p]['binary_sha256'], 'binary drift')
    return info


def schedule(pass_index):
    need(type(pass_index) is int and pass_index in (1,2), 'pass must be 1 or 2')
    def rank(text): return hashlib.sha256((TAG+'|'+text).encode('ascii')).hexdigest()
    curves = [(f,g) for f in FAMILIES for g in SEEDS]
    assigned = {n: sorted(curves,key=lambda x:(rank(f'assign|{n}|{x[0]}|{x[1]}'),x)) for n in SIZES}
    cases = []
    for block in range(6):
        for n in sorted(SIZES,key=lambda n:(rank(f'within|{block}|{n}'),n)):
            f,g = assigned[n][block]
            cases.append(dict(case=dict(family=f,n=n,graph_seed=g,sampling_seed=3001),
                              order='AB' if (block+SIZES.index(n))%2 == 0 else 'BA', source_block=block))
    if pass_index == 2:
        cases.reverse()
        for c in cases: c['order'] = 'BA' if c['order']=='AB' else 'AB'
    result = []
    for index,c in enumerate(cases):
        for position,p in enumerate(POLICIES if c['order']=='AB' else POLICIES[::-1]):
            result.append(dict(index=len(result),case_index=index,block=index//4,position=position,policy=p,**c))
    return result


def commands(info, pass_index):
    bound = bindings()
    for v in info['variants'].values(): bound[v['binary']] = v['binary_sha256']
    return [dict(label=f'{c["index"]:03d}-{c["policy"]}',
                 argv=['/usr/bin/arch','-arm64',info['variants'][c['policy']]['binary'],
                       c['case']['family'],str(c['case']['n']),str(c['case']['graph_seed']),'3001','2'],
                 timeout=300,rss_cap=RSS,bound_sha256=bound,case_binding=c) for c in schedule(pass_index)]


def raw_rows(out,item,r,parser,base):
    c=item['case_binding']['case']; key=tuple(c[k] for k in ('family','n','graph_seed','sampling_seed'))
    expected={tuple(x[k] for k in ('family','n','graph_seed','sampling_seed')):
              tuple(x[k] for k in ('m','input_fingerprint','topology_fingerprint')) for x in read(HERE/'INPUTS.json')['cases']}
    rows=parser.rows((out/(item['label']+'.stdout')).read_text(),c,base,base.work_fields(),expected[key])
    parser.require_owned(rows,r['pgid']);return rows


def capture(out,build_path,pass_index):
    info=check_build(build_path);cmds=commands(info,pass_index)
    # Each invocation has its own 7200s continuous guard. Inter-pass gap is unmonitored.
    for c in cmds:c['bound_sha256'][str(build_path)]=sha(build_path)
    sequence(out,cmds,7200,lambda i,c,r,p,b:raw_rows(out,c,r,p,b))
    record=dict(schema='kkt_causal_scaling_capture_v1',validation='pass',
          pass_index=pass_index,schedule_tag=TAG,build=str(build_path),build_sha256=sha(build_path),
          source_sha256=inventory(),commands=cmds,children=48,rows=144,warmup_rows=48,measured_rows=96,
          clock_sha256=sha(out/'continuous-campaign.json'),
          receipt_sha256={c['label']:sha(out/(c['label']+'.json')) for c in cmds},
          inter_pass_guard=False,pooled=False)
    write(out/'capture.pending.json',record)
    check(out/'capture.pending.json')
    write(out/'capture.json',record)


def check(path):
    info=read(path);out=path.parent
    need(info['schema']=='kkt_causal_scaling_capture_v1' and info['validation']=='pass', 'incomplete capture')
    need(info['source_sha256']==inventory() and info['schedule_tag']==TAG, 'capture source drift')
    build_path=canonical(info['build']);need(sha(build_path)==info['build_sha256'],'build record drift')
    b=check_build(build_path);cmds=commands(b,info['pass_index'])
    for c in cmds:c['bound_sha256'][str(build_path)]=sha(build_path)
    need(info['commands']==cmds and info['children']==48 and info['rows']==144
         and info['warmup_rows']==48 and info['measured_rows']==96
         and info['inter_pass_guard'] is False and info['pooled'] is False,'capture declaration')
    base,guard,parser=runtime();records=[];calls=[]
    for item in cmds:
        recheck(item['bound_sha256'])
        need(sha(out/(item['label']+'.json'))==info['receipt_sha256'][item['label']],'receipt drift')
        r=receipt(out,item);records.append(r)
        calls.extend(dict(**item['case_binding'],row=x) for x in raw_rows(out,item,r,parser,base))
    need(sha(out/'continuous-campaign.json')==info['clock_sha256'],'campaign clock drift')
    summary=read(out/'continuous-campaign.json')
    need(summary['campaign_budget_ns']==7200*10**9 and summary['completed_children']==48,
         'capture continuous budget/count differs')
    check_clock(summary,records,guard)
    need(len(calls)==144,'call matrix')
    return info,calls


def main():
    cli=argparse.ArgumentParser(description=__doc__);sub=cli.add_subparsers(dest='action',required=True)
    b=sub.add_parser('seal-build');b.add_argument('receipts',type=Path)
    q=sub.add_parser('check-build');q.add_argument('record',type=Path)
    c=sub.add_parser('capture');c.add_argument('--output',type=Path,required=True);c.add_argument('--build',type=Path,required=True);c.add_argument('--pass-index',type=int,choices=(1,2),required=True);c.add_argument('--released',action='store_true')
    v=sub.add_parser('check');v.add_argument('record',type=Path)
    a=cli.parse_args()
    old=signal.signal(signal.SIGTERM,lambda *args:(_ for _ in ()).throw(KeyboardInterrupt('causal wrapper terminated')))
    try:
        if a.action=='capture':need(a.released,'root release required')
        if a.action=='seal-build':seal_build(canonical(a.receipts))
        elif a.action=='check-build':check_build(canonical(a.record));print('build check pass')
        elif a.action=='capture':capture(canonical(a.output),canonical(a.build),a.pass_index)
        else:check(canonical(a.record));print('capture check pass: 48 children / 144 calls')
    finally:signal.signal(signal.SIGTERM,old)


if __name__=='__main__':main()
