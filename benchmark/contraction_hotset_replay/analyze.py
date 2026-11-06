"""Validate a complete fourteen-child hotset replay and export unpooled arithmetic."""
from __future__ import annotations
import argparse, csv, hashlib, json, math
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OWNER_ROOT=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds')
SIZES=[2**i for i in range(14,21)]
SEEDS=[19000013,19000043]
FIELDS=('user_time_mach','system_time_mach','instructions','cycles','user_ptime_mach','system_ptime_mach','pinstructions','pcycles')
def need(ok,why):
    if not ok:raise ValueError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):
    def pairs(items):
        d={}
        for k,v in items:need(k not in d,'duplicate JSON key');d[k]=v
        return d
    return json.loads(Path(p).read_text(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def emit_csv(path,rows):
    need(bool(rows),'empty CSV')
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def analyze(capture):
    campaign=read(capture/'continuous-campaign.json')
    need(campaign['schema']=='kkt_continuous_clock_guard_v1' and campaign['validation']=='pass' and not campaign['campaign_aborted'] and campaign['timing_quality']=='observations_accepted' and campaign['completed_children']==14 and not campaign['reasons'],'campaign rejected/incomplete')
    need(all(x['validation']=='pass' for x in campaign['samples']),'invalid continuous sample')
    context=campaign['recipe_context'];recipe_path=Path(context['recipe_path']);need(sha(recipe_path)==context['recipe_sha256'],'recipe hash')
    recipe=read(recipe_path);need(recipe['released'] is True and len(recipe['commands'])==14,'recipe commands')
    need(recipe['native_inputs_sha256']==context['native_inputs_sha256'],'recipe input bindings')
    for group in ('native_inputs_sha256','helper_sha256','owner_sha256'):
        for p,h in context[group].items():need(sha(p)==h,'bound input drift: '+p)
    metadata=[];calls=[];input_hashes={str(recipe_path):sha(recipe_path),str(capture/'continuous-campaign.json'):sha(capture/'continuous-campaign.json')};seen=set()
    # Existing source-identical traces supply all fourteen input identities.
    old=read(OWNER_ROOT/'benchmark/results/contraction-stream-2026-11-01/analysis-forward01/metadata.json')
    if isinstance(old,dict):old=old.get('records',old.get('metadata',old))
    old_by={(int(x['n']),int(x['graph_seed'])):x for x in old if x['family']=='leaf_hierarchy4'}
    for command in recipe['commands']:
        label=command['label'];folder=capture/'children'
        rp=folder/(label+'.json');sp=folder/(label+'.stdout');ep=folder/(label+'.stderr')
        receipt=read(rp)
        need(receipt['schema']=='kkt_continuous_owned_v1' and receipt['command']==command['argv'] and receipt['cwd']==str(OWNER_ROOT),'receipt command/cwd')
        need(receipt['validation']=='pass' and receipt['exit_code']==0 and receipt['group_empty'] is True and receipt['native_process_may_still_be_running'] is False and receipt['timing_quality']=='observations_accepted' and not receipt['clock_reasons'],'child failure')
        need(receipt['deadline_seconds']==300 and receipt['rss_limit_bytes']==12*1024**3 and receipt['peak_sampled_group_rss_bytes']<=12*1024**3,'child bounds')
        need(receipt['cleanup']['native_process_may_still_be_running'] is False,'child cleanup')
        need(sha(sp)==receipt['stdout_sha256'] and sha(ep)==receipt['stderr_sha256'] and ep.read_bytes()==b'','child stream hash/stderr')
        for p in (rp,sp,ep):input_hashes[str(p)]=sha(p)
        records=[json.loads(line) for line in sp.read_text().splitlines()]
        need(len(records)==21,'expected metadata plus twenty calls')
        meta=records[0];n=meta['n'];seed=meta['graph_seed'];key=n,seed
        need(meta['schema']=='contraction_hotset_metadata_v1' and meta['validation']=='pass' and meta['production_quotient_oracle']=='pass','metadata oracle')
        need(n in SIZES and seed in SEEDS and key not in seen and meta['family']=='leaf_hierarchy4','fixture matrix');seen.add(key)
        need(meta['m']==32*n and meta['hot_vertices']==n//4 and meta['hot_map_loads']==253*n//4 and meta['total_map_loads']==64*n,'hot incidence')
        need(meta['rows']==20 and meta['rounds']==4 and meta['map_backing_bytes']==4*n,'metadata count/span')
        need(meta['geometry']['cache_line_bytes']==128 and meta['geometry']['getpagesize_bytes']==16384 and meta['geometry']['sysctl_proc_translated']==0,'native geometry')
        reference=old_by[key]
        for k in ('input_fingerprint','topology_fingerprint','component_fingerprint','degree_fingerprint','selected_fingerprint','quotient_fingerprint','raw_components','active_components','crossing_edges','selected_count'):
            need(str(meta[k])==str(reference[k]),'old trace identity: '+k)
        metadata.append(meta)
        previous_after=None
        for position,row in enumerate(records[1:]):
            round_=(position//4)-1;ks=(position%4)//2;ms=position%2
            ki=ks if round_<0 else (ks+(round_ in (1,2)))%2
            mi=ms if round_<0 else (ms+round_%2)%2
            kernel=('map_only','stream')[ki];mode=('original','packed')[mi]
            need(row['schema']=='contraction_hotset_call_v1' and row['validation']=='pass' and row['oracle']=='pass','call oracle')
            need((row['position'],row['round'],row['kernel_position'],row['mode_position'],row['kernel'],row['mode'],row['warmup'])==(position,round_,ks,ms,kernel,mode,round_<0),'ABBA schedule')
            for k in ('n','m','graph_seed','input_fingerprint','component_fingerprint','edge_base','map_base','degree_base','map_backing_bytes','hot_vertices','hot_map_loads'):
                need(row[k]==meta[k],'call metadata identity: '+k)
            need(row['kernel_address']==meta['kernel_addresses'][kernel] and row['result']==meta['map_checksum'],'kernel/result identity')
            need(row['decoded_semantic_control']==(kernel=='stream') and row['timed_map_reads_present']==(kernel=='map_only'),'arm semantics')
            need(row['map_loads']==(64*n if kernel=='map_only' else 0) and row['checksum_accumulations']==64*n and row['natural_edge_visits']==32*n and row['degree_updates']==row['crossing_tests']==0,'logical counts')
            need(row['edge_stride_bytes']==16 and row['map_payload_bytes']==4*n and row['hot_occupied_lines']*128>=n and row['hot_occupied_pages']*16384>=n,'footprint counts')
            need(row['hot_span_bytes']==row['hot_last_address']-row['hot_first_address']+4 and row['map_base']<=row['hot_first_address']<=row['hot_last_address']<row['map_base']+4*n,'hot address span')
            if mode=='packed':need(row['hot_first_address']==row['map_base'] and row['hot_span_bytes']==n,'packed hot prefix')
            obs=row['rusage'];a=obs['before'];b=obs['after'];need(obs['validation']=='pass' and obs['flavor']==6,'counter type')
            need(a['result']==b['result']==a['errno']==b['errno']==0 and a['clock_ok'] and b['clock_ok'],'counter syscall')
            need(a['proc_start_abstime']==b['proc_start_abstime']>0 and a['proc_exit_abstime']==b['proc_exit_abstime']==0 and a['uuid_hex']==b['uuid_hex'],'process identity')
            need(a['before_ns']<=a['after_ns']<=b['before_ns']<=b['after_ns'],'counter clock order')
            delta={f:b[f]-a[f] for f in FIELDS};need(all(v>=0 for v in delta.values()) and delta['instructions']>0 and delta['cycles']>0,'counter delta')
            for f,pf in zip(FIELDS[:4],FIELDS[4:]):need(delta[pf]<=delta[f],'P subset')
            if previous_after:
                need(a['before_ns']>=previous_after['after_ns'] and all(a[f]>=previous_after[f] for f in FIELDS),'cross-call counter order')
            previous_after=b
            need(row['wall_ns']>0 and row['cpu_ns']>0 and row['utc_end_ns']>=row['utc_start_ns'],'clock delta')
            out={k:row[k] for k in ('n','m','graph_seed','round','position','kernel','mode','warmup','cpu_ns','wall_ns','hot_occupied_lines','hot_occupied_pages','hot_span_bytes')}
            out.update(delta);out['p_instruction_share']=delta['pinstructions']/delta['instructions'];out['p_cycle_share']=delta['pcycles']/delta['cycles']
            out['kernel_time_share']=delta['system_time_mach']/max(1,delta['user_time_mach']+delta['system_time_mach'])
            calls.append(out)
    need(seen=={(n,s) for n in SIZES for s in SEEDS},'incomplete matrix')
    need(len(calls)==280 and sum(x['warmup'] for x in calls)==56,'call totals')
    groups=defaultdict(list)
    for c in calls:
        if not c['warmup']:groups[c['n'],c['graph_seed'],c['kernel'],c['mode']].append(c)
    aggregates=[];lookup={};metrics=('cpu_ns','wall_ns','instructions','cycles')
    for key,rows in sorted(groups.items()):
        n,s,k,m=key;need(len(rows)==4 and {r['round'] for r in rows}==set(range(4)),'aggregate rounds')
        out=dict(n=n,graph_seed=s,kernel=k,mode=m,m=32*n,rounds=4)
        for metric in metrics:
            out[metric+'_per_edge']=sum(r[metric] for r in rows)/(4*32*n)
            out[metric+'_per_edge_min']=min(r[metric]/(32*n) for r in rows)
            out[metric+'_per_edge_max']=max(r[metric]/(32*n) for r in rows)
        out['hot_occupied_lines']=rows[0]['hot_occupied_lines'];out['hot_occupied_pages']=rows[0]['hot_occupied_pages']
        out['p_instruction_share']=sum(r['pinstructions'] for r in rows)/sum(r['instructions'] for r in rows)
        out['p_cycle_share']=sum(r['pcycles'] for r in rows)/sum(r['cycles'] for r in rows)
        aggregates.append(out);lookup[key]=out
    pairs=[];growth=[]
    for n in SIZES:
        for s in SEEDS:
            for k in ('map_only','stream'):
                a=lookup[n,s,k,'original'];b=lookup[n,s,k,'packed']
                out=dict(n=n,graph_seed=s,kernel=k)
                for metric in metrics:out[metric+'_packed_over_original']=b[metric+'_per_edge']/a[metric+'_per_edge']
                out['hot_line_ratio']=b['hot_occupied_lines']/a['hot_occupied_lines'];out['hot_page_ratio']=b['hot_occupied_pages']/a['hot_occupied_pages'];pairs.append(out)
    for s in SEEDS:
        for k in ('map_only','stream'):
            for mode in ('original','packed'):
                for low,high in zip(SIZES,SIZES[1:]):
                    a=lookup[low,s,k,mode];b=lookup[high,s,k,mode]
                    out=dict(graph_seed=s,kernel=k,mode=mode,n_low=low,n_high=high)
                    for metric in metrics:out[metric+'_per_edge_growth']=b[metric+'_per_edge']/a[metric+'_per_edge']
                    growth.append(out)
    return dict(validation='pass',scope='First-contraction map-locality intervention; no cache/TLB event attribution or production speedup',counts=dict(children=14,calls=280,warmups=56,measured=224),capture=str(capture),input_sha256=input_hashes,analyzer_sha256=sha(__file__)),metadata,calls,aggregates,pairs,growth

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    need(not args.output.exists(),'fresh output required')
    summary,metadata,calls,aggregates,pairs,growth=analyze(args.capture.resolve())
    args.output.mkdir(parents=True)
    (args.output/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
    for name,rows in [('calls',calls),('aggregates',aggregates),('pairs',pairs),('growth',growth)]:emit_csv(args.output/(name+'.csv'),rows)
    summary['output_sha256']={p.name:sha(p) for p in args.output.iterdir()}
    (args.output/'analysis.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({'validation':'pass','counts':summary['counts'],'output':str(args.output)}))
if __name__=='__main__':main()
