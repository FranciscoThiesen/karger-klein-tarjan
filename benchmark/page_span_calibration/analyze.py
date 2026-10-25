"""Strict completed-data page-span analysis, stdlib only; never launches native work."""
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
    BOUND[str(path)] = hashlib.sha256(payload).hexdigest()
    return payload if raw else parse(payload)


def uint(value): return type(value) is int and 0 <= value < 2**64


def positive(value): return uint(value) and value > 0


def verify_clock(summary):
    require(summary['schema'] == 'kkt_continuous_clock_guard_v1' and summary['validation'] == 'pass' and
            summary['timing_quality'] == 'observations_accepted' and summary['reasons'] == [] and
            summary['campaign_aborted'] is False and summary['completed_children'] == 8,
            'incomplete or timing-rejected campaign')
    require(summary['campaign_budget_ns'] == 3600*10**9 and summary['max_bracket_ns'] == 100000 and
            summary['suspend_tolerance_ns'] == 1000000, 'clock policy')
    samples = summary['samples']; require(len(samples) >= 18, 'missing campaign/child clocks')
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
    loads = totals['target_loads']; instructions = totals['instructions']; cycles = totals['cycles']
    ticks = totals['user_time_mach']+totals['system_time_mach']
    task_ns = F(ticks*totals['timebase_numer'], totals['timebase_denom'])
    return {'instructions_per_load':ratio(instructions,loads), 'cycles_per_load':ratio(cycles,loads),
            'cycles_per_instruction':ratio(cycles,instructions), 'cpu_ns_per_load':ratio(totals['cpu_ns'],loads),
            'wall_ns_per_load':ratio(totals['wall_ns'],loads), 'task_ns_per_load':task_ns/loads,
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

def mapping(vertex, mode):
    return 32*vertex if mode=='dense' else 4096*vertex+32*((17*vertex)%128)


def decode(index,mode,k):
    vertex=index//32 if mode=='dense' else index//4096
    require(uint(index) and vertex<k and mapping(vertex,mode)==index,'physical/logical head mapping')
    return vertex


def receipt_check(capture, command, summary, clock_samples, previous_finish):
    label=command['label'];prefix=capture/'children'/label
    receipt=read(prefix.with_suffix('.json'));stdout=read(prefix.with_suffix('.stdout'),True);stderr=read(prefix.with_suffix('.stderr'),True)
    require(receipt['schema']=='kkt_continuous_owned_v1' and receipt['validation']=='pass' and
            receipt['timing_quality']=='observations_accepted' and receipt['clock_reasons']==[] and
            receipt['command']==command['argv'] and receipt['cwd']==str(ROOT) and
            receipt['exit_code']==0 and receipt['group_empty'] is True and receipt['native_process_may_still_be_running'] is False and
            receipt['deadline_seconds']==300 and receipt['rss_limit_bytes']==256*1024**2,'owned receipt '+label)
    require(receipt['cleanup'].get('native_exit_known') is True and receipt['cleanup'].get('group_exit_known') is True and
            receipt['cleanup'].get('native_process_may_still_be_running') is False,'cleanup proof')
    require(hashlib.sha256(stdout).hexdigest()==receipt['stdout_sha256'] and
            hashlib.sha256(stderr).hexdigest()==receipt['stderr_sha256'] and stderr==b'','output hashes/stderr')
    start,exit_time,finish=(receipt[k] for k in ('started_continuous_ns','exit_observed_continuous_ns','finished_continuous_ns'))
    require(all(uint(x) for x in (start,exit_time,finish)) and start<=exit_time<=finish and finish-start<300*10**9 and
            (previous_finish is None or start>=previous_finish),'continuous child bounds/order')
    require(receipt['campaign_origin']==clock_samples[0],'shared campaign clock origin')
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
    require(peak==receipt['peak_sampled_group_rss_bytes'] and peak<=256*1024**2,'resource cap/peak')
    return receipt,stdout,finish,indices


def total(rows,timebase):
    result={key:sum(row[key] for row in rows) for key in ['target_loads','cpu_ns','wall_ns']+FIELDS}
    result.update(timebase_numer=timebase[0],timebase_denom=timebase[1]);return result


def paired(dense,sparse,identity):
    out=dict(identity);dm,sm=metrics(dense),metrics(sparse)
    for name in ('instructions_per_load','cycles_per_load','cycles_per_instruction','cpu_ns_per_load','wall_ns_per_load','task_ns_per_load','cycles_per_cpu_ns','cycles_per_task_ns'):
        ratio=sm[name]/dm[name] if dm[name] else None
        put(out,'sparse_over_dense_'+name,ratio)
    require(F(out['sparse_over_dense_cycles_per_load_exact'])==F(out['sparse_over_dense_instructions_per_load_exact'])*
            F(out['sparse_over_dense_cycles_per_instruction_exact']),'paired coherent factor identity')
    return out


def analyze(capture,output):
    require(capture.is_absolute() and capture.resolve()==capture and output.is_absolute() and output.resolve()==output and not output.exists(),
            'canonical complete capture/fresh output required')
    schedule=read(HERE/'SCHEDULE.json');held=read(HERE/'HELD_RECIPE.json');summary=read(capture/'continuous-campaign.json')
    clock_samples=verify_clock(summary);context=summary['recipe_context'];recipe_path=Path(context['recipe_path'])
    require(sha(recipe_path)==context['recipe_sha256'],'recipe hash');recipe=read(recipe_path)
    require(recipe['released'] is True and recipe['commands']==held['commands'] and len(recipe['commands'])==8,'exact8-command schedule')
    for key in ('schema','guard_sha256','entrypoint_sha256','owner_pins_sha256','campaign_seconds'):require(recipe[key]==held[key],'recipe '+key)
    require(set(recipe['native_inputs_sha256'])==set(held['native_inputs_sha256']),'input map')
    for path,digest in recipe['native_inputs_sha256'].items():
        require(held['native_inputs_sha256'][path] in (None,digest) and sha(path)==digest,'source/native hash drift');BOUND[path]=digest
    require(context['native_inputs_sha256']==recipe['native_inputs_sha256'],'receipt inputs')
    for kind in ('helper_sha256','owner_sha256'):
        for path,digest in context[kind].items():require(sha(path)==digest,'guard/owner drift');BOUND[path]=digest
    calls=[];metadata=[];groups={};round_groups={};expected_files=set();clock_indices=[]
    previous_finish=None;timebase=None;geometry=None
    for index,(command,case) in enumerate(zip(recipe['commands'],schedule['children'])):
        receipt,stdout,previous_finish,indices=receipt_check(capture,command,summary,clock_samples,previous_finish);clock_indices+=indices
        expected_files.update(command['label']+suffix for suffix in ('.json','.stdout','.stderr'))
        lines=stdout.decode().splitlines();require(len(lines)==11,'metadata+10 calls');meta=parse(lines[0]);k=case['active_lines']
        require(meta['schema']=='page_span_metadata_v1' and meta['validation']=='pass' and meta['seed']==case['seed'] and
                meta['active_lines']==k and meta['active_cacheline_bytes']==128*k and meta['active_word_bytes']==4*k and
                meta['backing_bytes']==128*1024**2 and positive(meta['backing_base']) and meta['backing_base']%65536==0 and
                positive(meta['kernel_address']) and meta['loads_per_call']==2**24 and meta['rows']==10 and meta['rounds']==4 and
                uint(meta['fingerprint']),'metadata identity/shape')
        geo=meta['geometry'];require(geo['compiled_arch']==geo['uname_machine']=='arm64' and geo['sysctl_proc_translated']==0 and
            geo['cache_line_bytes']==128 and geo['hw_pagesize_bytes']==geo['getpagesize_bytes']==16384 and len(geo['perflevels'])==2,'native geometry')
        for level,x in enumerate(geo['perflevels']):require(x['index']==level and all(positive(x[key]) for key in ('l1d_bytes','l2_bytes','cpus_per_l2')),'performance-level metadata')
        require(geometry is None or geometry==geo,'geometry drift');geometry=geo
        metadata.append({'child_index':index,'label':command['label'],**meta});previous=None;logical_head=None
        for position,line in enumerate(lines[1:]):
            row=parse(line);round_index=position//2-1;slot=position%2;choice=slot if round_index<0 else (slot+round_index%2)%2
            mode=['dense','sparse'][choice];loads=2**24;cycle_sum=sum(mapping(v,mode) for v in range(k))
            expected={'schema':'page_span_call_v1','position':position,'round':round_index,'mode_position':slot,'mode':mode,
                'seed':case['seed'],'active_lines':k,'active_cacheline_bytes':128*k,'active_word_bytes':4*k,
                'active_pages':k//128 if mode=='dense' else k,'address_span_bytes':mapping(k-1,mode)*4+128,
                'backing_bytes':128*1024**2,'backing_base':meta['backing_base'],'kernel_address':meta['kernel_address'],
                'target_loads':loads,'warm_touch_loads':k,'warm_touch_checksum':cycle_sum,'fingerprint':meta['fingerprint'],
                'checksum':loads//k*cycle_sum,'wall_clock':'CLOCK_MONOTONIC_RAW','oracle':'pass','validation':'pass'}
            require(all(row[key]==value for key,value in expected.items()) and row['warmup'] is (round_index<0),'call identity/oracle/schedule')
            head=decode(row['head'],mode,k);require(logical_head is None or logical_head==head,'same logical head between modes');logical_head=head
            require(row['tails']==[row['head']]+[0]*7,'full-cycle terminal head')
            require(positive(row['cpu_ns']) and positive(row['wall_ns']) and uint(row['utc_start_ns']) and uint(row['utc_end_ns']) and
                    row['utc_end_ns']>=row['utc_start_ns'],'call clocks')
            delta,previous,timebase=observation(row['rusage'],receipt['pgid'],previous,timebase)
            require(receipt['started_continuous_ns']<=row['rusage']['before']['before_ns']<=row['rusage']['after']['after_ns']<=receipt['exit_observed_continuous_ns'] and
                    row['wall_ns']<=row['rusage']['after']['before_ns']-row['rusage']['before']['after_ns'],'V6/receipt envelope')
            flat={'child_index':index,'label':command['label'],'position':position,'round':round_index,'mode_position':slot,'mode':mode,
                'warmup':round_index<0,'seed':case['seed'],'active_lines':k,'active_cacheline_bytes':128*k,'active_word_bytes':4*k,
                'active_pages':row['active_pages'],'address_span_bytes':row['address_span_bytes'],'backing_bytes':meta['backing_bytes'],
                'backing_base':meta['backing_base'],'kernel_address':meta['kernel_address'],'pid':receipt['pgid'],'target_loads':loads,
                'warm_touch_loads':k,'warm_touch_checksum':cycle_sum,'fingerprint':meta['fingerprint'],'checksum':row['checksum'],
                'physical_head':row['head'],'logical_head':head,'cpu_ns':row['cpu_ns'],'wall_ns':row['wall_ns'],
                'utc_start_ns':row['utc_start_ns'],'utc_end_ns':row['utc_end_ns'],'timebase_numer':timebase[0],'timebase_denom':timebase[1],**delta}
            for name in FIELDS:flat['before_'+name]=row['rusage']['before'][name];flat['after_'+name]=row['rusage']['after'][name]
            for name,value in metrics(flat).items():put(flat,name,value)
            calls.append(flat);round_groups.setdefault((case['seed'],k,round_index),{})[mode]=flat
            if round_index>=0:groups.setdefault((case['seed'],k,mode),[]).append(flat)
    require(sorted(clock_indices)==list(range(1,len(clock_samples)-1)),'all receipt/campaign clocks')
    require({p.name for p in (capture/'children').iterdir()}==expected_files,'exact8 output triples')
    require(len(calls)==80 and sum(row['warmup'] for row in calls)==16 and len(groups)==16 and len(round_groups)==40,'complete80/16/40 matrix')
    aggregates=[];totals={}
    for (seed,k,mode),rows in sorted(groups.items()):
        require(len(rows)==4 and [r['round'] for r in rows]==[0,1,2,3],'four measured rounds')
        summed=total(rows,timebase);totals[(seed,k,mode)]=summed
        out={'seed':seed,'active_lines':k,'active_cacheline_bytes':128*k,'mode':mode,'active_pages':k//128 if mode=='dense' else k,
             'address_span_bytes':mapping(k-1,mode)*4+128,'backing_bytes':128*1024**2,'measured_calls':4,'child_index':rows[0]['child_index'],**summed}
        values=metrics(summed);require(values['cycles_per_load']==values['instructions_per_load']*values['cycles_per_instruction'],'coherent factor identity')
        for name,value in values.items():
            put(out,name,value);items=[metrics(r)[name] for r in rows];defined=[x for x in items if x is not None]
            put(out,name+'_min',min(defined) if defined else None);put(out,name+'_max',max(defined) if defined else None);out[name+'_defined_calls']=len(defined)
        aggregates.append(out)
    pairs=[]
    for seed,k in sorted({(s,k) for s,k,_ in totals}):
        pairs.append(paired(totals[(seed,k,'dense')],totals[(seed,k,'sparse')],{'seed':seed,'active_lines':k,'active_cacheline_bytes':128*k,'measured_calls_per_mode':4}))
    round_pairs=[]
    for (seed,k,round_index),modes in sorted(round_groups.items()):
        require(set(modes)=={'dense','sparse'},'complete round pair')
        round_pairs.append(paired(modes['dense'],modes['sparse'],{'seed':seed,'active_lines':k,'round':round_index,'warmup':round_index<0}))
    output.mkdir()
    for name,rows in [('calls.csv',calls),('aggregates.csv',aggregates),('pairs.csv',pairs),('round_pairs.csv',round_pairs)]:csv_write(output/name,rows)
    (output/'metadata.json').write_text(json.dumps(metadata,indent=2,sort_keys=True)+'\n')
    result={'schema':'page_span_analysis_v1','validation':'pass','capture':str(capture),'children':8,'calls':80,'warmups':16,'measured_calls':64,
        'aggregates':16,'pairs':8,'round_pairs':40,'timing_quality':summary['timing_quality'],'geometry':geometry,
        'timebase_numer':timebase[0],'timebase_denom':timebase[1],'analysis_source_sha256':sha(Path(__file__)),'input_sha256':BOUND,
        'output_sha256':{name:sha(output/name) for name in ('calls.csv','aggregates.csv','pairs.csv','round_pairs.csv','metadata.json')},
        'scope':'All calls including warmups retained; four-round coherent totals per seed/K/mode; sparse/dense ratios. No seed pooling, outlier removal, fits, CI, physical-frequency or pure-TLB claim.'}
    (output/'analysis.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('validation','children','calls','warmups','measured_calls','aggregates','pairs','round_pairs')}))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();analyze(args.capture,args.output)


if __name__=='__main__':main()
