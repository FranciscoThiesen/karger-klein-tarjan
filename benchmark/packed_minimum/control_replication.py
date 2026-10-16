#!/usr/bin/env python3
"""Predeclared six-order replication of the shuffled endpoint control."""
import argparse
import importlib.util
from pathlib import Path
import signal
import time

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('packed_replication_parent',HERE/'run.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
base=parent.base
read,write,sha,add,require=parent.read,parent.write,parent.sha,parent.add,parent.require
ROOT=parent.ROOT
CASE=dict(family='leaf_shuffled4',n=1048576,graph_seed=19000013,sampling_seed=3001)
ORDERS=(('old_depth','reference','packed'),('reference','packed','old_depth'),
        ('packed','old_depth','reference'),('old_depth','packed','reference'),
        ('packed','reference','old_depth'),('reference','old_depth','packed'))
REPETITIONS=3
CHILD_SECONDS,CAMPAIGN_SECONDS,RSS=300,7200,12*1024**3


def inventory():
    return {str(p):sha(p) for p in (Path(__file__).resolve(),HERE/'CONTROL_REPLICATION_PROTOCOL.md',HERE/'test_control_replication.py')}


def declaration():
    return dict(case=CASE,orders=[list(order) for order in ORDERS],warmups=1,repetitions=REPETITIONS,
                children=18,raw_rows=72,warmup_rows=18,timed_rows=54,
                child_seconds=CHILD_SECONDS,campaign_seconds=CAMPAIGN_SECONDS,rss_bytes=RSS,
                boundary='unchanged tuple conversion + solver + temporary input destruction',
                scope='one repeated input; permutations balance policy positions, not independent graph samples')


def prerequisites(build_path,gates,phase_path,control_path):
    build,bound=parent.check_build(build_path)
    parent.prerequisites(gates,build_path,build,bound,'timing')
    correctness=[read(p)[0] for p in gates if read(p)[0].get('schema')=='kkt_packed_correctness_v1']
    require(len(correctness)==1,'exactly one correctness gate')
    gate=correctness[0]
    require(gate.get('build_record')==str(build_path.resolve()) and gate.get('build_record_sha256')==sha(build_path)
            and gate.get('native_process_may_still_be_running') is False,'correctness exact build/empty lifecycle mismatch')
    # Root releases after the initial phase and control attempts have completed.
    # These are independent retained captures, not extra replication observations.
    for path,mode in ((phase_path,'phase'),(control_path,'control')):
        info,_,proof=parent.load(path)
        require(info['mode']==mode and info['build_record']==str(build_path.resolve())
                and info['build_record_sha256']==sha(build_path),'prior capture uses wrong build or mode')
        for p,h in proof.items():add(bound,p,h)
    for p,h in inventory().items():add(bound,p,h)
    add(bound,base.GOOGLE_CAPTURE,base.GOOGLE_SHA)
    base.recheck(bound)
    return build,bound


def child(out,block,position,policy,build,expected,bound):
    label=f'{block:02d}-{position}-{policy}'
    command=parent.command_for(build,CASE,policy,'reference',REPETITIONS)
    receipt=parent.check_receipt(out/(label+'.json'),command,bound)
    require(receipt['rss_limit_bytes']==RSS and receipt['deadline_seconds']<=CHILD_SECONDS,'replication resource declaration')
    values=parent.raw_rows(out/(label+'.stdout'),CASE,'reference',REPETITIONS,expected,bound)
    add(bound,out/(label+'.stderr'),receipt['stderr_sha256'])
    require(sha(out/(label+'.stdout'))==receipt['stdout_sha256'],'raw/receipt hash mismatch')
    return dict(block=block,position=position,policy=policy,label=label,rows=len(values),
                stdout=str(out/(label+'.stdout')),receipt=str(out/(label+'.json'))),values,receipt


def capture(out,build_path,gates,phase_path,control_path):
    out.mkdir(parents=True,exist_ok=False)
    build,bound=prerequisites(build_path,gates,phase_path,control_path)
    expected=base.historical_inputs()[parent.identity(CASE)]
    write(out/'declaration.json',declaration());add(bound,out/'declaration.json')
    started=time.monotonic_ns();captures=[]
    result=dict(schema='kkt_packed_control_replication_v1',validation='running',build_record=str(build_path),
                build_record_sha256=sha(build_path),gates=[str(p) for p in gates],phase_capture=str(phase_path),
                original_control_capture=str(control_path),declaration=declaration(),source_sha256=inventory(),
                started_monotonic_ns=started,captures=captures)
    try:
        for block,order in enumerate(ORDERS):
            for position,policy in enumerate(order):
                base.recheck(bound);remaining=CAMPAIGN_SECONDS-(time.monotonic_ns()-started)/1e9
                require(remaining>0,'replication campaign deadline')
                label=f'{block:02d}-{position}-{policy}'
                base.run_owned(parent.command_for(build,CASE,policy,'reference',REPETITIONS),out,label,
                               timeout=min(CHILD_SECONDS,remaining),rss_cap=RSS)
                item,_,_=child(out,block,position,policy,build,expected,bound);captures.append(item)
                write(out/'progress.json',dict(validation='in_progress',completed=len(captures),total=18))
                print(f'Control replication: {len(captures)}/18',flush=True)
        require(len(captures)==18 and time.monotonic_ns()-started<=CAMPAIGN_SECONDS*1e9,'incomplete/late replication')
        base.recheck(bound);result['validation']='pass'
    except BaseException as error:
        result.update(validation='failed',error=repr(error));raise
    finally:
        result.update(finished_monotonic_ns=time.monotonic_ns(),bound_sha256=bound,
                      native_process_may_still_be_running=base._launch_blocked)
        write(out/'capture.json',result)


def load(path):
    path=Path(path).resolve();info,digest=read(path)
    require(info['schema']=='kkt_packed_control_replication_v1' and info['validation']=='pass'
            and info['native_process_may_still_be_running'] is False and 'error' not in info,'failed/incomplete replication')
    build_path=Path(info['build_record'])
    require(sha(build_path)==info['build_record_sha256'],'replication build drift')
    build,bound=prerequisites(build_path,[Path(p) for p in info['gates']],Path(info['phase_capture']),Path(info['original_control_capture']))
    require(info['source_sha256']==inventory(),'replication recipe drift')
    actual,dh=read(path.parent/'declaration.json');add(bound,path.parent/'declaration.json',dh)
    require(parent.exact(actual,declaration()) and parent.exact(info['declaration'],actual),'replication declaration drift')
    begin,end=info['started_monotonic_ns'],info['finished_monotonic_ns']
    require(base.uint(begin) and base.uint(end) and 0<=end-begin<=CAMPAIGN_SECONDS*1e9,'campaign interval')
    expected=base.historical_inputs()[parent.identity(CASE)]
    matrix=[(b,pos,p) for b,order in enumerate(ORDERS) for pos,p in enumerate(order)]
    require(len(info['captures'])==len(matrix)==18,'missing/extra replication children')
    rows=[];previous=begin
    for (block,position,policy),stored in zip(matrix,info['captures']):
        item,values,receipt=child(path.parent,block,position,policy,build,expected,bound)
        require(parent.exact(item,stored),'replication metadata/order mismatch')
        require(previous<=receipt['started_monotonic_ns']<=receipt['finished_monotonic_ns']<=end,'overlapping/outside child')
        previous=receipt['finished_monotonic_ns']
        rows.extend(dict(row,block=block,position=position,policy=policy) for row in values)
    require(len(rows)==72 and set(bound)<=set(info['bound_sha256']),'replication omitted rows/proof')
    for p,h in info['bound_sha256'].items():add(bound,p,h)
    add(bound,path,digest);base.recheck(bound)
    return info,rows,bound


def main():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='operation',required=True)
    c=sub.add_parser('capture');c.add_argument('output',type=Path);c.add_argument('--build',type=Path,required=True)
    c.add_argument('--gate',type=Path,action='append',required=True);c.add_argument('--phase',type=Path,required=True)
    c.add_argument('--original-control',type=Path,required=True)
    r=sub.add_parser('check');r.add_argument('capture',type=Path)
    args=parser.parse_args();old=signal.getsignal(signal.SIGTERM)
    def stopped(signum,frame):raise KeyboardInterrupt('control replication stopped')
    signal.signal(signal.SIGTERM,stopped)
    try:
        if args.operation=='capture':capture(args.output.resolve(),args.build.resolve(),[p.resolve() for p in args.gate],args.phase.resolve(),args.original_control.resolve())
        else:
            info,rows,_=load(args.capture.resolve());print(f'PASS {len(info["captures"])} children / {len(rows)} raw rows')
    finally:signal.signal(signal.SIGTERM,old)


if __name__=='__main__':main()
