#!/usr/bin/env python3
"""Flat, root-owned byte-exact archive. No experiment imports or native commands."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds')
TMP=Path('/private/tmp');HERE=Path(__file__).resolve().parent
RESULT=ROOT/'benchmark/results/fused-boruvka-rusage-2026-10-17'
PACKAGE=ROOT/'benchmark/fused_boruvka_rusage'
ATTEMPT=ROOT/'.build/fused-boruvka-rounds/attempt01'
DEST_REPORT=ROOT/'docs/fused-boruvka-rounds/RESULTS.md'
MAGIC={bytes.fromhex(x) for x in ('cffaedfe','feedfacf','cefaedfe','feedface','cafebabe','bebafeca','cafebabf','bfbafeca','7f454c46')}
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def check(p,status='pass'):
    r=read(p);need(r.get('validation')==status and 'error' not in r,'incomplete record: '+str(p));return r

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--released',action='store_true');args=cli.parse_args();need(args.released,'root owns archive release')
    bindings=read(HERE/'RESULT_BINDINGS.json');final=read(HERE/'ARCHIVE_BINDINGS.json')
    need(bindings['status']=='bound_completed_results','pending completed results')
    need(all(type(v)is str and len(v)==64 for k,v in final.items() if k!='schema'),'pending final report bindings')
    for value in bindings['records'].values():need(type(value['sha256'])is str and sha(value['path'])==value['sha256'],'result binding')
    for p,h in bindings['host_sha256'].items():need(type(h)is str and sha(p)==h,'host binding')
    for value in bindings['records02'].values():need(type(value['sha256'])is str and sha(value['path'])==value['sha256'],'replicate result binding')
    for p,h in bindings['host_sha25602'].items():need(type(h)is str and sha(p)==h,'replicate host binding')
    for value in bindings['diagnostic_figure'].values():need(type(value['sha256'])is str and sha(value['path'])==value['sha256'],'diagnostic figure binding')
    for p,h in bindings['thermal_sha256'].items():need(sha(p)==h,'thermal evidence binding')
    cap=check(TMP/'kkt-fused-boruvka-rusage-capture01/capture.json');build=check(TMP/'kkt-fused-boruvka-rusage-build01/build.json')
    need(cap['schema']=='kkt_fused_boruvka_rusage_capture_v1' and len(cap['captures'])==48 and cap['owned_groups_empty'] is True and cap['native_process_may_still_be_running'] is False,'capture matrix/ownership')
    need(build['schema']=='kkt_fused_boruvka_rusage_build_v1' and len(build['commands'])==6 and cap['build_record_sha256']==sha(TMP/'kkt-fused-boruvka-rusage-build01/build.json'),'paired build join')
    analysis_path=TMP/'kkt-fused-boruvka-rusage-analysis01/analysis.json';analysis=check(analysis_path)
    need(analysis['schema']=='kkt_fused_boruvka_rusage_arithmetic_v1' and analysis['table_rows']==dict(calls=144,cases=48,pairs=24,adjacent=36,endpoints=24),'analysis matrix')
    for n,h in analysis['output_sha256'].items():need(sha(analysis_path.parent/n)==h,'analysis export')
    audit=check(TMP/'kkt-fused-boruvka-rusage-result-audit01/AUDIT.json')
    need(audit['cells_checked']==27000 and audit['calls_retained']==144,'independent arithmetic matrix')
    for suffix in ('capture01/capture.json','analysis01/analysis.json'):
        p=TMP/('kkt-fused-boruvka-rusage-'+suffix);need(audit['input_sha256'][str(p)]==sha(p),'audit input join')
    for n,v in audit['tables'].items():need(v['sha256']==analysis['output_sha256'][n+'.csv'],'independent CSV join')
    fig=TMP/'kkt-fused-boruvka-rusage-figures01';render=check(fig/'render.json','rendered_pending_visual_review');qa=check(bindings['records']['visual_review']['path'])
    need(render['cases']==24 and render['plotted_values']==72 and render['input_sha256'][str(analysis_path)]==sha(analysis_path),'figure/analysis matrix')
    need(qa['render_sha256']==sha(fig/'render.json') and qa['image_sha256']==sha(fig/'paired-counter-cost.png'),'root visual QA join')
    for n,h in render['output_sha256'].items():need(sha(fig/n)==h,'figure output drift')
    second=bindings['records02'];cap2=check(second['capture']['path']);info2=check(second['analysis']['path']);audit2=check(second['audit']['path']);render2=check(second['render']['path'],'rendered_pending_visual_review');qa2=check(second['visual_review']['path'])
    need(cap2['build_record_sha256']==cap['build_record_sha256'] and cap2['declaration']==cap['declaration'] and len(cap2['captures'])==48 and cap2['owned_groups_empty'] is True and cap2['native_process_may_still_be_running'] is False,'identical full closed repeat')
    need(info2['table_rows']==analysis['table_rows'] and audit2['cells_checked']==27000,'replicate arithmetic matrix')
    for k in ('capture','analysis'):need(audit2['input_sha256'][second[k]['path']]==second[k]['sha256'],'replicate audit join')
    for n,h in info2['output_sha256'].items():need(sha(Path(second['analysis']['path']).parent/n)==h and audit2['tables'][n[:-4]]['sha256']==h,'replicate export')
    need(render2['cases']==24 and render2['plotted_values']==72 and render2['input_sha256'][second['analysis']['path']]==second['analysis']['sha256'] and qa2['render_sha256']==second['render']['sha256'],'replicate figure join')
    fig2=Path(second['render']['path']).parent
    for n,h in render2['output_sha256'].items():need(sha(fig2/n)==h,'replicate figure output')
    need(qa2['png_sha256']==sha(fig2/'paired-counter-cost.png'),'replicate PNG QA')
    diag=bindings['diagnostic_figure'];dr=check(diag['render']['path'],'rendered_pending_visual_review');dq=check(diag['visual_review']['path']);dd=Path(diag['render']['path']).parent
    need(dr['input_sha256'][str(analysis_path)]==sha(analysis_path) and dr['plotted_values']==72 and dq['render_sha256']==diag['render']['sha256'] and dq['png_sha256']==sha(dd/'chronology-wall.png'),'diagnostic QA/input join')
    for n,h in dr['output_sha256'].items():need(sha(dd/n)==h,'diagnostic figure output')
    for stage,count in (('build',79),('codegen',8),('correctness',14)):
        r=check(ATTEMPT/stage/'stage.json');need(r['commands_completed']==count and r['native_process_may_still_be_running'] is False,'native gate matrix')
    manual=check(ATTEMPT/'manual-review.json');need(manual['collection_sha256']==sha(ATTEMPT/'codegen/stage.json'),'manual codegen join')
    for key in ('notes','independent_review'):need(sha(manual[key]['path'])==manual[key]['sha256'],'codegen note binding')
    report=HERE/'RESULTS.md';generation=check(HERE/'REPORT_GENERATION.json');review=check(HERE/'INDEPENDENT_REPORT_REVIEW.json')
    need(sha(report)==final['report_sha256']==generation['report_sha256']==review['report_sha256'],'report review join')
    need(sha(HERE/'REPORT_GENERATION.json')==final['report_generation_sha256'] and sha(HERE/'INDEPENDENT_REPORT_REVIEW.json')==final['report_review_sha256'],'final report binding')
    for p,h in generation['input_sha256'].items():need(sha(p)==h,'report input drift')
    maps=[]
    for part,target in [('capture01','capture01'),('analysis01','analysis01'),('figures01','figures01'),('result-audit01','independent-audit01'),('host01','host-context01'),('build01','build-metadata01')]:maps.append((TMP/('kkt-fused-boruvka-rusage-'+part),RESULT/target))
    for name,target in [('kkt-fused-boruvka-rusage-prep','preparation'),('kkt-fused-boruvka-rusage-analysis-prep','analysis'),('kkt-fused-boruvka-counter-plot-prep','plot'),('kkt-fused-boruvka-rusage-pending-source01','provenance/pending-pair'),('kkt-fused-boruvka-counter-plot-pending-source01','provenance/pending-plot'),('kkt-fused-boruvka-rusage-activation01','provenance/paired-activation'),('kkt-two-round-fusion-prep','provenance/source-preparation'),('kkt-prefix-rusage-prep','provenance/counter-main'),('kkt-fused-boruvka-rusage-result-audit-prep','provenance/audit-preparation'),('kkt-fused-boruvka-reporting-plan','provenance/reporting-plan'),('kkt-fused-boruvka-rusage-report-prep','provenance/completed-report')]:maps.append((TMP/name,PACKAGE/target))
    for part,target in [('capture02','capture02'),('analysis02','analysis02'),('figures02','figures02'),('result-audit02','independent-audit02'),('host02','host-context02')]:maps.append((TMP/('kkt-fused-boruvka-rusage-'+part),RESULT/target))
    maps += [(TMP/'kkt-clock-domain-audit01',RESULT/'clock-domain-audit01'),(TMP/'kkt-darwin-clock-source-audit01',RESULT/'darwin-clock-source-audit01'),(TMP/'kkt-fused-boruvka-sleep-evidence01',RESULT/'sleep-evidence01'),(TMP/'kkt-fused-boruvka-rate-wall-figures01',RESULT/'rate-wall-figures01'),(TMP/'kkt-fused-boruvka-rate-wall-plot-prep',PACKAGE/'rate-wall-plot'),(TMP/'kkt-fused-boruvka-counter-plot02-prep',PACKAGE/'plot02'),(TMP/'kkt-fused-boruvka-report-pending-source01',PACKAGE/'provenance/pending-report')]
    maps += [(TMP/'kkt-root-contraction-omission-theory01',RESULT/'held-designs/root-contraction-omission'),(ATTEMPT,RESULT/'native-gates01'),(ROOT/'benchmark/fused_boruvka_rounds',PACKAGE/'provenance/finite-gate')]
    copies=[];excluded=[]
    def plan_file(p,d):
        need(not p.is_symlink() and p.is_file() and p.resolve()==p,'source alias/special file: '+str(p))
        with p.open('rb') as f:head=f.read(4)
        if '__pycache__' in p.parts or any(x.endswith('.dSYM') for x in p.parts) or p.suffix in ('.o','.obj','.a','.so','.dylib','.pyc','.pyo') or head in MAGIC or p.name=='core' or p.name.startswith('core.'):
            excluded.append(dict(source=str(p),sha256=sha(p),bytes=p.stat().st_size,reason='native product, interpreter cache or core dump'));return
        copies.append((p,d,sha(p)))
    for source,dest in maps:
        need(source.is_dir() and source.resolve()==source,'missing/noncanonical source: '+str(source))
        for p in sorted(source.rglob('*')):
            need(not p.is_symlink(),'symlink source: '+str(p))
            if not p.is_dir():plan_file(p,dest/p.relative_to(source))
    for name in ('kkt.cpp','experimental_multigraph_contraction.hpp'):plan_file(ROOT/'kkt'/name,PACKAGE/'provenance/current-production/kkt'/name)
    # Preserve directly reused input metadata/streams with original canonical-path ledger;
    # no inherited controller is imported or invoked.
    recipe=read(ROOT/'benchmark/fused_boruvka_rounds/commands.json')
    for i,(path,h) in enumerate(sorted(recipe['pins'].items())):
        p=Path(path);need(sha(p)==h,'reused pin drift');plan_file(p,PACKAGE/'provenance/reused-inputs'/(f'{i:04d}-'+p.name))
    plan_file(TMP/'kkt-colocated-stable-base-rusage-report-prep/RESULTS.md',RESULT/'historical-context/stable-base-RESULTS.txt')
    plan_file(HERE/'TIMING_QUALITY.json',RESULT/'TIMING_QUALITY.json')
    plan_file(report,DEST_REPORT)
    need(len({str(d) for _,d,_ in copies})==len(copies),'overlapping archive targets')
    targets={d for _,d,_ in copies}
    for s,d,h in copies:need(not d.exists() and d.resolve()==d,'destination collision/alias: '+str(d))
    links=re.findall(r'\]\(([^)]+)\)',report.read_text())
    for link in links:
        if link.startswith(('https://','http://','#')):continue
        d=(DEST_REPORT.parent/link.split('#')[0]).resolve();need(d in targets or d.is_file(),'unresolved report link: '+link)
    ledger=RESULT/'ARCHIVE_COPY01.json';need(not ledger.exists(),'archive ledger collision')
    for s,d,h in copies:
        b=s.read_bytes();need(hashlib.sha256(b).hexdigest()==h,'source changed while copying');d.parent.mkdir(parents=True,exist_ok=True)
        with d.open('xb') as f:f.write(b)
        need(sha(d)==h,'copied bytes differ')
    for s,d,h in copies:need(sha(s)==sha(d)==h,'final archive drift')
    record=dict(validation='pass',archiver_sha256=sha(__file__),copies=[dict(source=str(s),destination=str(d.relative_to(ROOT)),sha256=h,bytes=s.stat().st_size) for s,d,h in copies],excluded_native_or_cache=excluded,report_links_checked=len(links),native_execution=False)
    with ledger.open('x') as f:json.dump(record,f,indent=2);f.write('\n')
    print(json.dumps(dict(copied=len(copies),excluded=len(excluded),links=len(links),ledger_sha256=sha(ledger))))
if __name__=='__main__':main()
