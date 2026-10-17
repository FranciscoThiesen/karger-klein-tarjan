#!/usr/bin/env python3
"""Separate 66-graph work proof; never changes the frozen prefix native runner."""
import argparse
import importlib.util
from pathlib import Path
import re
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
        result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
        return result
    finally:
        sys.path[:] = previous


candidate = module(HERE/'run.py', 'prefix_google_native')
base, contract = candidate.base, candidate.contract
require, sha, read, write, add = base.require, base.sha, candidate.read, base.write, candidate.add
POLICIES = ('reference', 'prefix')
SIZES = tuple(2**k for k in range(10,21))
CHILD_SECONDS, CAMPAIGN_SECONDS, RSS = 300, 7200, 12*1024**3
GATE_NAMES = ('correctness','smoke','work','timing','phase','control')


def inventory():
    return {str(p.resolve()):sha(p) for p in (Path(__file__),HERE/'test_full_work.py',HERE/'FULL_WORK_PROTOCOL.md')}


def check_release(path, build_path, record, bound):
    """Replay existing gates behind the root-authored experimental decision."""
    path=Path(path).resolve(); build_path=Path(build_path).resolve()
    value,digest=read(path)
    require(value.get('schema')=='kkt_prefix_google_root_release_v1' and value.get('release') is True
            and 'error' not in value and type(value.get('reason')) is str and value['reason'].strip(),
            'missing root experimental release')
    require(value.get('candidate_build')==str(build_path) and value.get('candidate_build_sha256')==sha(build_path)
            and value.get('parent_revision')==candidate.REVISION and value.get('policies')==list(POLICIES)
            and value.get('assertions')=='enabled', 'release names another build or configuration')
    require(type(value.get('candidate_revision')) is str
            and re.fullmatch(r'[0-9a-f]{40}',value['candidate_revision']) is not None,
            'release needs the root-recorded candidate revision')
    require(value.get('source_sha256')==record['source_sha256'],'release source identity differs')
    gates=value.get('gates'); declared=value.get('bound_sha256')
    require(type(gates) is dict and set(gates)==set(GATE_NAMES) and type(declared) is dict,
            'incomplete release gates')
    require(declared.get(str(build_path))==sha(build_path),'release omits native build hash')
    paths={}
    for name in GATE_NAMES:
        require(type(gates[name]) is str and str(Path(gates[name]).resolve())==gates[name],
                'noncanonical release gate path')
        p=Path(gates[name]); require(declared.get(str(p))==sha(p),'release gate hash differs')
        paths[name]=p
    require(len(set(paths.values()))==6,'release gate alias')
    candidate.prerequisites([paths[n] for n in ('correctness','smoke','work')],build_path,record,bound,'timing')
    for name in ('smoke','work','timing','phase','control'):
        info,_,proof=candidate.load(paths[name])
        require(info['mode']==name and info['build_record']==str(build_path)
                and info['build_record_sha256']==sha(build_path),'release capture/build/mode differs')
        for p,h in proof.items(): add(bound,p,h)
    for p,h in declared.items(): add(bound,p,h)
    add(bound,path,digest); base.recheck(bound)
    return value


def cases():
    return candidate.cases_for(SIZES)


def declaration():
    return dict(cases=cases(),policies=list(POLICIES),instrumentation='work',warmups=1,repetitions=1,
                child_seconds=CHILD_SECONDS,campaign_seconds=CAMPAIGN_SECONDS,rss_bytes=RSS,
                children=132,rows=264,unique_graphs=66,sampling_seed=3001,
                order='G1 ascending, G2 descending; policy order alternates by case',
                timing_usable=False,rows_removed=0,rows_adjusted=0)


def summary(case, values):
    require(set(values)==set(POLICIES) and all(len(v)==2 for v in values.values()),'full-work policy/call matrix')
    witnesses=[contract.compare(a['work'],b['work']) for a,b in zip(values['reference'],values['prefix'])]
    require(witnesses[0]==witnesses[1],'work differs between repetitions')
    a=values['reference'][0]; w=a['work']; bound=(case['n']-1).bit_length()+2*w['path_max_height']
    return dict(case=case,lca_vertices=witnesses[0],extra_initialized_slots=3*witnesses[0],
                extra_lca_block_scan_visits=2*witnesses[0],lca_calls=w['lca_calls'],
                sufficient_word_label_bound=bound,
                word_path_guaranteed=w['lca_calls']>0 and bound<=64)


def identities(rows):
    result={}
    for row in rows:
        key=candidate.identity(row); value=tuple(row[k] for k in ('m','input_fingerprint','topology_fingerprint'))
        require(key not in result or result[key]==value,'full-work input identity disagrees')
        result[key]=value
    require(set(result)=={candidate.identity(c) for c in cases()},'incomplete 66-graph identity matrix')
    return result


def child(out,index,case,policy,record,expected,bound):
    label=f'{index:03d}-{policy}'; command=candidate.command_for(record,case,policy,'work',1)
    receipt=candidate.check_receipt(out/(label+'.json'),command,bound)
    require(type(receipt['deadline_seconds']) in (int,float) and 0<receipt['deadline_seconds']<=CHILD_SECONDS
            and type(receipt['rss_limit_bytes']) is int and receipt['rss_limit_bytes']==RSS,
            'full-work child resource ceiling differs')
    env=receipt.get('environment_policy',{}).get('required_empty')
    require(type(env) is dict and set(base.EMPTY_ENVIRONMENT)<=set(env)
            and all(k in base.EMPTY_ENVIRONMENT or k.startswith('DYLD_') for k in env)
            and all(v in ('',None) for v in env.values()),'incomplete or dirty native environment proof')
    raw=out/(label+'.stdout'); values=candidate.raw_rows(raw,case,'work',1,expected[candidate.identity(case)],bound)
    require(sha(raw)==receipt['stdout_sha256'],'raw/receipt mismatch')
    add(bound,out/(label+'.stderr'),receipt['stderr_sha256'])
    return dict(case=case,policy=policy,variant=policy+'-work',label=label,rows=2,
                stdout=str(raw),receipt=str(out/(label+'.json'))),values,receipt


def capture(out, build_path, release):
    out=Path(out).resolve(); build_path=Path(build_path).resolve(); release=Path(release).resolve()
    out.mkdir(parents=True,exist_ok=False)
    record,bound=candidate.check_build(build_path); check_release(release,build_path,record,bound)
    sources=inventory()
    for p,h in sources.items(): add(bound,p,h)
    expected=base.historical_inputs(); add(bound,base.GOOGLE_CAPTURE,base.GOOGLE_SHA)
    write(out/'declaration.json',declaration()); add(bound,out/'declaration.json')
    started=time.monotonic_ns(); captures=[]; summaries=[]; all_rows=[]; previous=started
    info=dict(schema='kkt_prefix_full_work_v1',validation='running',build_record=str(build_path),
              build_record_sha256=sha(build_path),release_record=str(release),release_sha256=sha(release),
              source_sha256=sources,declaration=declaration(),started_monotonic_ns=started,captures=captures)
    try:
        for index,case in enumerate(cases()):
            values_by_policy={}
            for policy in candidate.policy_order(POLICIES,index):
                base.recheck(bound); remaining=CAMPAIGN_SECONDS-(time.monotonic_ns()-started)/1e9
                require(remaining>0,'full-work campaign deadline')
                label=f'{index:03d}-{policy}'; command=candidate.command_for(record,case,policy,'work',1)
                base.run_owned(command,out,label,timeout=min(CHILD_SECONDS,remaining),rss_cap=RSS)
                item,values,receipt=child(out,index,case,policy,record,expected,bound)
                require(previous<=receipt['started_monotonic_ns']<=receipt['finished_monotonic_ns']<=time.monotonic_ns(),
                        'overlapping/out-of-order full-work child')
                previous=receipt['finished_monotonic_ns']; captures.append(item)
                values_by_policy[policy]=values; all_rows.extend(values)
                write(out/'progress.json',dict(validation='in_progress',completed=len(captures),total=132))
                print(f'Full work: {len(captures)}/132',flush=True)
            summaries.append(summary(case,values_by_policy))
        require(any(x['lca_vertices']>0 for x in summaries),'no positive prefix work witness')
        require(len(captures)==132 and len(all_rows)==264,'full-work matrix incomplete'); identities(all_rows)
        base.recheck(bound); require(base._launch_blocked is False,'native launch state is blocked')
        info['validation']='pass'
    except BaseException as error:
        info.update(validation='failed',error=repr(error)); raise
    finally:
        finished=time.monotonic_ns(); late=finished-started>CAMPAIGN_SECONDS*1e9
        if late and info['validation']=='pass': info.update(validation='failed',error='full-work campaign deadline')
        info.update(finished_monotonic_ns=finished,duration_s=(finished-started)/1e9,bound_sha256=bound,
                    native_process_may_still_be_running=base._launch_blocked,work_summary=summaries)
        write(out/'capture.json',info)
        if late: raise RuntimeError('full-work campaign deadline')


def load(path):
    path=Path(path).resolve(); info,digest=read(path)
    require(info['schema']=='kkt_prefix_full_work_v1' and info['validation']=='pass' and 'error' not in info
            and info['native_process_may_still_be_running'] is False,'incomplete full-work capture')
    build_path=Path(info['build_record']); record,bound=candidate.check_build(build_path)
    require(str(build_path.resolve())==info['build_record'] and sha(build_path)==info['build_record_sha256'],'full-work build drift')
    require(sha(info['release_record'])==info['release_sha256'],'full-work release drift')
    check_release(Path(info['release_record']),build_path,record,bound)
    require(info['source_sha256']==inventory(),'full-work source drift')
    for p,h in info['source_sha256'].items(): add(bound,p,h)
    declared,dh=read(path.parent/'declaration.json'); add(bound,path.parent/'declaration.json',dh)
    require(candidate.exact(declared,declaration()) and candidate.exact(info['declaration'],declared),'full-work declaration drift')
    start,end=info['started_monotonic_ns'],info['finished_monotonic_ns']
    require(base.uint(start) and base.uint(end) and 0<=end-start<=CAMPAIGN_SECONDS*1e9
            and type(info['duration_s']) in (int,float) and info['duration_s']==(end-start)/1e9,'full-work campaign interval')
    expected=base.historical_inputs(); add(bound,base.GOOGLE_CAPTURE,base.GOOGLE_SHA)
    matrix=[(i,c,p) for i,c in enumerate(cases()) for p in candidate.policy_order(POLICIES,i)]
    require(len(matrix)==len(info['captures'])==132,'incomplete full-work matrix')
    rows=[]; grouped={}; previous=start
    for (index,case,policy),stored in zip(matrix,info['captures']):
        item,values,receipt=child(path.parent,index,case,policy,record,expected,bound)
        require(candidate.exact(stored,item),'full-work child metadata/order drift')
        require(previous<=receipt['started_monotonic_ns']<=receipt['finished_monotonic_ns']<=end,
                'overlapping/outside full-work children'); previous=receipt['finished_monotonic_ns']
        grouped.setdefault(index,{})[policy]=values
        rows.extend(dict(r,policy=policy,variant=policy+'-work',case_index=index) for r in values)
    summaries=[summary(case,grouped[i]) for i,case in enumerate(cases())]
    require(candidate.exact(summaries,info['work_summary']) and any(s['lca_vertices']>0 for s in summaries),'work summary differs')
    identities(rows); require(set(bound)<=set(info['bound_sha256']),'full-work omitted required proof')
    for p,h in info['bound_sha256'].items(): add(bound,p,h)
    add(bound,path,digest); base.recheck(bound)
    return info,rows,bound


def main():
    parser=argparse.ArgumentParser(); sub=parser.add_subparsers(dest='action',required=True)
    cap=sub.add_parser('capture'); cap.add_argument('output',type=Path); cap.add_argument('--build',required=True,type=Path)
    cap.add_argument('--release',required=True,type=Path); cap.add_argument('--released',action='store_true')
    check=sub.add_parser('check'); check.add_argument('capture',type=Path)
    args=parser.parse_args(); prior=signal.getsignal(signal.SIGTERM)
    def stopped(signum,frame): raise KeyboardInterrupt('full-work controller received SIGTERM')
    signal.signal(signal.SIGTERM,stopped)
    try:
        if args.action=='check':
            _,rows,_=load(args.capture); print(f'PASS 66 graphs / {len(rows)} raw work rows')
        else:
            require(args.released,'explicit root experimental release required')
            capture(args.output,args.build,args.release)
    finally: signal.signal(signal.SIGTERM,prior)


if __name__=='__main__': main()
