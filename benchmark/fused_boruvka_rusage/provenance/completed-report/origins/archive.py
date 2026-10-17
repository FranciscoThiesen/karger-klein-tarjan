"""Install completed stable-base evidence, excluding native products."""
from pathlib import Path
import hashlib,json,re

ROOT=Path('/Users/random_person/Desktop/kkt-colocated-stable-base')
TMP=Path('/private/tmp')
RESULT=ROOT/'benchmark/results/colocated-stable-base-2026-10-17'
PACKAGE=ROOT/'benchmark/colocated_stable_base_rusage'
REPORT=TMP/'kkt-colocated-stable-base-rusage-report-prep'
ATTEMPT=ROOT/'.build/colocated-stable-base/attempt01'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def check(p,status='pass'):
    j=json.loads(p.read_text());assert j['validation']==status and 'error' not in j,str(p)
    return j
cap=check(TMP/'kkt-colocated-stable-base-rusage-capture01/capture.json')
assert len(cap['captures'])==48 and cap['owned_groups_empty'] and not cap['native_process_may_still_be_running']
analysis=check(TMP/'kkt-colocated-stable-base-rusage-analysis01/analysis.json')
assert analysis['table_rows']==dict(calls=144,cases=48,pairs=24,adjacent=36,endpoints=24)
for n,h in analysis['output_sha256'].items():assert sha(TMP/'kkt-colocated-stable-base-rusage-analysis01'/n)==h
audit=check(TMP/'kkt-colocated-stable-base-rusage-result-audit01/AUDIT.json')
for s in ('capture01/capture.json','analysis01/analysis.json'):
    p=TMP/('kkt-colocated-stable-base-rusage-'+s);assert audit['input_sha256'][str(p)]==sha(p)
fig=TMP/'kkt-colocated-stable-base-rusage-figures01'
render=check(fig/'render.json','rendered_pending_visual_review');qa=check(fig/'ROOT_VISUAL_REVIEW.json')
assert render['cases']==24 and render['plotted_values']==72
analysis_path=TMP/'kkt-colocated-stable-base-rusage-analysis01/analysis.json'
assert render['input_sha256'][str(analysis_path)]==sha(analysis_path)
assert qa['render_sha256']==sha(fig/'render.json') and qa['png_sha256']==sha(fig/'paired-counter-cost.png')
for n,h in render['output_sha256'].items():assert sha(fig/n)==h
for stage,count in (('build',40),('codegen',4),('correctness',27)):
    j=check(ATTEMPT/stage/'stage.json');assert j['commands_completed']==count and not j['native_process_may_still_be_running']
review=check(REPORT/'INDEPENDENT_REPORT_REVIEW.json')
assert review['report_sha256']==sha(REPORT/'RESULTS.md')
check(TMP/'kkt-colocated-stable-base-rusage-root-audit01/ROOT_RATIO_REVIEW.json')
maps=[]
for part,target in [('capture01','capture01'),('analysis01','analysis01'),('figures01','figures01'),('figures-initial01','figures-initial01'),
                    ('result-audit01','independent-audit01'),('root-audit01','root-audit01'),
                    ('host01','host-context01'),('build01','build-metadata01')]:
    maps.append((TMP/('kkt-colocated-stable-base-rusage-'+part),RESULT/target))
for name,target in [('kkt-colocated-stable-base-rusage-prep','preparation'),
                    ('kkt-colocated-stable-base-rusage-result-audit-prep','provenance/pending-audit'),
                    ('kkt-colocated-stable-base-rusage-audit-pending-source01','provenance/audit-activation-origin'),
                    ('kkt-colocated-stable-base-pending-source01','provenance/native-parent-status-origin'),
                    ('kkt-colocated-stable-base-rusage-analysis-prep','analysis'),
                    ('kkt-colocated-stable-base-counter-plot-prep','plot'),
                    ('kkt-colocated-stable-base-counter-plot-pending-source01','provenance/pending-plot'),
                    ('kkt-colocated-stable-base-rusage-pending-source01','provenance/pending-pair'),
                    ('kkt-colocated-stable-base-runner-prep','provenance/native-preparation'),
                    ('kkt-colocated-stable-base-install01','provenance/native-install'),
                    ('kkt-colocated-stable-base-rusage-report-prep','provenance/completed-report')]:
    maps.append((TMP/name,PACKAGE/target))
maps += [(ATTEMPT,RESULT/'native-gates01'),
         (TMP/'kkt-gather-amdahl-note01',RESULT/'historical-gather-share'),
         (TMP/'kkt-rusage-counter-interpretation01',RESULT/'historical-counter-interpretation')]
magic={bytes.fromhex(x) for x in ('cffaedfe','feedfacf','cefaedfe','feedface','cafebabe','bebafeca','cafebabf','bfbafeca','7f454c46')}
copies=[];excluded=[]
for source,dest in maps:
    assert source.is_dir() and source.resolve()==source
    for p in sorted(source.rglob('*')):
        assert not p.is_symlink(),str(p)
        if p.is_dir():continue
        assert p.is_file()
        with p.open('rb') as f:head=f.read(4)
        if '__pycache__' in p.parts or any(x.endswith('.dSYM') for x in p.parts) or p.suffix in ('.o','.a','.so','.dylib','.pyc','.pyo') or head in magic or p.name=='core' or p.name.startswith('core.'):
            excluded.append(str(p));continue
        copies.append((p,dest/p.relative_to(source),sha(p)))
copies.append((REPORT/'RESULTS.md',ROOT/'docs/colocated-stable-base/RESULTS.md',sha(REPORT/'RESULTS.md')))
assert len({str(d) for _,d,_ in copies})==len(copies)
for s,d,h in copies:
    assert not d.exists() and d.resolve()==d,str(d)
ledger=RESULT/'ARCHIVE_COPY01.json';assert not ledger.exists()
for s,d,h in copies:
    b=s.read_bytes();assert hashlib.sha256(b).hexdigest()==h
    d.parent.mkdir(parents=True,exist_ok=True)
    with d.open('xb') as f:f.write(b)
    assert sha(d)==h
report=ROOT/'docs/colocated-stable-base/RESULTS.md'
links=re.findall(r'\]\(([^)]+)\)',report.read_text())
assert all((report.parent/p).resolve().is_file() for p in links),links
ledger.write_text(json.dumps({'validation':'pass','copies':[dict(source=str(s),destination=str(d),sha256=h,bytes=s.stat().st_size) for s,d,h in copies],'excluded_native_or_cache':excluded,'report_links_checked':len(links)},indent=2)+'\n')
print(json.dumps(dict(copied=len(copies),excluded=len(excluded),links=len(links),ledger_sha256=sha(ledger))))
