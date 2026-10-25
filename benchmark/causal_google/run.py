#!/usr/bin/env python3
"""Twelve actual Google Benchmark curves, with one continuous owned campaign."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREFIX=Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
FILES=('run.py','native.py','PINS.json','INPUTS.json','COMMANDS.json','README.md','ORIGINS.json')
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
SEEDS=(19000013,19000043)
SOURCES=['boruvka/boruvka.cpp','kruskal/kruskal.cpp','prim/prim.cpp','lca/lca.cpp','union_find/union_find.cpp','graph_utils/graph_utils.cpp','verifier/verifier_v2.cpp','kkt/kkt.cpp']
RSS=12*1024**3
TAG='kkt-causal-google-2026-10-24-order-v1'
DEFAULT_OUTPUT=ROOT/'benchmark/results/causal-google-2026-10-24/capture01'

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

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result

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

def runtime():
    return (module(ROOT/'benchmark/scaling_investigation/run.py', 'google_direct_owner'),
            module(ROOT/'benchmark/continuous_clock_guard/continuous_guard.py', 'google_continuous_guard'),
            module(HERE/'native.py', 'google_native_parser'))


def inventory(): return {str(HERE/n): sha(HERE/n) for n in FILES}


def frozen():
    pins = read(HERE/'PINS.json'); bound = dict(pins['sha256'], **inventory()); recheck(bound)
    build_path = canonical(pins['build']); b = read(build_path)
    need(sha(build_path)==pins['build_sha256'] and b['schema']=='kkt_prefix_google_build_v1'
         and b['validation']=='pass', 'original Google build differs')
    v = b['variants']['prefix']; binary = canonical(v['binary'])
    need(str(binary)==pins['binary'] and sha(binary)==v['sha256']==pins['binary_sha256'], 'binary substitution')
    need(v['profile']['description']=='Mach-O 64-bit executable arm64'
         and v['profile']['stack_bytes']==536870912, 'historical native profile differs')
    parent_path = canonical(b['candidate_build']); parent = read(parent_path)
    need(sha(parent_path)==b['candidate_build_sha256'] and parent['validation']=='pass', 'parent proof differs')
    recheck(parent['source_sha256']); recheck(v['objects'])
    objects = [str(parent_path.parent/'prefix-reference'/(Path(s).stem+'.o')) for s in SOURCES]
    need(len(v['objects'])==8 and set(v['objects'])==set(objects), 'eight selected production objects')
    need(all(parent['variants']['prefix-reference']['objects'][str(Path(p).relative_to(parent_path.parent))]==h
             for p,h in v['objects'].items()), 'parent object identity')
    main = build_path.parent/'current_complexity.o'
    need(sha(main)==b['main_object_sha256'], 'Google main object differs')
    need(len(b['commands'])==3 and b['commands'][0][-4:]==['-c',str(PREFIX/'benchmark/current_complexity/current_complexity.cpp'),'-o',str(main)], 'main recipe shape')
    link = b['commands'][2]
    need([x for x in link if x.endswith('.o')]==objects+[str(main)]
         and pins['library'] in link and link[-2:]==['-o',str(binary)]
         and not any('NDEBUG' in x for x in b['commands'][0]+link), 'selected link recipe changed')
    need(sha(pins['library'])==pins['library_sha256'], 'library differs')
    for label,cmd in (('compile-main',b['commands'][0]),('link-prefix',link)):
        r=read(build_path.parent/(label+'.json'))
        need(r['command']==cmd and r['cwd']==str(PREFIX) and r['validation']=='pass'
             and type(r['exit_code']) is int and r['exit_code']==0 and r['group_empty'] is True
             and r['native_process_may_still_be_running'] is False, 'historical compile/link failed')
        for suffix in ('stdout','stderr'):
            need(sha(build_path.parent/(label+'.'+suffix))==r[suffix+'_sha256'], 'historical stream drift')
    release=read(b['release_record'])
    need(sha(b['release_record'])==b['release_sha256'] and release['release'] is True
         and release['candidate_build_sha256']==b['candidate_build_sha256'], 'historical release differs')
    smoke=read(pins['schema_smoke'])
    need(smoke['schema']=='current_complexity_schema_smoke_v1' and smoke['validation']=='pass'
         and smoke['google_benchmark_commit']=='73d4d5e8d6d449fc8663765a42aa8aeeee844489'
         and smoke['native_execution'] is True and smoke['owned_groups_verified_empty'] is True
         and smoke['library_sha256']==pins['library_sha256'], 'historical library smoke differs')
    ledger=read(HERE/'INPUTS.json'); old=read(ledger['origin'])
    need(sha(ledger['origin'])==ledger['origin_sha256'] and old['validation']=='pass'
         and old['build_record_sha256']==pins['build_sha256'], 'historical input proof differs')
    expected={}
    for curve in old['captures']:
        for c in curve['certificates']:
            item={k:c[k] for k in ('family','n','m','graph_seed','sampling_seed','input_fingerprint','topology_fingerprint')}
            key=(c['family'],c['n'],c['graph_seed'])
            need(c['validation']=='pass' and (key not in expected or expected[key]==item), 'input ledger conflict')
            expected[key]=item
    need(len(expected)==66 and ledger['cases']==[expected[k] for k in sorted(expected)], '66 input identities')
    return bound,expected,smoke


def schedule():
    rank=lambda x: hashlib.sha256((TAG+'|'+x[0]+'|'+str(x[1])).encode()).hexdigest()
    curves=sorted([(f,g) for f in FAMILIES for g in SEEDS], key=lambda x:(rank(x),x))
    # Mirror family/seed launch position while reversing each curve's size order.
    return [dict(family=f,algorithm='kkt',graph_seed=g,sampling_seed=3001,size_order=o)
            for o,order in (('ascending',curves),('descending',curves[::-1])) for f,g in order]


def commands(out):
    binary=read(HERE/'PINS.json')['binary']
    return [dict(label=f'curve-{i:02d}',
                 argv=['/usr/bin/arch','-arm64',binary,s['family'],'kkt',str(s['graph_seed']),'3001',s['size_order'],
                       str(out/f'{i:02d}.csv'),str(out/f'{i:02d}.benchmark.json')],
                 timeout=300,rss_cap=RSS,spec=s) for i,s in enumerate(schedule())]


def curve(out,index,item,parser,expected,smoke):
    raw=out/f'{index:02d}.csv'; document=out/f'{index:02d}.benchmark.json'; log=out/(item['label']+'.stderr')
    rows,flags=parser.validate_native(raw.read_text(),log.read_text(),item['spec'])
    need(smoke['schema_contract']==parser.library.SCHEMA_CONTRACT, 'library schema contract changed')
    library=parser.library.validate_curve_library(parser.library.parse_json(document.read_text()),item['spec'],rows)
    for row in rows:
        expect=expected[(row['family'],row['n'],row['graph_seed'])]
        need(all(row[k]==v for k,v in expect.items()), 'input fingerprint/geometry differs')
    return dict(index=index,spec=item['spec'],raw_csv=str(raw),raw_sha256=sha(raw),
                benchmark_json=str(document),benchmark_sha256=sha(document),
                certificates=33,rows=99,clock_flags=flags,rows_removed=0,
                library_selection=library['selection']),rows


def capture(out,released):
    need(released,'root release required')
    bound,expected,smoke=frozen(); base,guard,parser=runtime()
    need(read(HERE/'COMMANDS.json')['commands']==commands(DEFAULT_OUTPUT), 'declared schedule drift')
    items=commands(out); clock=guard.ClockGuard(7200); records=[]; curves=[]; hosts=[]; error=None
    out.mkdir(parents=True,exist_ok=False)
    try:
        clock.observe('campaign_start');clock.require_ready()
        for index,item in enumerate(items):
            recheck(bound);before=host()
            r=guard.run_owned(base,item['argv'],out,item['label'],clock,300,RSS)
            records.append(receipt(out,item));hosts.append(dict(index=index,before=before,after=host()))
            record,_=curve(out,index,item,parser,expected,smoke);curves.append(record)
            recheck(bound);clock.observe(item['label']+':validated');clock.require_ready()
            print(f'completed {index+1}/12 {item["label"]}',flush=True)
    except BaseException as e:
        error=e;clock.aborted=True
    finally:
        clock.observe('campaign_before_publication')
        try:clock.require_ready()
        except BaseException as e:
            if error is None:error=e
        summary=clock.summary();summary.update(validation='pass' if error is None else 'failed',
                  completed_children=len(records),validated_curves=len(curves),host=hosts)
        if error is not None:summary['error']=repr(error)
        write(out/'continuous-campaign.json',summary)
    if error is not None:raise error
    record=dict(schema='kkt_causal_google_capture_v1',validation='pass',policy='selected_prefix',
                schedule_tag=TAG,commands=items,source_sha256=inventory(),bound_sha256=bound,
                children=12,rows=1188,warmup_rows=396,timed_rows=792,certificates=396,
                library_reports=816,library_observations=396,rows_removed=0,rows_adjusted=0,
                curves=curves,clock_sha256=sha(out/'continuous-campaign.json'),
                receipt_sha256={c['label']:sha(out/(c['label']+'.json')) for c in items},
                native_process_may_still_be_running=False)
    write(out/'capture.pending.json',record);check(out/'capture.pending.json');write(out/'capture.json',record)


def check(path):
    info=read(path);out=path.parent;bound,expected,smoke=frozen()
    need(info['schema']=='kkt_causal_google_capture_v1' and info['validation']=='pass'
         and info['policy']=='selected_prefix' and info['native_process_may_still_be_running'] is False, 'capture incomplete')
    need(info['source_sha256']==inventory() and info['bound_sha256']==bound
         and info['schedule_tag']==TAG and info['commands']==commands(out), 'capture source/recipe differs')
    for k,v in dict(children=12,rows=1188,warmup_rows=396,timed_rows=792,certificates=396,
                    library_reports=816,library_observations=396,rows_removed=0,rows_adjusted=0).items():
        need(type(info[k]) is int and info[k]==v,'capture declaration: '+k)
    _,guard,parser=runtime();records=[];curves=[];all_rows=[]
    for i,item in enumerate(commands(out)):
        need(sha(out/(item['label']+'.json'))==info['receipt_sha256'][item['label']],'receipt drift')
        records.append(receipt(out,item));record,rows=curve(out,i,item,parser,expected,smoke)
        curves.append(record);all_rows.extend(rows)
    need(curves==info['curves'] and len(all_rows)==1188,'curve evidence differs')
    need(sha(out/'continuous-campaign.json')==info['clock_sha256'],'clock summary changed')
    summary=read(out/'continuous-campaign.json')
    need(summary['campaign_budget_ns']==7200*10**9 and summary['completed_children']==12
         and summary['validated_curves']==12 and len(summary['host'])==12,'continuous declaration')
    check_clock(summary,records,guard);recheck(bound)
    return info,all_rows


def main():
    cli=argparse.ArgumentParser(description=__doc__);sub=cli.add_subparsers(dest='action',required=True)
    sub.add_parser('check-inputs')
    c=sub.add_parser('capture');c.add_argument('--output',type=Path,required=True);c.add_argument('--released',action='store_true')
    q=sub.add_parser('check');q.add_argument('record',type=Path)
    a=cli.parse_args();old=signal.signal(signal.SIGTERM,lambda *args:(_ for _ in ()).throw(KeyboardInterrupt('Google wrapper terminated')))
    try:
        if a.action=='check-inputs':frozen();print('existing prefix Google build/source/object checks pass')
        elif a.action=='capture':capture(canonical(a.output),a.released)
        else:check(canonical(a.record));print('capture check pass: 12 curves / 1188 native calls / 816 library rows')
    finally:signal.signal(signal.SIGTERM,old)


if __name__=='__main__':main()
