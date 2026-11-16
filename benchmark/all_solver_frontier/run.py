#!/usr/bin/env python3
"""Sequential eight-arm captures; all declared cases and raw losses are retained."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def host():
    return {"utc_ns":time.time_ns(),"loadavg":list(os.getloadavg()),
            "swap":subprocess.check_output(["sysctl","vm.swapusage"],text=True).strip(),
            "idle_certified":False}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--build',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--cases',type=Path,help='Explicit prewritten JSON list; otherwise discovery protocol')
    ap.add_argument('--campaign',default='discovery1')
    ap.add_argument('--mode',choices=['plain','observed'],default='plain')
    args=ap.parse_args()
    build=json.loads(args.build.read_text())
    assert build['status']=='pass'
    record=build['builds']['native']; binary=Path(record['binary']); build_id=record['binary_sha256']
    assert sha(binary)==build_id
    for rel,h in build['source_sha256'].items():
        assert sha(ROOT/rel)==h, 'build source changed: '+rel
    args.output.mkdir(parents=True,exist_ok=False)
    cases=json.loads(args.cases.read_text()) if args.cases else [
        dict(family=f,n=n,density=d,graph_seed=35000011,solver_seed=350003,reverse=False)
        for f,n,d in itertools.product(['leaf_distance4','leaf_shuffled4'],[65536,131072,262144],[16,24,32])]
    random.Random(351115).shuffle(cases)
    manifest={'campaign':args.campaign,'mode':args.mode,'build_id':build_id,
      'build_receipt':str(args.build.resolve()),'runner_sha256':sha(__file__),
      'cases':cases,'repetitions':8,'warmups':1,'status':'running',
      'host_before':host(),'records':[]}
    def save(): (args.output/'RUN.json').write_text(json.dumps(manifest,indent=2)+'\n')
    save()
    awake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
    try:
        for i,c in enumerate(cases):
            assert sha(binary)==build_id
            stem=f"{i:03d}-{c['family']}-n{c['n']}-d{c['density']}-g{c['graph_seed']}-s{c['solver_seed']}"
            command=[str(binary),'--campaign',args.campaign,'--build-id',build_id,'--mode',args.mode,
                '--repetitions','8','--warmups','1']
            for k in ('family','n','density','graph_seed','solver_seed','reverse'):
                command += ['--'+k.replace('_','-'),str(int(c[k])) if isinstance(c[k],bool) else str(c[k])]
            rec={'case':c,'command':command,'host_before':host(),'raw':stem+'.jsonl','stderr':stem+'.stderr'}
            manifest['records'].append(rec); save()
            print(f"[{i+1}/{len(cases)}] {stem}",flush=True)
            with (args.output/rec['raw']).open('x') as out,(args.output/rec['stderr']).open('x') as err:
                result=subprocess.run(command,cwd=ROOT,stdout=out,stderr=err)
            rec.update(exit_code=result.returncode,host_after=host(),raw_sha256=sha(args.output/rec['raw']))
            save()
            if result.returncode: raise RuntimeError(f"case failed: {stem}; raw output retained")
        manifest['status']='complete'
    except BaseException as e:
        manifest['status']='failed'; manifest['error']=str(e); raise
    finally:
        manifest['host_after']=host(); save()
        awake.terminate(); awake.wait()
if __name__=='__main__': main()
