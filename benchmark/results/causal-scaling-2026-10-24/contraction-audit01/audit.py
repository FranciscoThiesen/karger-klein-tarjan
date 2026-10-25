"""Independent closed-data audit. No experiment imports, workloads or disassembler calls."""
import csv
import hashlib
import io
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import re

ROOT = Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds')
DATA = ROOT/'benchmark/results/causal-scaling-2026-10-24'
CAP = DATA/'contraction01'
ANA = DATA/'contraction-analysis01'
OUT = Path(__file__).resolve().parent
SRC = ROOT/'benchmark/contraction_address_replay'
FIELDS = ('user_time_mach','system_time_mach','instructions','cycles','user_ptime_mach','system_ptime_mach','pinstructions','pcycles')
RATIO_NAMES = ('instructions_per_edge','cycles_per_edge','cycles_per_instruction','cpu_ns_per_edge','wall_ns_per_edge','task_ns_per_edge','cycles_per_cpu_ns','cycles_per_task_ns')
BOUND = {}

def need(value, message):
    if not value: raise AssertionError(message)

def digest(payload): return hashlib.sha256(payload).hexdigest()
def raw(path):
    p=Path(path).resolve(); b=p.read_bytes(); BOUND[str(p)]=digest(b); return b

def unique(pairs):
    result={}
    for k,v in pairs:
        need(k not in result,'duplicate JSON key'); result[k]=v
    return result

def decode(b): return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
def read(path): return decode(raw(path))
def pin(path, expected): need(digest(raw(path))==expected,'hash mismatch '+str(path))
def u(x): return type(x) is int and 0<=x<2**64

def quot(a,b): return Fraction(a)/Fraction(b) if b else None

def derive(d):
    # Independent equations from raw task deltas and original kernel clocks.
    I=d['instructions']; C=d['cycles']; E=d['natural_edge_visits']
    U=d['user_time_mach']; K=d['system_time_mach']; T=U+K
    P=d['user_ptime_mach']+d['system_ptime_mach']
    task=Fraction(T*d['timebase_numer'],d['timebase_denom'])
    result={
        'instructions_per_edge':quot(I,E), 'cycles_per_edge':quot(C,E),
        'cycles_per_instruction':quot(C,I), 'cpu_ns_per_edge':quot(d['cpu_ns'],E),
        'wall_ns_per_edge':quot(d['wall_ns'],E), 'task_ns_per_edge':quot(task,E),
        'cycles_per_cpu_ns':quot(C,d['cpu_ns']), 'cycles_per_task_ns':quot(C,task),
        'p_instruction_share':quot(d['pinstructions'],I), 'p_cycle_share':quot(d['pcycles'],C),
        'p_time_share':quot(P,T), 'system_time_share':quot(K,T),
        'system_ptime_share':quot(d['system_ptime_mach'],K), 'user_ptime_share':quot(d['user_ptime_mach'],U),
        'cpu_to_wall_ratio':quot(d['cpu_ns'],d['wall_ns']), 'task_minus_cpu_ns':task-d['cpu_ns']}
    need(result['cycles_per_edge']==result['instructions_per_edge']*result['cycles_per_instruction'],'exact factor identity')
    return result

def fields(row,key,value):
    row[key]=None if value is None else float(value)
    row[key+'_exact']=None if value is None else str(value)

def pair(a,b,identity):
    out=dict(identity); x=derive(a); y=derive(b)
    for k in RATIO_NAMES: fields(out,'padded_over_dense_'+k,quot(y[k],x[k]) if y[k] is not None else None)
    need(Fraction(out['padded_over_dense_cycles_per_edge_exact'])==Fraction(out['padded_over_dense_instructions_per_edge_exact'])*Fraction(out['padded_over_dense_cycles_per_instruction_exact']),'pair identity')
    return out

analysis=read(ANA/'analysis.json')
need(analysis['validation']=='pass' and analysis['schema']=='contraction_address_analysis_v1','closed analysis')
need({k:analysis[k] for k in ('children','calls','warmups','measured_calls','aggregates','pairs','round_pairs')}==dict(children=18,calls=180,warmups=36,measured_calls=144,aggregates=36,pairs=18,round_pairs=90),'analysis counts')
pin(SRC/'analyze.py',analysis['analysis_source_sha256'])
for path,sha in analysis['input_sha256'].items(): pin(path,sha)
for name,sha in analysis['output_sha256'].items(): pin(ANA/name,sha)
for name in ('PREPARATION.json','ANALYSIS_PREPARATION.json','PROTOCOL.md','INDEPENDENT_SOURCE_REVIEW.json','INDEPENDENT_ANALYSIS_SOURCE_REVIEW.json'):
    raw(SRC/name)
schedule=read(SRC/'SCHEDULE.json')['children']
summary=read(CAP/'continuous-campaign.json')
need(summary['validation']=='pass' and summary['timing_quality']=='observations_accepted' and summary['completed_children']==18 and summary['reasons']==[] and summary['campaign_aborted'] is False,'closed guard')
need(summary['campaign_budget_ns']==7200*10**9 and summary['suspend_tolerance_ns']==10**6 and summary['max_bracket_ns']==100000,'limits')
recipe=read(summary['recipe_context']['recipe_path']);pin(summary['recipe_context']['recipe_path'],summary['recipe_context']['recipe_sha256'])
need(recipe['released'] is True and len(recipe['commands'])==len(schedule)==18,'released matrix')
held=read(SRC/'HELD_RECIPE.json');need(recipe['commands']==held['commands'],'commands unchanged')
ledger=read(ROOT/'benchmark/causal_scaling/INPUTS.json')
fixtures={(r['family'],r['n'],r['graph_seed']):r for r in ledger['cases']}
expected={(f,n,s) for f in ('leaf_hierarchy4','leaf_shuffled4','gnm_random') for n in (16384,262144,1048576) for s in (19000013,19000043)}
need({(x['family'],x['n'],x['graph_seed']) for x in schedule}==expected,'18 fixed inputs')
# Recompute every continuous-clock offset/deadline from raw readings.
origin=summary['samples'][0]['raw'];previous=None
for i,s in enumerate(summary['samples']):
    b=s['raw']; lo=b['continuous_ns']-b['uptime_after_ns'];hi=b['continuous_ns']-b['uptime_before_ns']
    need(s['index']==i and s['validation']=='pass' and all(u(b[k]) for k in ('continuous_ns','uptime_before_ns','uptime_after_ns','utc_ns')),'clock shape')
    need(0<=b['uptime_after_ns']-b['uptime_before_ns']<=100000,'clock bracket')
    need(s['bracket_ns']==b['uptime_after_ns']-b['uptime_before_ns'] and s['offset_lower_ns']==lo and s['offset_upper_ns']==hi,'clock offsets')
    need(s['campaign_continuous_elapsed_ns']==b['continuous_ns']-origin['continuous_ns'] and 0<=s['campaign_continuous_elapsed_ns']<7200*10**9,'campaign deadline')
    if previous:
        dlo=lo-(origin['continuous_ns']-origin['uptime_before_ns']);dhi=hi-(origin['continuous_ns']-origin['uptime_after_ns'])
        need(s['suspend_offset_growth_lower_ns']==dlo and s['suspend_offset_growth_upper_ns']==dhi and dhi<=10**6 and (origin['continuous_ns']-origin['uptime_after_ns'])-hi<=10**6,'suspend threshold')
        need(b['continuous_ns']>=previous['continuous_ns'] and b['uptime_before_ns']>=previous['uptime_after_ns'],'clock chronology')
    previous=b

calls=[]; metadata=[]; measured=defaultdict(list); rounds=defaultdict(dict); seen_samples=[]
last_end=None; timebase=None; geometry=None; expected_files=set()
rawkeys=('position round mode_position mode warmup family n m graph_seed map_stride_ints natural_edge_visits map_loads degree_updates crossing_edges raw_components active_components input_fingerprint component_fingerprint degree_fingerprint edge_base map_base degree_base kernel_address map_backing_bytes map_payload_bytes map_address_span_bytes cpu_ns wall_ns utc_start_ns utc_end_ns').split()
for ci,(command,case) in enumerate(zip(recipe['commands'],schedule)):
    label=command['label'];p=CAP/'children'/label;receipt=read(p.with_suffix('.json'));out=raw(p.with_suffix('.stdout'));err=raw(p.with_suffix('.stderr'))
    expected_files.update(label+e for e in ('.json','.stdout','.stderr'))
    need(receipt['schema']=='kkt_continuous_owned_v1' and receipt['validation']=='pass' and receipt['timing_quality']=='observations_accepted' and receipt['command']==command['argv'] and receipt['exit_code']==0 and receipt['group_empty'] is True and receipt['native_process_may_still_be_running'] is False,'owned completion')
    need(receipt['stdout_sha256']==digest(out) and receipt['stderr_sha256']==digest(err) and not err,'streams')
    need(receipt['deadline_seconds']==300 and receipt['rss_limit_bytes']==12*1024**3 and receipt['peak_sampled_group_rss_bytes']<=12*1024**3,'child caps')
    start,stop,end=(receipt[k] for k in ('started_continuous_ns','exit_observed_continuous_ns','finished_continuous_ns'))
    need(start<=stop<=end and end-start<300*10**9 and (last_end is None or start>=last_end),'serial interval');last_end=end
    need(receipt['campaign_origin']==summary['samples'][0] and receipt['clock_reasons']==[],'child origin')
    for s in receipt['clock_samples']:
        need(s==summary['samples'][s['index']] and s['label'].startswith(label+':'),'child clock join');seen_samples.append(s['index'])
        if 'child_continuous_elapsed_ns' in s: need(s['child_continuous_elapsed_ns']==s['raw']['continuous_ns']-start and 0<=s['child_continuous_elapsed_ns']<300*10**9,'child continuous deadline')
    lines=out.splitlines();need(len(lines)==11,'metadata +10');meta=decode(lines[0]);metadata.append(dict(child_index=ci,label=label,**meta))
    key=(case['family'],case['n'],case['graph_seed']);ref=fixtures[key];n=case['n'];m=n*(16 if case['family']=='gnm_random' else 32)
    need(all(meta[k]==ref[k] for k in ('family','n','m','graph_seed','input_fingerprint','topology_fingerprint')),'historical fixture join')
    need(meta['validation']==meta['production_quotient_oracle']=='pass' and meta['trace_scope']=='root_first_contraction' and meta['setup_state']=='post_encode_and_zero' and meta['rows']==10 and meta['rounds']==4,'oracle/scope')
    c,x=meta['raw_components'],meta['crossing_edges'];need(c>1 and meta['selected_count']==n-c and meta['max_edge_id']==m,'forest geometry')
    alloc=[(meta['edge_base'],16*m),(meta['map_base'],64*n),(meta['degree_base'],4*c)]
    need(all(a+al<=b or b+bl<=a for i,(a,al) in enumerate(alloc) for b,bl in alloc[i+1:]),'nonoverlapping allocations')
    need(geometry is None or meta['geometry']==geometry,'common geometry');geometry=meta['geometry']
    last_snapshot=None
    for pos,line in enumerate(lines[1:]):
        r=decode(line);ri=pos//2-1;mode=('dense','padded')[(pos%2+(ri%2 if ri>=0 else 0))%2];stride={'dense':1,'padded':16}[mode]
        need((r['position'],r['round'],r['mode_position'],r['mode'],r['warmup'])==(pos,ri,pos%2,mode,ri<0),'exact AB/BA chronology')
        need(r['validation']==r['oracle']=='pass' and r['natural_edge_visits']==m and r['map_loads']==2*m and r['degree_updates']==2*x,'native oracle and logical counts')
        for k in ('family','n','m','graph_seed','crossing_edges','raw_components','active_components','input_fingerprint','component_fingerprint','degree_fingerprint','edge_base','map_base','degree_base','kernel_address'):
            need(r[k]==meta[k],'stable metadata '+k)
        need(r['map_stride_ints']==stride and r['map_backing_bytes']==64*n and r['map_payload_bytes']==4*n and r['map_address_span_bytes']==4*(stride*(n-1)+1),'physical map span')
        v=r['rusage'];a=v['before'];b=v['after'];tb=(v['timebase_numer'],v['timebase_denom'])
        need(v['pid']==receipt['pgid'] and v['flavor']==6 and v['validation']=='pass' and v['timebase_result']==0 and (timebase is None or tb==timebase),'V6 process/timebase');timebase=tb
        for s in (a,b):
            need(s['result']==s['errno']==s['proc_exit_abstime']==0 and s['clock_ok'] is True and s['proc_start_abstime']>0 and s['after_ns']>=s['before_ns'] and all(u(s[k]) for k in FIELDS),'V6 snapshot')
            need(all(s[FIELDS[i+4]]<=s[FIELDS[i]] for i in range(4)),'absolute subset')
        for left,right in [(a,b)] + ([(last_snapshot,a)] if last_snapshot is not None else []):
            need(left['uuid_hex']==right['uuid_hex'] and left['proc_start_abstime']==right['proc_start_abstime'] and right['before_ns']>=left['after_ns'] and all(right[k]>=left[k] for k in FIELDS),'V6 identity/order')
        delta={k:b[k]-a[k] for k in FIELDS};need(delta['instructions']>0 and delta['cycles']>0 and all(delta[FIELDS[i+4]]<=delta[FIELDS[i]] for i in range(4)),'V6 deltas');last_snapshot=b
        need(start<=a['before_ns']<=b['after_ns']<=stop and 0<r['wall_ns']<=b['before_ns']-a['after_ns'] and r['cpu_ns']>0,'native clock boundary')
        flat={k:r[k] for k in rawkeys};flat.update(child_index=ci,label=label,pid=receipt['pgid'],timebase_numer=tb[0],timebase_denom=tb[1],**delta)
        for k in FIELDS:flat['before_'+k]=a[k];flat['after_'+k]=b[k]
        for k,vv in derive(flat).items():fields(flat,k,vv)
        calls.append(flat);rounds[key+(ri,)][mode]=flat
        if ri>=0:measured[key+(mode,)].append(flat)
need(sorted(seen_samples)==list(range(1,len(summary['samples'])-1)),'all clock samples')
need({p.name for p in (CAP/'children').iterdir()}==expected_files,'exact children inventory')
need(len(calls)==180 and sum(r['warmup'] for r in calls)==36 and len(measured)==36 and len(rounds)==90,'retained all calls')
aggregates=[];totals={}
for key,group in sorted(measured.items()):
    family,n,seed,mode=key;r=group[0];need([x['round'] for x in group]==list(range(4)),'four rounds')
    t={k:sum(x[k] for x in group) for k in ('natural_edge_visits','map_loads','degree_updates','cpu_ns','wall_ns')+FIELDS};t.update(timebase_numer=timebase[0],timebase_denom=timebase[1]);totals[key]=t
    row={k:r[k] for k in ('family','n','m','graph_seed','mode','child_index','raw_components','active_components','map_stride_ints','map_backing_bytes','map_payload_bytes','map_address_span_bytes')};row.update(measured_calls=4,crossing_edges_per_call=r['crossing_edges'],**t)
    for metric,value in derive(t).items():
        values=[derive(x)[metric] for x in group];defined=[x for x in values if x is not None]
        fields(row,metric,value);fields(row,metric+'_min',min(defined) if defined else None);fields(row,metric+'_max',max(defined) if defined else None);row[metric+'_defined_calls']=len(defined)
    aggregates.append(row)
pairs=[pair(totals[k+('dense',)],totals[k+('padded',)],dict(zip(('family','n','graph_seed'),k),measured_calls_per_mode=4)) for k in sorted(expected)]
round_pairs=[pair(v['dense'],v['padded'],dict(zip(('family','n','graph_seed','round'),k),warmup=k[3]<0)) for k,v in sorted(rounds.items())]
checked={};recomputed={}
for name,rows in [('calls.csv',calls),('aggregates.csv',aggregates),('pairs.csv',pairs),('round_pairs.csv',round_pairs)]:
    original=raw(ANA/name);reader=csv.DictReader(io.StringIO(original.decode(),newline=''));actual=list(reader);columns=reader.fieldnames
    need(len(rows)==len(actual) and all(set(row)==set(columns) for row in rows),'table shape '+name)
    buf=io.StringIO(newline='');writer=csv.DictWriter(buf,fieldnames=columns);writer.writeheader();writer.writerows(rows);payload=buf.getvalue().encode()
    # Byte equality includes every numeric/exact/text cell, ordering and export representation.
    if payload!=original:
        ours=list(csv.DictReader(io.StringIO(payload.decode(),newline='')))
        for i,(left,right) in enumerate(zip(ours,actual)):
            for col in columns:need(left[col]==right[col],f'{name} row {i} column {col}: {left[col]} != {right[col]}')
        raise AssertionError('CSV serialization mismatch '+name)
    (OUT/('recomputed-'+name)).write_bytes(payload);checked[name]={'rows':len(rows),'columns':len(columns),'cells':len(rows)*len(columns),'sha256':digest(payload)};recomputed[name]=digest(payload)
metadata_bytes=(json.dumps(metadata,indent=2,sort_keys=True)+'\n').encode();need(metadata_bytes==raw(ANA/'metadata.json'),'all raw metadata exact');(OUT/'recomputed-metadata.json').write_bytes(metadata_bytes)
# Bind and independently read the existing actual kernel disassembly, without executing a tool.
check=DATA/'contraction-check01';proof=read(check/'CODEGEN_REVIEW.json');raw(check/'CODEGEN_REVIEW.md')
body=raw(check/'kernel-disassembly.txt');full=raw(check/'children/disassembly.stdout')
need(proof['validation']=='pass' and proof['body_sha256']==digest(body) and proof['disassembly_sha256']==digest(full),'codegen hashes')
pin(ROOT/'.build/contraction-address-replay/native',proof['binary_sha256'])
symbol='__ZN18contraction_replay11degree_passEPK4EdgemPKiPi'
need(full.count((symbol+':').encode())==1 and body in full,'one exact actual entry')
body_text=body.decode();need('000000010000dfac' in body_text and '000000010000e010\tret' in body_text,'actual body bounds')
call_lines=[line for line in full.decode().splitlines() if '\tbl\t' in line and ('0x10000dfac' in line or symbol in line)]
need(len(call_lines)==3 and any(line.startswith('0000000100002454') for line in call_lines),'three calls including timed call')
for label in ('check-native','check-sanitizer'):
    rr=read(check/'children'/f'{label}.json');ss=raw(check/'children'/f'{label}.stdout');ee=raw(check/'children'/f'{label}.stderr')
    need(rr['validation']=='pass' and rr['exit_code']==0 and rr['group_empty'] is True and rr['stdout_sha256']==digest(ss) and rr['stderr_sha256']==digest(ee) and not ee,'selftest receipt')
    need(ss.decode().strip()=='PASS contraction_address_replay cases=12 terminal_cases=3 kernel_calls=37 negative_cases=8','selftest marker')
for folder in ('contraction-build01','contraction-check01'):
    s=read(DATA/folder/'continuous-campaign.json');need(s['validation']=='pass' and s['timing_quality']=='observations_accepted' and s['reasons']==[],'actual prerequisite campaign')
# Recheck every source/input/output actually relied on, including analyzer's entire bound map.
for path,h in BOUND.items():need(digest(Path(path).read_bytes())==h,'end-of-audit drift '+path)
ratio={k:[Fraction(p['padded_over_dense_'+k+'_exact']) for p in pairs] for k in RATIO_NAMES}
result={'schema':'kkt_contraction_independent_raw_audit_v1','validation':'pass','analysis_source_sha256':analysis['analysis_source_sha256'],'auditor_sha256':digest(Path(__file__).read_bytes()),'table_checks':checked,'csv_cells_checked':sum(x['cells'] for x in checked.values()),'raw_metadata_rows':len(metadata),'children':18,'calls':180,'warmups':36,'measured_calls':144,'clock_samples_recomputed':len(summary['samples']),'native_oracle_metadata_passes':18,'native_per_call_oracle_passes':180,'historical_fixture_joins':18,'timebase':list(timebase),'actual_codegen':{'body_sha256':digest(body),'entry':symbol,'call_lines':call_lines,'native_and_sanitizer_marker':'12 cases / 3 terminal / 37 kernel calls / 8 negatives'},'ratio_ranges':{k:{'minimum_exact':str(min(v)),'maximum_exact':str(max(v)),'minimum':float(min(v)),'maximum':float(max(v)),'padded_below_dense':sum(x<1 for x in v)} for k,v in ratio.items()},'all_per_call_p_shares_one':all(Fraction(r[k+'_exact'])==1 for r in calls for k in ('p_instruction_share','p_cycle_share','p_time_share')),'inputs_sha256':BOUND,'recomputed_outputs_sha256':{**recomputed,'metadata.json':digest(metadata_bytes)},'limits':['No experiment module imported, native process launched, disassembler run or plot rendered.','Python audit reproduces raw arithmetic and schema/receipt/source joins; native full-vector quotient/degree oracle results are bound assertions, not a second Python graph reconstruction.','Root first-contraction degree pass only, same actual entry and fixed allocation addresses; spacing changes cache/page/indexing effects jointly and setup is post-encode/zero.','No causal cache-level, pure-TLB, full-solver speed, statistical independence or frequency claim.']}
(OUT/'AUDIT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:result[k] for k in ('validation','csv_cells_checked','children','calls','warmups','measured_calls','clock_samples_recomputed','all_per_call_p_shares_one')}))
