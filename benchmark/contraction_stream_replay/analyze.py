"""Strict completed two-arm seven-size stream replay analysis; stdlib only, no native launches."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FIELDS = 'user_time_mach system_time_mach instructions cycles user_ptime_mach system_ptime_mach pinstructions pcycles'.split()
EMPTY_ENV = 'CPLUS_INCLUDE_PATH C_INCLUDE_PATH CFLAGS CXXFLAGS CPPFLAGS LDFLAGS CC CXX CMAKE_GENERATOR CMAKE_TOOLCHAIN_FILE CMAKE_POLICY_VERSION_MINIMUM CMAKE_OSX_ARCHITECTURES MACOSX_DEPLOYMENT_TARGET APPVEYOR'.split()
BOUND = {}

def require(ok, why):
    if not ok: raise ValueError(why)


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, 'duplicate JSON key'); result[key] = value
    return result


def parse(text):
    return json.loads(text, object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def read(path, raw=False):
    path = Path(path).resolve(); payload = path.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    require(str(path) not in BOUND or BOUND[str(path)] == digest, 'input changed between reads')
    BOUND[str(path)] = digest
    return payload if raw else parse(payload)


def uint(value): return type(value) is int and 0 <= value < 2**64


def positive(value): return uint(value) and value > 0


def verify_clock(summary):
    require(summary['schema'] == 'kkt_continuous_clock_guard_v1' and summary['validation'] == 'pass' and
            summary['timing_quality'] == 'observations_accepted' and summary['reasons'] == [] and
            summary['campaign_aborted'] is False and summary['completed_children'] == 42,
            'incomplete or timing-rejected campaign')
    require(summary['campaign_budget_ns'] == 7200*10**9 and summary['max_bracket_ns'] == 100000 and
            summary['suspend_tolerance_ns'] == 1000000, 'clock policy')
    samples = summary['samples']; require(len(samples) >= 86, 'missing campaign/child clocks')
    origin = samples[0]['raw']; previous = None
    for index, item in enumerate(samples):
        raw = item['raw']
        require(item['index'] == index and item['validation'] == 'pass' and 'error' not in raw and
                all(uint(raw.get(k)) for k in ('uptime_before_ns','continuous_ns','uptime_after_ns','utc_ns')),
                'clock sample shape')
        before, now, after = raw['uptime_before_ns'], raw['continuous_ns'], raw['uptime_after_ns']
        require(0 <= after-before <= 100000 and item['bracket_ns'] == after-before and
                item['offset_lower_ns'] == now-after and item['offset_upper_ns'] == now-before, 'clock bracket')
        require(item['campaign_continuous_elapsed_ns'] == now-origin['continuous_ns'] and
                0 <= now-origin['continuous_ns'] < summary['campaign_budget_ns'], 'continuous campaign deadline')
        if previous:
            require(now >= previous['continuous_ns'] and before >= previous['uptime_after_ns'], 'clock regression')
            low = now-after-(origin['continuous_ns']-origin['uptime_before_ns'])
            high = now-before-(origin['continuous_ns']-origin['uptime_after_ns'])
            decrease = origin['continuous_ns']-origin['uptime_after_ns']-(now-before)
            require(item['suspend_offset_growth_lower_ns'] == low and item['suspend_offset_growth_upper_ns'] == high and
                    high <= 1000000 and decrease <= 1000000, 'suspend/ambiguous clock offset')
        previous = raw
    require(samples[0]['label'] == 'campaign_start' and samples[-1]['label'] == 'campaign_before_publication', 'campaign boundary labels')
    return samples


def snapshot(row):
    require(row['result'] == row['errno'] == 0 and row['clock_ok'] is True and
            positive(row['proc_start_abstime']) and row['proc_exit_abstime'] == 0 and
            uint(row['before_ns']) and uint(row['after_ns']) and row['after_ns'] >= row['before_ns'] and
            re.fullmatch('[0-9a-f]{32}', row['uuid_hex']) is not None and
            all(uint(row.get(k)) for k in FIELDS), 'invalid V6 snapshot')
    require(all(row[FIELDS[i+4]] <= row[FIELDS[i]] for i in range(4)), 'absolute P subset')


def transition(a, b):
    require(a['proc_start_abstime'] == b['proc_start_abstime'] and a['uuid_hex'] == b['uuid_hex'] and
            b['before_ns'] >= a['after_ns'] and all(b[k] >= a[k] for k in FIELDS), 'V6 identity/monotonicity')
    delta = {k:b[k]-a[k] for k in FIELDS}
    require(all(delta[FIELDS[i+4]] <= delta[FIELDS[i]] for i in range(4)), 'delta P subset')
    return delta


def observation(value, pid, previous, timebase):
    require(value['schema'] == 'kkt_prefix_rusage_observation_v1' and value['flavor'] == 6 and
            value['validation'] == 'pass' and type(value['pid']) is int and value['pid'] == pid and
            value['timebase_result'] == 0 and positive(value['timebase_numer']) and positive(value['timebase_denom']), 'V6 observation')
    base = (value['timebase_numer'], value['timebase_denom'])
    require(timebase is None or timebase == base, 'timebase drift')
    before, after = value['before'], value['after']; snapshot(before); snapshot(after)
    if previous is not None: transition(previous, before)
    delta = transition(before, after)
    require(delta['instructions'] > 0 and delta['cycles'] > 0, 'zero instructions/cycles')
    return delta, after, base


def metrics(totals):
    def ratio(n, d): return F(n, d) if d else None
    loads = totals['natural_edge_visits']; instructions = totals['instructions']; cycles = totals['cycles']
    ticks = totals['user_time_mach']+totals['system_time_mach']
    task_ns = F(ticks*totals['timebase_numer'], totals['timebase_denom'])
    return {'instructions_per_edge':ratio(instructions,loads), 'cycles_per_edge':ratio(cycles,loads),
            'cycles_per_instruction':ratio(cycles,instructions), 'cpu_ns_per_edge':ratio(totals['cpu_ns'],loads),
            'wall_ns_per_edge':ratio(totals['wall_ns'],loads), 'task_ns_per_edge':task_ns/loads,
            'cycles_per_cpu_ns':ratio(cycles,totals['cpu_ns']), 'cycles_per_task_ns':ratio(cycles,task_ns),
            'p_instruction_share':ratio(totals['pinstructions'],instructions),
            'p_cycle_share':ratio(totals['pcycles'],cycles),
            'p_time_share':ratio(totals['user_ptime_mach']+totals['system_ptime_mach'],ticks),
            'system_time_share':ratio(totals['system_time_mach'],ticks),
            'system_ptime_share':ratio(totals['system_ptime_mach'],totals['system_time_mach']),
            'user_ptime_share':ratio(totals['user_ptime_mach'],totals['user_time_mach']),
            'cpu_to_wall_ratio':ratio(totals['cpu_ns'],totals['wall_ns']),
            'task_minus_cpu_ns':task_ns-totals['cpu_ns']}


def put(row, name, value):
    row[name] = None if value is None else float(value)
    row[name+'_exact'] = None if value is None else str(value)


def csv_write(path, rows):
    keys = list(rows[0]); require(all(list(row) == keys for row in rows), 'CSV column drift')
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=keys); writer.writeheader(); writer.writerows(rows)


def receipt_check(capture, command, summary, clock_samples, previous_finish):
    label=command['label'];prefix=capture/'children'/label
    receipt=read(prefix.with_suffix('.json'));stdout=read(prefix.with_suffix('.stdout'),True);stderr=read(prefix.with_suffix('.stderr'),True)
    require(receipt['schema']=='kkt_continuous_owned_v1' and receipt['validation']=='pass' and
            receipt['timing_quality']=='observations_accepted' and receipt['clock_reasons']==[] and
            receipt['command']==command['argv'] and receipt['cwd']==str(ROOT) and
            type(receipt['pgid']) is int and receipt['pgid']>1 and receipt['exit_code']==0 and receipt['group_empty'] is True and receipt['native_process_may_still_be_running'] is False and
            receipt['deadline_seconds']==300 and receipt['rss_limit_bytes']==12*1024**3,'owned receipt '+label)
    require(receipt['cleanup'].get('native_exit_known') is True and receipt['cleanup'].get('group_exit_known') is True and
            receipt['cleanup'].get('native_process_may_still_be_running') is False,'cleanup proof')
    require(hashlib.sha256(stdout).hexdigest()==receipt['stdout_sha256'] and
            hashlib.sha256(stderr).hexdigest()==receipt['stderr_sha256'] and stderr==b'','output hashes/stderr')
    start,exit_time,finish=(receipt[k] for k in ('started_continuous_ns','exit_observed_continuous_ns','finished_continuous_ns'))
    require(all(uint(x) for x in (start,exit_time,finish)) and start<=exit_time<=finish and finish-start<300*10**9 and
            (previous_finish is None or start>=previous_finish),'continuous child bounds/order')
    require(receipt['campaign_origin']==clock_samples[0] and receipt['clock_policy']=={k:summary[k] for k in ('backend','campaign_budget_ns','suspend_tolerance_ns','max_bracket_ns')},'shared campaign clock origin/policy')
    indices=[]
    for sample in receipt['clock_samples']:
        require(sample==clock_samples[sample['index']] and sample['label'].startswith(label+':'),'child/campaign clock join')
        if 'child_continuous_elapsed_ns' in sample:
            require(sample['child_continuous_elapsed_ns']==sample['raw']['continuous_ns']-start and
                    0<=sample['child_continuous_elapsed_ns']<300*10**9,'child clock deadline')
        indices.append(sample['index'])
    policy=receipt['environment_policy'];require(set(policy['removed'])=={'CPATH','LIBRARY_PATH'} and
        set(EMPTY_ENV)<=set(policy['required_empty']) and all(x in (None,'') for x in policy['required_empty'].values()),'environment')
    unavailable=0;peak=0
    for sample in receipt['observations']:
        unavailable=0 if sample['validation']=='pass' else unavailable+1;require(unavailable<3,'resource observation gap')
        if sample['validation']=='pass':require(uint(sample['rss_kib']),'RSS type');peak=max(peak,sample['rss_kib']*1024)
    require(peak==receipt['peak_sampled_group_rss_bytes'] and peak<=12*1024**3,'resource cap/peak')
    return receipt,stdout,finish,indices


KERNELS = ('map_only','stream')
SIZES = tuple(2**power for power in range(14,21))
MODES = ('dense','padded')
SUM_FIELDS = ['natural_edge_visits','map_loads','degree_updates','crossing_tests','checksum_accumulations','cpu_ns','wall_ns']+FIELDS
IDENTITY_FIELDS = ['family','n','m','graph_seed','raw_components','active_components','crossing_edges','selected_count',
    'selected_fingerprint','quotient_fingerprint','input_fingerprint','topology_fingerprint','component_fingerprint','degree_fingerprint','max_edge_id']
ORIGINAL_METADATA = ROOT/'benchmark/results/causal-scaling-2026-10-24/contraction-analysis01/metadata.json'
ORIGINAL_METADATA_SHA = '6c8495befa40401bbe96480c287dd69c20adfbb7072cf686d7ef309227cd815d'


def bound_file(path, expected):
    read(path, True);require(BOUND[str(Path(path).resolve())]==expected,'bound file drift: '+str(path))


def strict_equal(value, expected):
    return type(value) is type(expected) and value == expected


def span_count(base, size, unit):
    return 1+(base%unit+size-1)//unit if size else 0


def total(rows, timebase):
    result={key:sum(row[key] for row in rows) for key in SUM_FIELDS}
    result.update(timebase_numer=timebase[0],timebase_denom=timebase[1]);return result


def compare(reference,candidate,identity):
    out=dict(identity);a,b=metrics(reference),metrics(candidate)
    for name in ('instructions_per_edge','cycles_per_edge','cycles_per_instruction','cpu_ns_per_edge','wall_ns_per_edge',
                 'task_ns_per_edge','cycles_per_cpu_ns','cycles_per_task_ns'):
        put(out,'candidate_over_reference_'+name,b[name]/a[name] if a[name] is not None and b[name] is not None and a[name] else None)
    for name in ('p_instruction_share','p_cycle_share','p_time_share','system_time_share','system_ptime_share','user_ptime_share',
                 'cycles_per_cpu_ns','cycles_per_task_ns','task_minus_cpu_ns'):
        put(out,'reference_'+name,a[name]);put(out,'candidate_'+name,b[name])
    require(F(out['candidate_over_reference_cycles_per_edge_exact']) ==
            F(out['candidate_over_reference_instructions_per_edge_exact'])*F(out['candidate_over_reference_cycles_per_instruction_exact']),
            'coherent comparison identity')
    return out


def comparisons(values,identity):
    result=[]
    def add(kind,reference,candidate,negative=False):
        result.append(compare(values[reference],values[candidate],dict(identity,comparison=kind,
            reference_kernel=reference[0],reference_mode=reference[1],candidate_kernel=candidate[0],candidate_mode=candidate[1],
            duplicated_stream_control=negative)))
    for kernel in KERNELS:add('padded_over_dense',(kernel,'dense'),(kernel,'padded'),kernel=='stream')
    for mode in MODES:
        add('stream_over_map_only',('map_only',mode),('stream',mode))
    require(len(result)==4,'comparison schedule');return result


def analyze(capture,output):
    require(capture.is_absolute() and capture.resolve()==capture and output.is_absolute() and output.resolve()==output and not output.exists(),
            'canonical completed capture/fresh output required')
    read(Path(__file__),True)
    preparation=read(HERE/'PREPARATION.json')
    require(preparation['schema']=='contraction_stream_preparation_v1','preparation schema')
    for name,digest in preparation['files'].items():bound_file(HERE/name,digest)
    for path,digest in preparation['source_sha256'].items():bound_file(path,digest)
    schedule=read(HERE/'SCHEDULE.json');held=read(HERE/'HELD_RECIPE.json');summary=read(capture/'continuous-campaign.json')
    clock_samples=verify_clock(summary);context=summary['recipe_context'];recipe_path=Path(context['recipe_path'])
    bound_file(recipe_path,context['recipe_sha256']);recipe=read(recipe_path)
    require(recipe['released'] is True and len(recipe['commands'])==42,'released42-command schedule')
    if recipe['commands']==held['commands']:order='forward';cases=schedule['children']
    elif recipe['commands']==list(reversed(held['commands'])):order='reverse';cases=list(reversed(schedule['children']))
    else:raise ValueError('neither declared complete forward nor reverse schedule')
    expected_cases={(f,n,s) for f in ('leaf_hierarchy4','leaf_shuffled4','gnm_random') for n in SIZES for s in (19000013,19000043)}
    require(len(cases)==42 and {(c['family'],c['n'],c['graph_seed']) for c in cases}==expected_cases and
            schedule['expected_call_rows']==840 and schedule['expected_warmups']==168 and schedule['expected_measured_calls']==672,'fixed fixture matrix')
    for key in ('schema','guard_sha256','entrypoint_sha256','owner_pins_sha256','campaign_seconds'):require(recipe[key]==held[key],'recipe '+key)
    require(set(recipe['native_inputs_sha256'])==set(held['native_inputs_sha256']),'input inventory')
    for path,digest in recipe['native_inputs_sha256'].items():
        require(held['native_inputs_sha256'][path] in (None,digest),'native/source pin');bound_file(path,digest)
    require(context['native_inputs_sha256']==recipe['native_inputs_sha256'],'receipt input map')
    for kind in ('helper_sha256','owner_sha256'):
        for path,digest in context[kind].items():bound_file(path,digest)
    bound_file(ORIGINAL_METADATA,ORIGINAL_METADATA_SHA)
    original_rows=read(ORIGINAL_METADATA);original={(r['family'],r['n'],r['graph_seed']):r for r in original_rows}
    historical_cases={case for case in expected_cases if case[1] in (16384,262144,1048576)}
    require(len(original_rows)==len(original)==18 and set(original)==historical_cases,'exact old18 trace subset ledger')
    calls=[];metadata=[];groups={};round_groups={};expected_files=set();clock_indices=[]
    previous_finish=None;timebase=None;geometry=None
    for index,(command,case) in enumerate(zip(recipe['commands'],cases)):
        receipt,stdout,previous_finish,indices=receipt_check(capture,command,summary,clock_samples,previous_finish);clock_indices+=indices
        expected_files.update(command['label']+suffix for suffix in ('.json','.stdout','.stderr'))
        lines=stdout.decode().splitlines();require(len(lines)==21,'one metadata plus20 calls');meta=parse(lines[0])
        family,n,seed=case['family'],case['n'],case['graph_seed'];m=n*(16 if family=='gnm_random' else 32)
        require(meta['schema']=='contraction_stream_metadata_v1' and meta['validation']=='pass' and meta['production_quotient_oracle']=='pass' and
                meta['trace_scope']=='root_first_contraction' and meta['setup_state']=='post_encode_component_read_and_zero' and
                meta['family']==family and meta['n']==n and meta['m']==m and meta['graph_seed']==seed and meta['rows']==20 and meta['rounds']==4,
                'metadata identity/scope/oracle')
        case_key=(family,n,seed)
        historical=case_key in original
        if historical:
            for key in IDENTITY_FIELDS:
                require(strict_equal(meta[key],original[case_key][key]),'original18 trace ledger '+key)
        for key in ('raw_components','active_components','crossing_edges','selected_count','selected_fingerprint','quotient_fingerprint',
                    'input_fingerprint','topology_fingerprint','component_fingerprint','degree_fingerprint','max_edge_id','map_checksum','component_from_sum','component_to_sum'):
            require(uint(meta[key]),'metadata integer '+key)
        c,x,active=meta['raw_components'],meta['crossing_edges'],meta['active_components']
        require(1<c<=n and active<=c and x<=m and meta['selected_count']==n-c and meta['max_edge_id']==m and
                ((x==0 and active==0) or (x>0 and 2<=active<=2*x)),'selected-forest/degree domain')
        a,b=meta['component_from_sum'],meta['component_to_sum'];mask=2**64-1
        require(a<=m*(c-1) and b<=m*(c-1) and meta['map_checksum']==((a*0x9e3779b97f4a7c15)^((b<<17)|(b>>47)))&mask,'map checksum sums')
        require(meta['map_backing_bytes']==64*n and all(positive(meta[k]) for k in ('edge_base','map_base','degree_base')) and
                set(meta['kernel_addresses'])==set(KERNELS) and all(positive(v) for v in meta['kernel_addresses'].values()) and
                len(set(meta['kernel_addresses'].values()))==2,'allocation/kernel metadata')
        allocations=[(meta['edge_base'],16*m),(meta['map_base'],64*n),(meta['degree_base'],4*c)]
        require(all(a+length<=b or b+other<=a for i,(a,length) in enumerate(allocations) for b,other in allocations[i+1:]),'live allocation overlap')
        geo=meta['geometry'];require(geo['compiled_arch']==geo['uname_machine']=='arm64' and geo['sysctl_proc_translated']==0 and
            geo['cache_line_bytes']==128 and geo['hw_pagesize_bytes']==geo['getpagesize_bytes']==16384 and len(geo['perflevels'])==2,'native geometry')
        for level,entry in enumerate(geo['perflevels']):
            require(entry['index']==level and all(positive(entry[k]) for k in ('l1d_bytes','l2_bytes','cpus_per_l2')),'performance-level geometry')
        require(geometry is None or geometry==geo,'geometry drift');geometry=geo
        identity_evidence='historical18_exact_join' if historical else 'new24_native_oracle_only'
        metadata.append({'child_index':index,'label':command['label'],'identity_evidence':identity_evidence,**meta});previous=None
        zero_degree_hash=(14695981039346656037*pow(1099511628211,4*c,2**64))%2**64
        for position,line in enumerate(lines[1:]):
            row=parse(line);round_index=position//4-1;kernel_slot=position%4//2;slot=position%2
            kernel_swap=1 if round_index in (1,2) else 0
            k=kernel_slot if round_index<0 else (kernel_slot+kernel_swap)%2;kernel=KERNELS[k]
            choice=slot if round_index<0 else (slot+round_index%2)%2;mode=MODES[choice];stride=1 if choice==0 else 16
            decoded=kernel=='stream';checksum=True;span=4*(stride*(n-1)+1)
            expected={'schema':'contraction_stream_call_v1','position':position,'round':round_index,'kernel_position':kernel_slot,
                'mode_position':slot,'kernel':kernel,'mode':mode,'decoded_semantic_control':decoded,'warmup':round_index<0,
                'family':family,'n':n,'m':m,'graph_seed':seed,'map_stride_ints':stride,'natural_edge_visits':m,'map_loads':0 if decoded else 2*m,
                'degree_updates':0 if checksum else 2*x,'crossing_tests':0 if checksum else m,'checksum_accumulations':2*m if checksum else 0,
                'tile_scratch_bytes':0,'expected_crossing_edges':x,'result_kind':'map_checksum' if checksum else 'crossing_count',
                'result':meta['map_checksum'] if checksum else x,'raw_components':c,'active_components':active,
                'input_fingerprint':meta['input_fingerprint'],'component_fingerprint':meta['component_fingerprint'],
                'degree_fingerprint':zero_degree_hash if checksum else meta['degree_fingerprint'],
                'edge_base':meta['edge_base'],'map_base':meta['map_base'],'degree_base':meta['degree_base'],'kernel_address':meta['kernel_addresses'][kernel],
                'edge_stride_bytes':16,'map_backing_bytes':64*n,'map_payload_bytes':4*n,'encoded_map_span_bytes':span,
                'encoded_map_span_lines':span_count(meta['map_base'],span,128),'encoded_map_span_pages':span_count(meta['map_base'],span,16384),
                'timed_map_reads_present':not decoded,'degree_payload_bytes':4*c,'degree_array_span_lines':span_count(meta['degree_base'],4*c,128),
                'degree_array_span_pages':span_count(meta['degree_base'],4*c,16384),'wall_clock':'CLOCK_MONOTONIC_RAW','oracle':'pass','validation':'pass'}
            require(set(row)==set(expected)|{'cpu_ns','wall_ns','utc_start_ns','utc_end_ns','rusage'} and
                    all(strict_equal(row[key],value) for key,value in expected.items()),'exact20-row schema/work/oracle/order')
            require(positive(row['cpu_ns']) and positive(row['wall_ns']) and uint(row['utc_start_ns']) and uint(row['utc_end_ns']) and
                    row['utc_end_ns']>=row['utc_start_ns'],'call clocks')
            delta,previous,timebase=observation(row['rusage'],receipt['pgid'],previous,timebase)
            require(receipt['started_continuous_ns']<=row['rusage']['before']['before_ns']<=row['rusage']['after']['after_ns']<=receipt['exit_observed_continuous_ns'] and
                    row['wall_ns']<=row['rusage']['after']['before_ns']-row['rusage']['before']['after_ns'],'V6/receipt envelope')
            flat={'child_index':index,'label':command['label'],'identity_evidence':identity_evidence,**{key:row[key] for key in expected if key not in ('schema','oracle','validation')},
                  'pid':receipt['pgid'],'cpu_ns':row['cpu_ns'],'wall_ns':row['wall_ns'],'utc_start_ns':row['utc_start_ns'],'utc_end_ns':row['utc_end_ns'],
                  'timebase_numer':timebase[0],'timebase_denom':timebase[1],**delta}
            for name in FIELDS:flat['before_'+name]=row['rusage']['before'][name];flat['after_'+name]=row['rusage']['after'][name]
            for name,value in metrics(flat).items():put(flat,name,value)
            calls.append(flat)
            pairkey=(kernel,mode);roundkey=(family,n,seed,round_index)
            require(pairkey not in round_groups.setdefault(roundkey,{}),'duplicate round arm');round_groups[roundkey][pairkey]=flat
            if round_index>=0:groups.setdefault((family,n,seed,kernel,mode),[]).append(flat)
    require(sorted(clock_indices)==list(range(1,len(clock_samples)-1)),'all child/campaign clocks retained')
    require({p.name for p in (capture/'children').iterdir()}==expected_files,'exact42 output triples')
    require(len(calls)==840 and sum(r['warmup'] for r in calls)==168 and len(groups)==168 and len(round_groups)==210,'complete840/168/210 matrix')
    require(sum(r['identity_evidence']=='historical18_exact_join' for r in metadata)==18 and
            sum(r['identity_evidence']=='new24_native_oracle_only' for r in metadata)==24,'identity evidence coverage')
    aggregates=[];totals={}
    for (family,n,seed,kernel,mode),rows in sorted(groups.items()):
        require(len(rows)==4 and [r['round'] for r in rows]==[0,1,2,3],'four measured rounds')
        summed=total(rows,timebase);totals.setdefault((family,n,seed),{})[(kernel,mode)]=summed
        first=rows[0]
        out={'family':family,'n':n,'m':first['m'],'graph_seed':seed,'kernel':kernel,'mode':mode,'measured_calls':4,'child_index':first['child_index'],'identity_evidence':first['identity_evidence'],
             **{key:first[key] for key in ('decoded_semantic_control','raw_components','active_components','expected_crossing_edges','result_kind','result',
                 'map_stride_ints','tile_scratch_bytes','map_backing_bytes','map_payload_bytes','encoded_map_span_bytes','encoded_map_span_lines',
                 'encoded_map_span_pages','timed_map_reads_present','degree_payload_bytes','degree_array_span_lines','degree_array_span_pages')},**summed}
        values=metrics(summed);require(values['cycles_per_edge']==values['instructions_per_edge']*values['cycles_per_instruction'],'coherent factor identity')
        for name,value in values.items():
            put(out,name,value);defined=[v for row in rows if (v:=metrics(row)[name]) is not None]
            put(out,name+'_min',min(defined) if defined else None);put(out,name+'_max',max(defined) if defined else None);out[name+'_defined_calls']=len(defined)
        aggregates.append(out)
    pairs=[];round_pairs=[]
    for (family,n,seed),values in sorted(totals.items()):
        require(set(values)=={(k,m) for k in KERNELS for m in MODES},'complete coherent arms')
        pairs+=comparisons(values,{'family':family,'n':n,'graph_seed':seed,'measured_calls_per_arm':4})
    for (family,n,seed,round_index),values in sorted(round_groups.items()):
        require(set(values)=={(k,m) for k in KERNELS for m in MODES},'complete round arms')
        round_pairs+=comparisons(values,{'family':family,'n':n,'graph_seed':seed,'round':round_index,'warmup':round_index<0})
    require(len(aggregates)==168 and len(pairs)==168 and len(round_pairs)==840,'export matrix')
    for path,digest in BOUND.items():require(sha(path)==digest,'input changed before publication')
    output.mkdir()
    for name,data in [('calls.csv',calls),('aggregates.csv',aggregates),('comparisons.csv',pairs),('round_comparisons.csv',round_pairs)]:csv_write(output/name,data)
    (output/'metadata.json').write_text(json.dumps(metadata,indent=2,sort_keys=True)+'\n')
    for path,digest in BOUND.items():require(sha(path)==digest,'input changed during publication')
    result={'schema':'contraction_stream_analysis_v1','validation':'pass','capture':str(capture),'campaign_order':order,'children':42,'calls':840,
        'warmups':168,'measured_calls':672,'aggregates':168,'comparisons':168,'round_comparisons':840,
        'historical_identity_joins':18,'new_native_oracle_inputs':24,'timing_quality':summary['timing_quality'],
        'geometry':geometry,'timebase_numer':timebase[0],'timebase_denom':timebase[1],'analysis_source_sha256':sha(Path(__file__)),
        'input_sha256':BOUND,'output_sha256':{name:sha(output/name) for name in ('calls.csv','aggregates.csv','comparisons.csv','round_comparisons.csv','metadata.json')},
        'scope':'All42 root first-contraction inputs and840 calls retained. Separate four-call coherent totals for each kernel/placement; all four declared contrasts per input and round, including stream duplicated semantic controls. Seven dyadic sizes, no campaign/seed pooling or fits.',
        'limits':'Native source validates full arrays and quotient; parser verifies retained schema/hash/identity/clock/counter arithmetic without regenerating graphs. The old18 fingerprints join a prior ledger; the new24 have consistent native-oracle records only, not an independent historical fingerprint match. Checksums are aggregate. V6 envelope includes clocks and all execution levels. Rate is not physical frequency. Ablation ratios cannot be subtracted as additive map/update latency; setup/overlap/footprints/indexing differ, and no pure-TLB/cache-level/full-solver cause is certified.'}
    (output/'analysis.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('validation','campaign_order','children','calls','warmups','measured_calls','aggregates','comparisons','round_comparisons')}))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();analyze(args.capture,args.output)


if __name__=='__main__':main()

