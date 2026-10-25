"""Strict, read-only completed memory-calibration analysis; stdlib only, no launches."""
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
KERNELS = ['chase1', 'chase8', 'indexed8', 'scan8']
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
            summary['campaign_aborted'] is False and summary['completed_children'] == 30,
            'incomplete or timing-rejected campaign')
    require(summary['campaign_budget_ns'] == 7200*10**9 and summary['max_bracket_ns'] == 100000 and
            summary['suspend_tolerance_ns'] == 1000000, 'clock policy')
    samples = summary['samples']; require(len(samples) >= 62, 'missing campaign/child clocks')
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


def analyze(capture, output):
    require(capture.is_absolute() and capture.resolve() == capture and output.is_absolute() and
            output.resolve() == output and not output.exists(), 'canonical complete capture/fresh output required')
    schedule = read(HERE/'SCHEDULE.json'); held = read(HERE/'HELD_RECIPE.json')
    summary = read(capture/'continuous-campaign.json'); clock_samples = verify_clock(summary)
    context = summary['recipe_context']; recipe_path = Path(context['recipe_path'])
    require(sha(recipe_path) == context['recipe_sha256'], 'recipe hash')
    recipe = read(recipe_path); require(recipe['released'] is True and recipe['commands'] == held['commands'], 'exact frozen schedule')
    for key in ('schema','guard_sha256','entrypoint_sha256','owner_pins_sha256','campaign_seconds'):
        require(recipe[key] == held[key], 'recipe binding '+key)
    require(set(recipe['native_inputs_sha256']) == set(held['native_inputs_sha256']), 'input inventory')
    for path, digest in recipe['native_inputs_sha256'].items():
        require(held['native_inputs_sha256'][path] in (None,digest) and sha(path) == digest, 'native/source input drift')
        BOUND[path] = digest
    require(context['native_inputs_sha256'] == recipe['native_inputs_sha256'], 'receipt input map')
    for mapping in ('helper_sha256','owner_sha256'):
        for path, digest in context[mapping].items():
            require(sha(path) == digest, 'guard/owner input drift'); BOUND[path] = digest
    raw_calls=[]; metadata=[]; groups={}; expected_files=set(); previous_finish=None; global_timebase=None; global_geometry=None
    receipt_clock_indices=[]
    for index,(command,case) in enumerate(zip(recipe['commands'],schedule['children'])):
        label=command['label']; prefix=capture/'children'/label
        receipt=read(prefix.with_suffix('.json')); stdout=read(prefix.with_suffix('.stdout'),True); stderr=read(prefix.with_suffix('.stderr'),True)
        expected_files.update(label+suffix for suffix in ('.json','.stdout','.stderr'))
        require(receipt['schema']=='kkt_continuous_owned_v1' and receipt['validation']=='pass' and
                receipt['timing_quality']=='observations_accepted' and receipt['clock_reasons']==[] and
                receipt['command']==command['argv'] and receipt['cwd']==str(ROOT) and
                receipt['exit_code']==0 and receipt['group_empty'] is True and receipt['native_process_may_still_be_running'] is False and
                receipt['deadline_seconds']==300 and receipt['rss_limit_bytes']==256*1024**2, 'owned receipt '+label)
        require(receipt['cleanup'].get('native_exit_known') is True and receipt['cleanup'].get('group_exit_known') is True and
                receipt['cleanup'].get('native_process_may_still_be_running') is False, 'cleanup proof')
        require(hashlib.sha256(stdout).hexdigest()==receipt['stdout_sha256'] and
                hashlib.sha256(stderr).hexdigest()==receipt['stderr_sha256'] and stderr==b'', 'retained output hash/stderr')
        start,exit_time,finish=(receipt[k] for k in ('started_continuous_ns','exit_observed_continuous_ns','finished_continuous_ns'))
        require(all(uint(x) for x in (start,exit_time,finish)) and start<=exit_time<=finish and finish-start<300*10**9 and
                (previous_finish is None or start>=previous_finish), 'continuous receipt deadline/order')
        previous_finish=finish
        require(receipt['campaign_origin']==clock_samples[0], 'shared campaign origin')
        for sample in receipt['clock_samples']:
            require(sample==clock_samples[sample['index']] and sample['label'].startswith(label+':'), 'child/campaign clock join')
            if 'child_continuous_elapsed_ns' in sample:
                require(sample['child_continuous_elapsed_ns']==sample['raw']['continuous_ns']-start and
                        0<=sample['child_continuous_elapsed_ns']<300*10**9, 'child clock deadline')
            receipt_clock_indices.append(sample['index'])
        policy=receipt['environment_policy']; require(set(policy['removed'])=={'CPATH','LIBRARY_PATH'} and
            set(EMPTY_ENV)<=set(policy['required_empty']) and all(x in (None,'') for x in policy['required_empty'].values()), 'environment')
        unavailable=0; peak=0
        for sample in receipt['observations']:
            unavailable=0 if sample['validation']=='pass' else unavailable+1
            require(unavailable<3,'resource observation gap')
            if sample['validation']=='pass':
                require(uint(sample['rss_kib']), 'resource RSS type'); peak=max(peak,sample['rss_kib']*1024)
        require(peak==receipt['peak_sampled_group_rss_bytes'] and peak<=256*1024**2,'resource cap/peak')
        lines=stdout.decode().splitlines(); require(len(lines)==21,'metadata+20 calls')
        meta=parse(lines[0]); n=case['bytes']//4; loads=case['loads']; checksum=loads*(n-1)//2
        require(meta['schema']=='memory_calibration_metadata_v1' and meta['validation']=='pass' and
                meta['bytes']==case['bytes'] and meta['elements']==n and meta['seed']==case['seed'] and
                meta['loads_per_call']==loads==2**24 and meta['rounds']==4 and meta['rows']==20 and
                meta['allocation_alignment']==65536 and meta['owned_array_peak_bytes']==2*case['bytes']+((n+63)//64)*8 and
                positive(meta['target_base']) and positive(meta['index_base']) and meta['target_base']%65536==meta['index_base']%65536==0 and
                abs(meta['target_base']-meta['index_base'])>=case['bytes'] and uint(meta['fingerprint']), 'metadata/oracle geometry')
        geometry=meta['geometry']; require(geometry['compiled_arch']==geometry['uname_machine']=='arm64' and geometry['sysctl_proc_translated']==0 and
                positive(geometry['cache_line_bytes']) and positive(geometry['getpagesize_bytes']) and
                geometry['getpagesize_bytes']==geometry['hw_pagesize_bytes'] and
                65536%geometry['cache_line_bytes']==65536%geometry['getpagesize_bytes']==0,'native geometry')
        require(len(geometry['perflevels'])==2,'performance-level geometry')
        for level,entry in enumerate(geometry['perflevels']):
            require(entry['index']==level and type(entry['name']) is str and entry['name'] and
                    all(positive(entry[k]) for k in ('l1d_bytes','l2_bytes','cpus_per_l2')), 'cache-level geometry')
        require(global_geometry is None or global_geometry==geometry,'geometry drift'); global_geometry=geometry
        metadata.append({'child_index':index,'label':label,**meta}); previous=None; tails_by_kernel={}
        for position,line in enumerate(lines[1:]):
            row=parse(line); round_index=position//4-1; slot=position%4; k=slot if round_index<0 else (round_index+slot)%4
            require(row['schema']=='memory_calibration_call_v1' and row['validation']==row['oracle']=='pass' and
                    row['position']==position and row['round']==round_index and row['kernel_position']==slot and
                    row['kernel']==KERNELS[k] and row['warmup'] is (round_index<0), 'call chronology/oracle')
            for key,expected in {'bytes':case['bytes'],'elements':n,'seed':case['seed'],'target_loads':loads,'index_loads':loads if k==2 else 0,
                  'unique_target_elements':n,'active_target_bytes':case['bytes'],'active_index_bytes':case['bytes'] if k==2 else 0,
                  'fingerprint':meta['fingerprint'],'setup_checksum':n*(n-1),'checksum':checksum,'wall_clock':'CLOCK_MONOTONIC_RAW'}.items():
                require(row[key]==expected,'call field '+key)
            require(positive(row['wall_ns']) and positive(row['cpu_ns']) and uint(row['utc_start_ns']) and
                    uint(row['utc_end_ns']) and row['utc_end_ns']>=row['utc_start_ns'],'call clocks')
            tails=row['tails'];require(len(tails)==8 and all(uint(x) and x<n for x in tails),'terminal head bounds')
            require((k!=0 or tails[1:]==[0]*7) and (k<2 or tails==[0]*8) and (k!=1 or len(set(tails))==8),'terminal head shape')
            require(k not in tails_by_kernel or tails_by_kernel[k]==tails,'terminal oracle consistency');tails_by_kernel[k]=tails
            delta,previous,global_timebase=observation(row['rusage'],receipt['pgid'],previous,global_timebase)
            require(start<=row['rusage']['before']['before_ns']<=row['rusage']['after']['after_ns']<=exit_time and
                    row['wall_ns']<=row['rusage']['after']['before_ns']-row['rusage']['before']['after_ns'],'V6 envelope/receipt join')
            flat={'child_index':index,'label':label,'position':position,'kernel':KERNELS[k],'round':round_index,'kernel_position':slot,
                  'warmup':round_index<0,'bytes':case['bytes'],'elements':n,'seed':case['seed'],'pid':receipt['pgid'],
                  'target_loads':loads,'index_loads':row['index_loads'],'active_target_bytes':case['bytes'],'active_index_bytes':row['active_index_bytes'],
                  'fingerprint':meta['fingerprint'],'checksum':row['checksum'],'tails_json':json.dumps(tails,separators=(',',':')),
                  'cpu_ns':row['cpu_ns'],'wall_ns':row['wall_ns'],'utc_start_ns':row['utc_start_ns'],'utc_end_ns':row['utc_end_ns'],
                  'timebase_numer':global_timebase[0],'timebase_denom':global_timebase[1],**delta}
            for name in FIELDS:
                flat['before_'+name]=row['rusage']['before'][name];flat['after_'+name]=row['rusage']['after'][name]
            for name,value in metrics(flat).items():put(flat,name,value)
            raw_calls.append(flat)
            if round_index>=0:groups.setdefault((case['seed'],case['bytes'],KERNELS[k]),[]).append(flat)
    require(sorted(receipt_clock_indices)==list(range(1,len(clock_samples)-1)), 'all child clock samples retained')
    require({p.name for p in (capture/'children').iterdir()}==expected_files,'exact30 child output inventory')
    require(len(raw_calls)==600 and sum(x['warmup'] for x in raw_calls)==120 and len(groups)==120,'complete call matrix')
    aggregates=[]
    for (seed,size,kernel),rows in sorted(groups.items()):
        require(len(rows)==4 and [x['round'] for x in rows]==[0,1,2,3],'four measured rounds')
        total={key:sum(row[key] for row in rows) for key in ['target_loads','index_loads','cpu_ns','wall_ns']+FIELDS}
        total.update(timebase_numer=global_timebase[0],timebase_denom=global_timebase[1])
        out={'seed':seed,'bytes':size,'elements':size//4,'kernel':kernel,'measured_calls':4,'child_index':rows[0]['child_index'],**total}
        coherent=metrics(total)
        require(coherent['cycles_per_load']==coherent['instructions_per_load']*coherent['cycles_per_instruction'],'coherent factor identity')
        for name,value in coherent.items():
            put(out,name,value);values=[metrics(row)[name] for row in rows];defined=[x for x in values if x is not None]
            put(out,name+'_min',min(defined) if defined else None);put(out,name+'_max',max(defined) if defined else None)
            out[name+'_defined_calls']=len(defined)
        aggregates.append(out)
    output.mkdir()
    csv_write(output/'calls.csv',raw_calls);csv_write(output/'aggregates.csv',aggregates)
    (output/'metadata.json').write_text(json.dumps(metadata,indent=2,sort_keys=True)+'\n')
    result={'schema':'memory_calibration_analysis_v1','validation':'pass','capture':str(capture),'timing_quality':summary['timing_quality'],
            'children':30,'metadata_rows':30,'calls':600,'warmups':120,'measured_calls':480,'aggregates':120,
            'geometry':global_geometry,'timebase_numer':global_timebase[0],'timebase_denom':global_timebase[1],
            'analysis_source_sha256':sha(Path(__file__)),'input_sha256':BOUND,
            'output_sha256':{name:sha(output/name) for name in ('calls.csv','aggregates.csv','metadata.json')},
            'scope':'All rows retained; aggregates use four measured calls per seed/size/kernel. Fractions are exact; no seed pooling, outlier removal, fit or CI.',
            'counter_scope':'V6 task/all execution levels and wider clock envelope. cycles/CPU_ns is a counted ratio, not measured physical frequency. system_time_share uses raw time ticks; V6 does not split instruction/cycle counts by user versus kernel.'}
    (output/'analysis.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('validation','children','calls','warmups','measured_calls','aggregates')}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',required=True,type=Path);parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();analyze(args.capture,args.output)


if __name__=='__main__':main()
