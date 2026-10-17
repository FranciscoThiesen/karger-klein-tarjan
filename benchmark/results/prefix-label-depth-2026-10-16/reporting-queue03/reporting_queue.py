#!/usr/bin/env python3
"""Root's serial reporting queue; no solver/compiler launches. Run after capture."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
PREFIX = ROOT/'benchmark/results/prefix-label-depth-2026-10-16'
WORKING = ROOT/'benchmark/results/prefix-working-set-2026-10-16'
PYTHON = sys.executable
PLOT_PYTHON = '/Users/random_person/.venvs/py314/bin/python'
CAPTURE = PREFIX/'google01/capture.json'
ANALYSIS = PREFIX/'google-analysis01/analysis.json'
ADJACENT = PREFIX/'google-adjacent01/analysis.json'

def command(script, *args, plot=False):
    return [PLOT_PYTHON if plot else PYTHON, '-B', str(ROOT/script), *map(str,args)]

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def main():
    cli=argparse.ArgumentParser(); cli.add_argument('--released',action='store_true'); cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args()
    if not args.released: raise RuntimeError('Root release after native timing is required')
    info=json.loads(CAPTURE.read_text())
    if info.get('validation')!='pass': raise RuntimeError('Completed successful Google capture required')
    out=args.output.resolve(); out.mkdir(parents=True,exist_ok=False)
    shutil.copy2(__file__,out/'reporting_queue.py')
    steps=[
      ('google-check',command('benchmark/prefix_label_depth/google.py','check',CAPTURE)),
      ('google-analysis',command('benchmark/prefix_label_depth/analyze_google.py','--capture',CAPTURE,'--output',ANALYSIS.parent)),
      ('google-adjacent',command('benchmark/prefix_label_depth/adjacent_growth.py','--analysis',ANALYSIS,'--output',ADJACENT.parent)),
      ('google-arithmetic',command('benchmark/prefix_label_depth/review_google_arithmetic.py','--capture',CAPTURE,'--analysis',ANALYSIS,'--adjacent',ADJACENT,'--output',PREFIX/'google-arithmetic01')),
      ('google-figures',command('benchmark/prefix_label_depth/plot_google.py','--capture',CAPTURE,'--analysis',ANALYSIS,'--adjacent',ADJACENT,'--output',PREFIX/'google-figures01',plot=True)),
      ('work-vs-time-figure',command('benchmark/prefix_label_depth/plot_work_vs_time.py','--google-capture',CAPTURE,'--google-analysis',ANALYSIS,'--google-adjacent',ADJACENT,'--work-manifest',PREFIX/'full-work-scaling01/manifest.json','--output',PREFIX/'work-vs-time01',plot=True)),
      ('working-set-arithmetic-tests',[PYTHON,'-B','-m','unittest','discover','-s','benchmark/prefix_working_set','-p','test_analyze.py','-v']),
      ('working-set-plot-tests',[PYTHON,'-B','-m','unittest','discover','-s','benchmark/prefix_working_set','-p','test_plot_results.py','-v']),
      ('working-set-analysis',command('benchmark/prefix_working_set/analyze.py','--capture',WORKING/'capture01/capture.json','--output',WORKING/'analysis01')),
      ('working-set-figures',command('benchmark/prefix_working_set/plot_results.py','--analysis',WORKING/'analysis01/analysis.json','--output',WORKING/'figures01',plot=True)),
    ]
    steps=steps[6:]  # Prior queue completed Google analysis/figures; keep failed work-vs-time attempt.
    status={'schema':'kkt_root_reporting_queue_v1','validation':'running','started_utc':utc(),'cwd':str(ROOT),'steps':[],'visual_qa':'pending'}
    record_path=out/'queue.json'
    def save(): record_path.write_text(json.dumps(status,indent=2)+'\n')
    save()
    try:
      for name,argv in steps:
        print('Starting reporting:',name,flush=True)
        record={'name':name,'argv':argv,'started_utc':utc(),'status':'running'}; status['steps'].append(record); save()
        start=time.monotonic()
        with (out/(name+'.stdout')).open('xb') as stdout, (out/(name+'.stderr')).open('xb') as stderr:
          completed=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr,timeout=1800,check=False)
        record.update(exit_code=completed.returncode,seconds=time.monotonic()-start,finished_utc=utc(),status='pass' if completed.returncode==0 else 'failed')
        record['logs_sha256']={suffix:hashlib.sha256((out/(name+'.'+suffix)).read_bytes()).hexdigest() for suffix in ('stdout','stderr')}; save()
        if completed.returncode: raise RuntimeError(name+' failed; retained output is in '+str(out))
        print('Completed reporting:',name,flush=True)
      status['validation']='pass'
    except BaseException as error:
      status.update(validation='failed',error=repr(error)); raise
    finally:
      status['finished_utc']=utc(); save()

if __name__=='__main__': main()
