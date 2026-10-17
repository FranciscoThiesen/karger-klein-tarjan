"""Small completed-export audit for the report; no experiment imports/native work."""
from pathlib import Path
import csv
import hashlib
import json

ROOT=Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
P=ROOT/'benchmark/results/prefix-label-depth-2026-10-16'
W=ROOT/'benchmark/results/prefix-working-set-2026-10-16'
OUT=Path(__file__).resolve().parent
proof={}
def read(path,expected=None):
    data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
    if expected is not None and digest!=expected:raise ValueError('export hash mismatch: '+str(path))
    proof[str(path)]=digest;return data.decode()
def record(path):
    value=json.loads(read(path))
    if value.get('validation')!='pass':raise ValueError('incomplete input: '+str(path))
    return value
def table(parent,name,info):
    return list(csv.DictReader(read(parent/name,info['output_sha256'][name]).splitlines()))
def span(rows,field):return [min(float(r[field]) for r in rows),max(float(r[field]) for r in rows)]

google=record(P/'google-analysis01/analysis.json')
arithmetic=record(P/'google-arithmetic01/review.json')
record(P/'google-adjacent01/analysis.json')
cases=table(P/'google-analysis01','native-cases.csv',google)
fits=table(P/'google-analysis01','independent-library-fit-checks.csv',google)
choices=table(P/'google-analysis01','actual-library-choices.csv',google)
endpoints=table(P/'google-arithmetic01','normalized-endpoints.csv',arithmetic)
if (len(cases),len(fits),len(choices),len(endpoints))!=(264,144,24,48):raise ValueError('matrix')
if any(r['selected_model']!='NlgN' for r in choices):raise ValueError('model statement changed')
micro=record(W/'analysis01/analysis.json')
micro_tables={name:list(csv.DictReader(read(Path(value['path']),value['sha256']).splitlines()))
              for name,value in micro['tables'].items() if name in ('comparisons','footprints','endpoints')}
full_work=record(P/'full-work01/capture.json')
if len(full_work['work_summary'])!=66:raise ValueError('full work coverage')
maximum=max(full_work['work_summary'],key=lambda r:r['lca_vertices'])
facts={'scope':'Selected completed-export arithmetic; does not replace strict capture/gate replay.',
       'native':google['summary']['native'],'models':google['summary']['actual_models'],
       'median_nonwins':[r for r in cases if float(r['ratio_of_separate_medians'])>=1 or float(r['median_paired_ratio'])>=1],
       'families':{},'micro_endpoints':micro_tables['endpoints'],
       'micro_largest':[r for r in micro_tables['comparisons'] if r['target_bits']=='20'],
       'micro_low_controls':[r for r in micro_tables['comparisons'] if r['target_bits']=='6'],
       'micro_largest_footprints':[r for r in micro_tables['footprints'] if r['target_bits']=='20' and r['condition']=='target'],
       'full_solver_cumulative_vertex_upper_bound':maximum,
       'maximum_single_helper_label_payload_upper_bound_bytes':16*maximum['lca_vertices']}
for family in ('leaf_hierarchy4','leaf_shuffled4','gnm_random'):
    item={'fits':{},'largest':{},'growth':{}}
    for policy in ('reference','prefix'):
        item['fits'][policy]={model:span([r for r in fits if r['family']==family and r['policy']==policy and r['model']==model],'normalized_rms') for model in ('N','NlgN')}
    for clock in ('wall_ns','cpu_ns'):
        selected=[r for r in cases if r['family']==family and r['clock']==clock and r['n']=='1048576']
        item['largest'][clock]={field:span(selected,field) for field in ('ratio_of_separate_medians','median_paired_ratio')}
        if len(selected)!=4 or any(r['wins']!='6' for r in selected):raise ValueError('largest claim')
        item['growth'][clock]={low:{field:span([r for r in endpoints if r['family']==family and r['clock']==clock and r['smallest_n']==low],field)
            for field in ('reference_normalized_growth','prefix_normalized_growth','relative_normalized_growth')}
            for low in ('1024','16384')}
    facts['families'][family]=item
for path in (Path('/tmp/kkt-prefix-full-work-scaling/manifest.json'),Path('/tmp/kkt-prefix-full-work-scaling/note.md'),
             Path('/tmp/kkt-verifier-arc-audit/audit.json'),Path('/tmp/kkt-verifier-arc-audit/README.md'),
             P/'google-figures01/ROOT_VISUAL_QA.json',P/'work-vs-time02/ROOT_VISUAL_QA.json',
             W/'figures01/ROOT_VISUAL_QA.json',P/'google-release01.json',Path(__file__)):
    read(path)
facts['input_sha256']=proof
(OUT/'FACTS.json').write_text(json.dumps(facts,indent=2)+'\n')
print('Selected completed-export audit: 264 cases, 144 fit scores, 24 choices, 48 endpoints; no native work.')
