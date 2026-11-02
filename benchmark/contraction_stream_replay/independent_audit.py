"""Independent closed stream-replay arithmetic audit; stdlib only.

Does not import the analyzer or any experiment module, launch native code,
regenerate fixtures, or accept partial/timing-rejected campaigns.
"""
import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FIELDS = ('user_time_mach','system_time_mach','instructions','cycles',
          'user_ptime_mach','system_ptime_mach','pinstructions','pcycles')
KERNELS = ('map_only','stream')
SIZES = tuple(2**k for k in range(14,21))
MODES = ('dense','padded')
RATIOS = ('instructions_per_edge','cycles_per_edge','cycles_per_instruction',
          'cpu_ns_per_edge','wall_ns_per_edge','task_ns_per_edge',
          'cycles_per_cpu_ns','cycles_per_task_ns')
SHARES = ('p_instruction_share','p_cycle_share','p_time_share','system_time_share',
          'system_ptime_share','user_ptime_share','cycles_per_cpu_ns',
          'cycles_per_task_ns','task_minus_cpu_ns')
SUMS = ('natural_edge_visits','map_loads','degree_updates','crossing_tests',
        'checksum_accumulations','cpu_ns','wall_ns') + FIELDS
BOUND = {}


def need(ok, message):
    if not ok: raise AssertionError(message)


def digest(data): return hashlib.sha256(data).hexdigest()


def raw(path):
    path = Path(path).resolve(); data = path.read_bytes(); h = digest(data)
    need(str(path) not in BOUND or BOUND[str(path)] == h, 'input changed '+str(path))
    BOUND[str(path)] = h
    return data


def unique(items):
    out = {}
    for key,value in items:
        need(key not in out, 'duplicate JSON key'); out[key] = value
    return out


def decode(data):
    return json.loads(data, object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def read(path): return decode(raw(path))
def pin(path,h): need(digest(raw(path)) == h, 'hash mismatch '+str(path))
def uint(x): return type(x) is int and 0 <= x < 2**64
def ratio(a,b): return Q(a)/Q(b) if b else None


def metrics(d):
    # Independent equations: task time remains raw Mach ticks until conversion.
    i,c,m = d['instructions'],d['cycles'],d['natural_edge_visits']
    u,k = d['user_time_mach'],d['system_time_mach']; ticks = u+k
    pt = d['user_ptime_mach']+d['system_ptime_mach']
    task = Q(ticks*d['timebase_numer'],d['timebase_denom'])
    out = dict(instructions_per_edge=ratio(i,m),cycles_per_edge=ratio(c,m),
        cycles_per_instruction=ratio(c,i),cpu_ns_per_edge=ratio(d['cpu_ns'],m),
        wall_ns_per_edge=ratio(d['wall_ns'],m),task_ns_per_edge=ratio(task,m),
        cycles_per_cpu_ns=ratio(c,d['cpu_ns']),cycles_per_task_ns=ratio(c,task),
        p_instruction_share=ratio(d['pinstructions'],i),p_cycle_share=ratio(d['pcycles'],c),
        p_time_share=ratio(pt,ticks),system_time_share=ratio(k,ticks),
        system_ptime_share=ratio(d['system_ptime_mach'],k),user_ptime_share=ratio(d['user_ptime_mach'],u),
        cpu_to_wall_ratio=ratio(d['cpu_ns'],d['wall_ns']),task_minus_cpu_ns=task-d['cpu_ns'])
    need(out['cycles_per_edge'] == out['instructions_per_edge']*out['cycles_per_instruction'], 'raw/coherent identity')
    return out


def put(row,key,value):
    row[key] = None if value is None else float(value)
    row[key+'_exact'] = None if value is None else str(value)


def describe(rows,metric):
    values=[Q(r['candidate_over_reference_'+metric+'_exact']) for r in rows
            if r['candidate_over_reference_'+metric+'_exact'] is not None]
    return dict(min_exact=str(min(values)) if values else None,max_exact=str(max(values)) if values else None,
                below_one=sum(v<1 for v in values),defined=len(values),count=len(rows))


def comparison(a,b,identity):
    out = dict(identity); x,y = metrics(a),metrics(b)
    for key in RATIOS:
        put(out,'candidate_over_reference_'+key,ratio(y[key],x[key]) if y[key] is not None and x[key] is not None else None)
    for key in SHARES:
        put(out,'reference_'+key,x[key]); put(out,'candidate_'+key,y[key])
    need(Q(out['candidate_over_reference_cycles_per_edge_exact']) ==
         Q(out['candidate_over_reference_instructions_per_edge_exact'])*
         Q(out['candidate_over_reference_cycles_per_instruction_exact']), 'comparison identity')
    return out


def contrasts(values,identity):
    # Reference/candidate orientation is declared independently of exported CSVs.
    definitions = [('padded_over_dense',(k,'dense'),(k,'padded'),k=='stream') for k in KERNELS]
    definitions += [('stream_over_map_only',('map_only',m),('stream',m),False) for m in MODES]
    return [comparison(values[a],values[b],dict(identity,comparison=kind,
        reference_kernel=a[0],reference_mode=a[1],candidate_kernel=b[0],candidate_mode=b[1],
        duplicated_stream_control=control)) for kind,a,b,control in definitions]


def clock_audit(summary):
    need(summary['validation']=='pass' and summary['timing_quality']=='observations_accepted' and
         summary['reasons']==[] and summary['campaign_aborted'] is False and summary['completed_children']==42,
         'complete accepted campaign required')
    need((summary['campaign_budget_ns'],summary['max_bracket_ns'],summary['suspend_tolerance_ns']) ==
         (7200*10**9,100000,10**6), 'clock limits')
    origin = summary['samples'][0]['raw']; previous = None
    for index,s in enumerate(summary['samples']):
        r=s['raw']; before,cont,after=(r[k] for k in ('uptime_before_ns','continuous_ns','uptime_after_ns'))
        need(s['index']==index and s['validation']=='pass' and all(uint(r[k]) for k in
             ('uptime_before_ns','continuous_ns','uptime_after_ns','utc_ns')), 'clock shape')
        lo,hi=cont-after,cont-before
        need(0<=after-before<=100000 and (s['bracket_ns'],s['offset_lower_ns'],s['offset_upper_ns'])==
             (after-before,lo,hi), 'raw clock interval')
        need(s['campaign_continuous_elapsed_ns']==cont-origin['continuous_ns'] and
             0<=s['campaign_continuous_elapsed_ns']<7200*10**9, 'campaign deadline')
        if previous:
            dlo=lo-origin['continuous_ns']+origin['uptime_before_ns']
            dhi=hi-origin['continuous_ns']+origin['uptime_after_ns']
            need(s['suspend_offset_growth_lower_ns']==dlo and s['suspend_offset_growth_upper_ns']==dhi and
                 dhi<=10**6 and origin['continuous_ns']-origin['uptime_after_ns']-hi<=10**6, 'suspend interval')
            need(cont>=previous['continuous_ns'] and before>=previous['uptime_after_ns'], 'clock regression')
        previous=r
    need(summary['samples'][0]['label']=='campaign_start' and
         summary['samples'][-1]['label']=='campaign_before_publication', 'campaign endpoints')


def audit(capture,analysis,output):
    need(not output.exists(), 'fresh output required')
    prep=read(HERE/'AUDIT_PREPARATION.json')
    for path,h in prep['source_sha256'].items(): pin(path,h)
    if analysis is not None:
        manifest=read(analysis/'analysis.json')
        need(manifest['schema']=='contraction_stream_analysis_v1' and manifest['validation']=='pass' and
             Path(manifest['capture']).resolve()==capture, 'closed matching analysis required')
        need(tuple(manifest[k] for k in ('children','calls','warmups','measured_calls','aggregates','comparisons','round_comparisons')) ==
             (42,840,168,672,168,168,840), 'complete analysis dimensions')
        pin(HERE/'analyze.py',manifest['analysis_source_sha256'])
        for path,h in manifest['input_sha256'].items(): pin(path,h)
        for name,h in manifest['output_sha256'].items(): pin(analysis/name,h)
    summary=read(capture/'continuous-campaign.json'); clock_audit(summary)
    context=summary['recipe_context']; pin(context['recipe_path'],context['recipe_sha256']); recipe=read(context['recipe_path'])
    held=read(HERE/'HELD_RECIPE.json'); schedule=read(HERE/'SCHEDULE.json')['children']
    need(recipe['released'] is True and len(recipe['commands'])==42, 'released recipe')
    if recipe['commands']==held['commands']: order='forward'
    elif recipe['commands']==held['commands'][::-1]: order='reverse'; schedule=schedule[::-1]
    else: raise AssertionError('not declared complete forward/reverse order')
    if analysis is not None: need(manifest['campaign_order']==order, 'order label')
    for k in ('schema','guard_sha256','entrypoint_sha256','owner_pins_sha256','campaign_seconds'):
        need(recipe[k]==held[k],'recipe policy '+k)
    need(set(recipe['native_inputs_sha256'])==set(held['native_inputs_sha256']) and
         context['native_inputs_sha256']==recipe['native_inputs_sha256'],'recipe/context inventory')
    for path,h in recipe['native_inputs_sha256'].items():
        need(held['native_inputs_sha256'][path] in (None,h),'held source/product digest');pin(path,h)
    for k in ('helper_sha256','owner_sha256'):
        for path,h in context[k].items():pin(path,h)
    ledger_path=ROOT/'benchmark/results/causal-scaling-2026-10-24/contraction-analysis01/metadata.json'
    pin(ledger_path,'6c8495befa40401bbe96480c287dd69c20adfbb7072cf686d7ef309227cd815d')
    ledger={(x['family'],x['n'],x['graph_seed']):x for x in read(ledger_path)}
    expected={(f,n,s) for f in ('gnm_random','leaf_hierarchy4','leaf_shuffled4')
              for n in SIZES for s in (19000013,19000043)}
    historical={(f,n,s) for f in ('gnm_random','leaf_hierarchy4','leaf_shuffled4')
                for n in (16384,262144,1048576) for s in (19000013,19000043)}
    need(set(ledger)==historical and {(c['family'],c['n'],c['graph_seed']) for c in schedule}==expected,'input matrix')
    calls=[];metadata=[];groups=defaultdict(list);rounds=defaultdict(dict)
    last_end=None;timebase=None;clock_indices=[];files=set()
    identities=('family n m graph_seed raw_components active_components crossing_edges selected_count selected_fingerprint '
                'quotient_fingerprint input_fingerprint topology_fingerprint component_fingerprint degree_fingerprint max_edge_id').split()
    for child,(cmd,case) in enumerate(zip(recipe['commands'],schedule)):
        label=cmd['label']; prefix=capture/'children'/label
        receipt=read(prefix.with_suffix('.json')); stdout=raw(prefix.with_suffix('.stdout'));stderr=raw(prefix.with_suffix('.stderr'))
        files.update(label+x for x in ('.json','.stdout','.stderr'))
        need(receipt['schema']=='kkt_continuous_owned_v1' and receipt['validation']=='pass' and
             receipt['timing_quality']=='observations_accepted' and receipt['clock_reasons']==[] and receipt['command']==cmd['argv'] and
             receipt['exit_code']==0 and receipt['group_empty'] is True and receipt['native_process_may_still_be_running'] is False,
             'completed owned child')
        need(receipt['stdout_sha256']==digest(stdout) and receipt['stderr_sha256']==digest(stderr) and not stderr,'streams')
        need(receipt['deadline_seconds']==300 and receipt['rss_limit_bytes']==12*1024**3 and
             receipt['peak_sampled_group_rss_bytes']<=12*1024**3, 'child caps')
        need(receipt['cleanup']['native_exit_known'] is True and receipt['cleanup']['group_exit_known'] is True and
             receipt['cleanup']['native_process_may_still_be_running'] is False,'cleanup')
        start,stop,end=(receipt[k] for k in ('started_continuous_ns','exit_observed_continuous_ns','finished_continuous_ns'))
        need(start<=stop<=end and end-start<300*10**9 and (last_end is None or start>=last_end),'serial child bounds');last_end=end
        need(receipt['campaign_origin']==summary['samples'][0],'shared clock origin')
        for s in receipt['clock_samples']:
            need(s==summary['samples'][s['index']] and s['label'].startswith(label+':'),'child clock membership');clock_indices.append(s['index'])
            if 'child_continuous_elapsed_ns' in s:
                need(s['child_continuous_elapsed_ns']==s['raw']['continuous_ns']-start and
                     0<=s['child_continuous_elapsed_ns']<300*10**9,'child clock deadline')
        lines=stdout.splitlines();need(len(lines)==21,'metadata plus twenty calls');meta=decode(lines[0])
        key=(case['family'],case['n'],case['graph_seed']);n=case['n'];m=n*(16 if case['family']=='gnm_random' else 32)
        need((meta['family'],meta['n'],meta['graph_seed'])==key and meta['m']==m,'42 scheduled fixture identities')
        if key in historical:
            need(all(type(meta[k]) is type(ledger[key][k]) and meta[k]==ledger[key][k] for k in identities),'18 original trace identities')
        else:
            need(all(uint(meta[k]) for k in identities if k!='family'),'new intermediate native-oracle metadata')
        need(meta['schema']=='contraction_stream_metadata_v1' and meta['validation']==meta['production_quotient_oracle']=='pass' and
             meta['trace_scope']=='root_first_contraction' and meta['setup_state']=='post_encode_component_read_and_zero' and
             meta['rows']==20 and meta['rounds']==4,'metadata scope/oracle')
        identity_evidence='historical18_exact_join' if key in historical else 'new24_native_oracle_only'
        metadata.append(dict(child_index=child,label=label,identity_evidence=identity_evidence,**meta))
        c,x=meta['raw_components'],meta['crossing_edges'];need(1<c<=n and meta['selected_count']==n-c and meta['m']==m,'forest dimensions')
        a,b=meta['component_from_sum'],meta['component_to_sum'];mask=2**64-1
        need(meta['map_checksum']==((a*0x9e3779b97f4a7c15)^((b<<17)|(b>>47)))&mask,'independent checksum mix')
        alloc=[(meta['edge_base'],16*m),(meta['map_base'],64*n),(meta['degree_base'],4*c)]
        need(all(a+al<=b or b+bl<=a for i,(a,al) in enumerate(alloc) for b,bl in alloc[i+1:]),'allocation disjointness')
        geo=meta['geometry']
        need(geo['compiled_arch']==geo['uname_machine']=='arm64' and geo['sysctl_proc_translated']==0 and
             geo['cache_line_bytes']==128 and geo['hw_pagesize_bytes']==geo['getpagesize_bytes']==16384,'native geometry')
        zero_hash=14695981039346656037*pow(1099511628211,4*c,2**64)%2**64
        previous=None
        for position,line in enumerate(lines[1:]):
            r=decode(line);round_id=position//4-1;ks=position%4//2;slot=position%2
            kernel=KERNELS[(ks+(1 if round_id in (1,2) else 0))%2]
            mode=MODES[(slot+(round_id%2 if round_id>=0 else 0))%2];stride=1 if mode=='dense' else 16
            need((r['position'],r['round'],r['kernel_position'],r['mode_position'],r['kernel'],r['mode'],r['warmup'])==
                 (position,round_id,ks,slot,kernel,mode,round_id<0),'twenty-call ABBA chronology')
            need(r['schema']=='contraction_stream_call_v1' and r['oracle']==r['validation']=='pass','call oracle')
            need((r['natural_edge_visits'],r['map_loads'],r['degree_updates'],r['crossing_tests'],r['checksum_accumulations'])==
                 (m,0 if kernel=='stream' else 2*m,0,0,2*m),'true logical counts')
            need(r['tile_scratch_bytes']==0 and r['decoded_semantic_control']==(kernel=='stream') and
                 r['timed_map_reads_present']==(kernel=='map_only'),'arm semantics')
            need(r['result']==meta['map_checksum'] and r['result_kind']=='map_checksum' and
                 r['degree_fingerprint']==zero_hash,'result/zero-degree fingerprint')
            for k in ('family','n','m','graph_seed','raw_components','active_components','input_fingerprint','component_fingerprint','edge_base','map_base','degree_base'):
                need(r[k]==meta[k],'stable metadata '+k)
            need(r['kernel_address']==meta['kernel_addresses'][kernel] and r['map_stride_ints']==stride and
                 r['encoded_map_span_bytes']==4*(stride*(n-1)+1) and r['map_payload_bytes']==4*n and r['map_backing_bytes']==64*n,'address identities')
            for what,base,length in [('encoded_map_span',meta['map_base'],4*(stride*(n-1)+1)),
                                     ('degree_array_span',meta['degree_base'],4*c)]:
                for suffix,unit in [('lines',128),('pages',16384)]:
                    need(r[what+'_'+suffix]==(base%unit+length+unit-1)//unit,'virtual granule span')
            need(r['degree_payload_bytes']==4*c and r['edge_stride_bytes']==16,'element/degree payload')
            v=r['rusage'];before,after=v['before'],v['after'];tb=(v['timebase_numer'],v['timebase_denom'])
            need(v['schema']=='kkt_prefix_rusage_observation_v1' and v['flavor']==6 and v['validation']=='pass' and
                 type(v['pid']) is int and v['pid']==receipt['pgid'] and v['timebase_result']==0 and min(tb)>0 and
                 (timebase is None or tb==timebase),'V6 observation');timebase=tb
            for s in (before,after):
                need(s['result']==s['errno']==s['proc_exit_abstime']==0 and s['clock_ok'] is True and
                     s['proc_start_abstime']>0 and s['after_ns']>=s['before_ns'] and all(uint(s[k]) for k in FIELDS),'V6 snapshot')
                need(all(s[FIELDS[j+4]]<=s[FIELDS[j]] for j in range(4)),'absolute P subset')
            for left,right in [(before,after)]+([(previous,before)] if previous else []):
                need(left['uuid_hex']==right['uuid_hex'] and left['proc_start_abstime']==right['proc_start_abstime'] and
                     right['before_ns']>=left['after_ns'] and all(right[k]>=left[k] for k in FIELDS),'V6 continuity')
                need(all(right[FIELDS[j+4]]-left[FIELDS[j+4]]<=right[FIELDS[j]]-left[FIELDS[j]]
                         for j in range(4)),'cross-call P subset')
            d={k:after[k]-before[k] for k in FIELDS};previous=after
            need(d['instructions']>0 and d['cycles']>0 and all(d[FIELDS[j+4]]<=d[FIELDS[j]] for j in range(4)),'V6 deltas/subsets')
            need(start<=before['before_ns']<=after['after_ns']<=stop and
                 0<r['wall_ns']<=after['before_ns']-before['after_ns'] and r['cpu_ns']>0,'observed clock envelope')
            flat={k:v for k,v in r.items() if k not in ('schema','oracle','validation','rusage')}
            flat.update(child_index=child,label=label,identity_evidence=identity_evidence,pid=receipt['pgid'],timebase_numer=tb[0],timebase_denom=tb[1],**d)
            for k in FIELDS:flat['before_'+k]=before[k];flat['after_'+k]=after[k]
            for k,value in metrics(flat).items():put(flat,k,value)
            calls.append(flat);need((kernel,mode) not in rounds[key+(round_id,)],'duplicate arm');rounds[key+(round_id,)][kernel,mode]=flat
            if round_id>=0:groups[key+(kernel,mode)].append(flat)
    need(sorted(clock_indices)==list(range(1,len(summary['samples'])-1)),'complete clock ledger')
    need({p.name for p in (capture/'children').iterdir()}==files,'exact child triple inventory')
    need((len(calls),sum(r['warmup'] for r in calls),len(groups),len(rounds))==(840,168,168,210),'complete raw matrix')
    aggregates=[]; totals=defaultdict(dict)
    fixed=('decoded_semantic_control raw_components active_components expected_crossing_edges result_kind result '
           'map_stride_ints tile_scratch_bytes map_backing_bytes map_payload_bytes encoded_map_span_bytes encoded_map_span_lines '
           'encoded_map_span_pages timed_map_reads_present degree_payload_bytes degree_array_span_lines degree_array_span_pages').split()
    for (family,n,seed,kernel,mode),rows in sorted(groups.items()):
        need([r['round'] for r in rows]==[0,1,2,3],'four measured calls')
        t={k:sum(r[k] for r in rows) for k in SUMS};t.update(timebase_numer=timebase[0],timebase_denom=timebase[1])
        totals[family,n,seed][kernel,mode]=t;first=rows[0]
        a=dict(family=family,n=n,m=first['m'],graph_seed=seed,kernel=kernel,mode=mode,measured_calls=4,
               child_index=first['child_index'],identity_evidence=first['identity_evidence'],**{k:first[k] for k in fixed},**t)
        for metric,value in metrics(t).items():
            per_call=[metrics(r)[metric] for r in rows];defined=[v for v in per_call if v is not None]
            put(a,metric,value);put(a,metric+'_min',min(defined) if defined else None);put(a,metric+'_max',max(defined) if defined else None)
            a[metric+'_defined_calls']=len(defined)
        aggregates.append(a)
    pairs=[];round_pairs=[]
    for key,v in sorted(totals.items()):pairs+=contrasts(v,dict(zip(('family','n','graph_seed'),key),measured_calls_per_arm=4))
    for key,v in sorted(rounds.items()):round_pairs+=contrasts(v,dict(zip(('family','n','graph_seed','round'),key),warmup=key[3]<0))
    need((len(aggregates),len(pairs),len(round_pairs))==(168,168,840),'derived matrix')
    checked={};published={}
    for name,rows in [('calls.csv',calls),('aggregates.csv',aggregates),('comparisons.csv',pairs),('round_comparisons.csv',round_pairs)]:
        if analysis is not None:
            original=raw(analysis/name);reader=csv.DictReader(io.StringIO(original.decode(),newline=''));actual=list(reader);columns=reader.fieldnames
            need(len(rows)==len(actual) and all(set(r)==set(columns) for r in rows),'column/row matrix '+name)
        else:
            columns=list(rows[0]);need(all(set(r)==set(columns) for r in rows),'raw-derived columns')
        buffer=io.StringIO(newline='');writer=csv.DictWriter(buffer,fieldnames=columns);writer.writeheader();writer.writerows(rows);payload=buffer.getvalue().encode()
        if analysis is not None and payload!=original:
            ours=list(csv.DictReader(io.StringIO(payload.decode(),newline='')))
            for i,(a,b) in enumerate(zip(ours,actual)):
                for k in columns:need(a[k]==b[k],f'{name}:{i}:{k}: {a[k]} != {b[k]}')
            raise AssertionError('CSV encoding '+name)
        checked[name]=dict(rows=len(rows),columns=len(columns),cells=len(rows)*len(columns),sha256=digest(payload))
        published['recomputed-'+name]=payload
    meta_bytes=(json.dumps(metadata,indent=2,sort_keys=True)+'\n').encode()
    if analysis is not None: need(meta_bytes==raw(analysis/'metadata.json'),'all metadata exact')
    published['recomputed-metadata.json']=meta_bytes
    # New descriptive growth table, keeping all kernels/placements and all six adjacent intervals.
    growth=[]
    for family in ('gnm_random','leaf_hierarchy4','leaf_shuffled4'):
        for seed in (19000013,19000043):
            for kernel in KERNELS:
                for mode in MODES:
                    for low,high in tuple(zip(SIZES,SIZES[1:]))+((SIZES[0],SIZES[-1]),):
                        a,b=metrics(totals[family,low,seed][kernel,mode]),metrics(totals[family,high,seed][kernel,mode])
                        r=dict(family=family,graph_seed=seed,kernel=kernel,mode=mode,start_n=low,end_n=high)
                        for metric in RATIOS:put(r,'end_over_start_'+metric,ratio(b[metric],a[metric]) if b[metric] is not None and a[metric] is not None else None)
                        growth.append(r)
    buffer=io.StringIO(newline='');writer=csv.DictWriter(buffer,fieldnames=list(growth[0]));writer.writeheader();writer.writerows(growth)
    published['size-growth.csv']=buffer.getvalue().encode()
    summaries={}
    for p in pairs:
        label=p['comparison']+':'+p['candidate_kernel']+':'+p['candidate_mode']
        summaries.setdefault(label,[]).append(p)
    ranges={label:{metric:describe(rows,metric) for metric in RATIOS} for label,rows in summaries.items()}
    for path,h in BOUND.items():need(digest(Path(path).read_bytes())==h,'final input drift '+path)
    result=dict(schema='contraction_stream_independent_audit_v1',validation='pass',campaign_order=order,
        capture=str(capture),analysis=str(analysis) if analysis is not None else None,analysis_exports_compared=analysis is not None,children=42,calls=840,warmups=168,measured_calls=672,
        aggregates=168,comparisons=168,round_comparisons=840,growth_rows=len(growth),
        csv_cells_checked=sum(v['cells'] for v in checked.values()) if analysis is not None else 0,
        csv_cells_derived=sum(v['cells'] for v in checked.values()),table_checks=checked,
        raw_metadata_rows=42,historical_identity_rows=18,new_native_oracle_rows=24,native_oracle_records=840,clock_samples_recomputed=len(summary['samples']),
        comparison_ranges=ranges,inputs_sha256=BOUND,auditor_sha256=digest(Path(__file__).read_bytes()),
        output_sha256={name:digest(data) for name,data in published.items()},
        limits=['Independent stdlib raw arithmetic and record replay; no experiment imports/native execution.',
                'Full array/quotient oracle status is bound to executed native checks, not reconstructed from unavailable arrays.',
                'All first/root cases, warmups, controls and losses retained. No campaign pooling.',
                'Stream placements are duplicated semantics with distinct setup history; no additive latency, pure cache/TLB, frequency or whole-solver claim.'])
    output.mkdir()
    for name,data in published.items():(output/name).write_bytes(data)
    (output/'AUDIT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('validation','campaign_order','csv_cells_checked','calls','aggregates','comparisons','round_comparisons','growth_rows')}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--analysis',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    audit(args.capture.resolve(),args.analysis.resolve() if args.analysis else None,args.output.resolve())
