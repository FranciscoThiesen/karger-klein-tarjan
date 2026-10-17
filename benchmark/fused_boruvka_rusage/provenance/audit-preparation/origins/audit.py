"""One completed-capture arithmetic audit; no experiment imports or native calls."""
from pathlib import Path
from fractions import Fraction as F
import csv,hashlib,io,json

OUT=Path(__file__).resolve().parent
SOURCE=Path('/private/tmp/kkt-colocated-stable-base-rusage-analysis01')
CAPTURE=Path('/private/tmp/kkt-colocated-stable-base-rusage-capture01/capture.json')
CAPTURE_SHA = '5b983662796a66c3d2290bbcf0460e206fedbba2f7d2ca12663e336d8bfff7de'  # Bind only after complete capture and strict analysis.
ANALYSIS_SHA = 'de676f3a7e3421fa41a04fbc190942ec47371bf99ace79248d6469176bdd3c58'  # No active/partial result reads.
POLICIES=('reference','stable_base')
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
SEEDS=(19000013,19000043)
SIZES=(1024,16384,262144,1048576)
IDENTITY=('family','n','m','graph_seed','sampling_seed','input_fingerprint','topology_fingerprint')
COUNTERS=('instructions','cycles','pinstructions','pcycles','user_time_mach','system_time_mach','user_ptime_mach','system_ptime_mach')
METRICS=('instructions_per_N','cycles_per_N','cycles_per_instruction','p_instruction_share','p_cycle_share','p_time_share','user_tick_share','kernel_tick_share','kernel_over_user_ticks','cpu_over_wall','wall_ns_per_N','cpu_ns_per_N')
BIND={}
def ensure(x,why):
    if not x:raise ValueError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p,h=None):
    p=Path(p).resolve();b=p.read_bytes();d=hashlib.sha256(b).hexdigest()
    ensure(h is None or d==h,'hash '+str(p));ensure(str(p) not in BIND or BIND[str(p)]==d,'changed '+str(p));BIND[str(p)]=d
    return b

def strict(b):
    def pairs(items):
        d={}
        for k,v in items:ensure(k not in d,'duplicate key');d[k]=v
        return d
    def invalid(x):raise ValueError(x)
    return json.loads(b,object_pairs_hook=pairs,parse_constant=invalid)
def js(p,h=None):return strict(read(p,h))
def uint(x):return type(x)is int and 0<=x<2**64
def rat(a,b):return F(a,b) if b else None
def ascell(x):return '' if x is None else str(x)
def pairs(row,name,x):row[name+'_exact']=None if x is None else str(x);row[name+'_decimal']=None if x is None else float(x)
def metric(d,N,count):
    numerators=(d['instructions'],d['cycles'],d['cycles'],d['pinstructions'],d['pcycles'],d['user_ptime_mach']+d['system_ptime_mach'],d['user_time_mach'],d['system_time_mach'],d['system_time_mach'],d['cpu_ns'],d['wall_ns'],d['cpu_ns'])
    tick=d['user_time_mach']+d['system_time_mach']
    denominators=(count*N,count*N,d['instructions'],d['instructions'],d['cycles'],tick,tick,tick,d['user_time_mach'],d['wall_ns'],count*N,count*N)
    result={name:rat(a,b) for name,a,b in zip(METRICS,numerators,denominators)}
    ensure(result['cycles_per_N']==result['instructions_per_N']*result['cycles_per_instruction'],'factor identity')
    return result

def main():
    read(__file__)
    ensure(all(type(h) is str and len(h)==64 for h in (CAPTURE_SHA, ANALYSIS_SHA)), 'pending completed capture/analysis binding')
    info=js(SOURCE/'analysis.json',ANALYSIS_SHA);cap=js(CAPTURE,CAPTURE_SHA)
    ensure(info['validation']==cap['validation']=='pass' and len(cap['captures'])==48 and info['schema']=='kkt_colocated_stable_base_rusage_arithmetic_v1' and cap['schema']=='kkt_colocated_stable_base_rusage_capture_v1','completed matrix')
    ensure(info['reference_policy']=='current_colocated_vector_reference' and info['candidate_policy']=='stable_base' and cap['declaration']['reference_policy']=='current_colocated_vector_reference' and cap['declaration']['candidate_policy']=='stable_base','current co-located/stable-base policy scope')
    for p,h in info['input_sha256'].items():read(p,h)
    for p,h in cap['host_context_sha256'].items():read(p,h)
    cases=[dict(family=f,n=n,graph_seed=g,sampling_seed=3001) for i,g in enumerate(SEEDS) for n in (SIZES if i==0 else SIZES[::-1]) for f in FAMILIES]
    schedule=[dict(case_index=i,case=c,policy=policy,order='AB' if i%2==0 else 'BA',position=position) for i,c in enumerate(cases) for position,policy in enumerate(POLICIES if i%2==0 else POLICIES[::-1])]
    ensure(cap['declaration']['schedule']==schedule and cap['declaration']['rows']==144 and cap['declaration']['warmup_rows']==48 and cap['declaration']['retained_rows']==96,'fixed declaration')
    ensure(cap['owned_groups_empty']is True and cap['native_process_may_still_be_running']is False,'complete owned capture')
    calls=[];summaries=[]
    for launch,(scheduled,item) in enumerate(zip(schedule,cap['captures'])):
        case=scheduled['case'];index=scheduled['case_index'];policy=scheduled['policy']
        ensure(type(item['index'])is int and item['index']==launch and all(type(item[k])is type(v) and item[k]==v for k,v in scheduled.items()),'input/policy schedule')
        receipt=js(item['receipt'],cap['bound_sha256'][item['receipt']]);raw=read(item['stdout'],item['stdout_sha256'])
        ensure(hashlib.sha256(raw).hexdigest()==receipt['stdout_sha256']==cap['bound_sha256'][item['stdout']],'raw joins')
        ensure(type(receipt['exit_code'])is int and receipt['exit_code']==0 and receipt['validation']=='pass','child result')
        ensure(read(Path(item['stdout']).with_suffix('.stderr'),receipt['stderr_sha256'])==b'','stderr')
        values=[strict(x) for x in raw.splitlines()];ensure(len(values)==3,'three calls')
        previous=None;group=[]
        for rep,value in enumerate(values):
            ensure(value['schema']=='kkt_scaling_diagnostic_v1' and value['validation']=='pass','row status')
            ensure(all(type(value[k])is type(v) and value[k]==v for k,v in case.items()),'typed input')
            ensure(value['m']==value['n']*(16 if value['family']=='gnm_random' else 32),'density')
            ensure(type(value['repetition'])is int and value['repetition']==rep and value['warmup'] is (rep==0),'call role')
            o=value['rusage'];a,b=o['before'],o['after'];ensure(o['validation']=='pass' and o['flavor']==6 and type(o['pid'])is int and o['pid']==receipt['pgid'],'observed PID')
            ensure(type(o['timebase_result'])is int and o['timebase_result']==0 and all(type(o[k])is int and 0<o[k]<2**32 for k in ('timebase_numer','timebase_denom')),'timebase')
            for s in (a,b):
                ensure(type(s['result'])is int and s['result']==0 and type(s['errno'])is int and s['errno']==0 and s['clock_ok']is True,'API status')
                ensure(all(uint(s[k]) for k in COUNTERS+('before_ns','after_ns','proc_start_abstime','proc_exit_abstime')),'raw uint')
                ensure(0<s['before_ns']<=s['after_ns'] and s['proc_start_abstime']>0 and s['proc_exit_abstime']==0,'live identity')
                ensure(all(s[p]<=s[t] for p,t in zip(COUNTERS[2:4]+COUNTERS[6:8],COUNTERS[:2]+COUNTERS[4:6])),'P total')
            ensure(a['uuid_hex']==b['uuid_hex'] and a['proc_start_abstime']==b['proc_start_abstime'] and a['after_ns']<=b['before_ns'],'identity/order')
            if previous:
                ensure(all(o[k]==previous[k] for k in ('pid','timebase_numer','timebase_denom')),'between-call identity')
                ensure(all(a[k]>=previous['after'][k] for k in COUNTERS) and a['before_ns']>=previous['after']['after_ns'],'between-call order')
            d={k:b[k]-a[k] for k in COUNTERS};ensure(all(x>=0 for x in d.values()) and d['instructions']>0 and d['cycles']>0,'deltas')
            ensure(all(d[p]<=d[t] for p,t in zip(COUNTERS[2:4]+COUNTERS[6:8],COUNTERS[:2]+COUNTERS[4:6])),'P delta')
            d.update(wall_ns=value['wall_ns'],cpu_ns=value['cpu_ns']);ensure(all(uint(d[k]) and d[k]>0 for k in ('wall_ns','cpu_ns')),'clocks')
            row=dict(case_index=index,**{k:value[k] for k in IDENTITY},N=value['n']+value['m'],repetition=rep,warmup=rep==0,pid=o['pid'],uuid_hex=a['uuid_hex'],proc_start_abstime=a['proc_start_abstime'],timebase_numer=o['timebase_numer'],timebase_denom=o['timebase_denom'],**d,before_read_wall_ns=a['after_ns']-a['before_ns'],after_read_wall_ns=b['after_ns']-b['before_ns'],counter_envelope_min_wall_ns=b['before_ns']-a['after_ns'],counter_envelope_max_wall_ns=b['after_ns']-a['before_ns'])
            for k in COUNTERS[4:]:pairs(row,k.replace('_mach','_ns'),F(d[k]*o['timebase_numer'],o['timebase_denom']))
            for k,v in metric(d,row['N'],1).items():pairs(row,k,v)
            row['factor_identity_exact']=True;group.append(row);previous=o
        ensure(all(tuple(r[k] for k in IDENTITY)==tuple(group[0][k] for k in IDENTITY) for r in group),'fixture identity changed')
        outer=dict(policy=policy,order=item['order'],position=item['position'],launch_index=launch)
        calls.extend(dict(**outer,**r) for r in group)
        x,y=group[1:];s={k:x[k] for k in ('case_index',)+IDENTITY+('N','pid')};s.update(measured_calls=2,excluded_warmup_calls=1,seed_size_order='ascending' if case['graph_seed']==SEEDS[0] else 'descending')
        totals={k:x[k]+y[k] for k in COUNTERS+('wall_ns','cpu_ns')};s.update({'sum_'+k:v for k,v in totals.items()})
        for k,v in metric(totals,s['N'],2).items():pairs(s,'coherent_'+k,v)
        for k in METRICS:
            left,right=x[k+'_exact'],y[k+'_exact'];pairs(s,'median_call_'+k,None if left is None or right is None else (F(left)+F(right))/2)
        for k in ('instructions','cycles','wall_ns','cpu_ns'):
            a,b=x[k],y[k];pairs(s,'median_'+k,F(a+b,2));s.update({k+'_repeat_1':a,k+'_repeat_2':b,k+'_repeat_delta':b-a,k+'_repeat_range':abs(b-a)})
            pairs(s,k+'_repeat_max_over_min',F(max(a,b),min(a,b)));pairs(s,k+'_repeat_range_over_mean',F(2*abs(b-a),a+b))
        s['factor_identity_scope']='coherent totals over two measured calls; excludes warmup';summaries.append(dict(**outer,**s))
    lookup={(r['policy'],r['family'],r['graph_seed'],r['n']):r for r in summaries}
    ensure(len(lookup)==48 and set(lookup)=={(p,f,g,n) for p in POLICIES for f in FAMILIES for g in SEEDS for n in SIZES},'complete policy matrix')
    pair_table=[]
    for f in FAMILIES:
        for g in SEEDS:
            for n in SIZES:
                a,b=lookup['reference',f,g,n],lookup['stable_base',f,g,n]
                ensure(all(type(a[k])is type(b[k]) and a[k]==b[k] for k in IDENTITY+('N','case_index','order','seed_size_order')),'paired fixture/order identity')
                ensure({a['position'],b['position']}=={0,1},'paired positions')
                r={k:a[k] for k in ('case_index',)+IDENTITY+('N','order','seed_size_order')}
                r.update(reference_position=a['position'],stable_base_position=b['position'],measured_calls_per_policy=2,excluded_warmup_calls_per_policy=1)
                for k in ('instructions','cycles','wall_ns','cpu_ns'):
                    r['reference_sum_'+k]=a['sum_'+k];r['stable_base_sum_'+k]=b['sum_'+k]
                for prefix in ('coherent_','median_call_'):
                    for k in METRICS:
                        key=prefix+k;u,v=a[key+'_exact'],b[key+'_exact'];u=None if u is None else F(u);v=None if v is None else F(v)
                        pairs(r,'reference_'+key,u);pairs(r,'stable_base_'+key,v)
                        pairs(r,'stable_base_over_reference_'+key,None if u is None or v is None or u==0 else v/u)
                        pairs(r,'stable_base_minus_reference_'+key,None if u is None or v is None else v-u)
                ensure(F(r['stable_base_over_reference_coherent_cycles_per_N_exact'])==F(r['stable_base_over_reference_coherent_instructions_per_N_exact'])*F(r['stable_base_over_reference_coherent_cycles_per_instruction_exact']),'paired factor')
                r['factor_identity_scope']='coherent two-call totals only; not products of separate medians';pair_table.append(r)
    comparisons={}
    for name,intervals in [('adjacent',list(zip(SIZES,SIZES[1:]))),('endpoints',[(1024,1048576),(16384,1048576)])]:
        table=[]
        for policy in POLICIES:
            for f in FAMILIES:
                for g in SEEDS:
                    for lo,hi in intervals:
                        a,b=lookup[policy,f,g,lo],lookup[policy,f,g,hi];r=dict(policy=policy,family=f,graph_seed=g,sampling_seed=3001,n_lo=lo,n_hi=hi,N_lo=a['N'],N_hi=b['N'],seed_size_order=a['seed_size_order'])
                        for k in ('input_fingerprint','topology_fingerprint'):r[k+'_lo']=a[k];r[k+'_hi']=b[k]
                        for prefix in ('coherent_','median_call_'):
                            for k in METRICS:
                                key=prefix+k;u,v=a[key+'_exact'],b[key+'_exact'];u=None if u is None else F(u);v=None if v is None else F(v)
                                pairs(r,key+'_growth',None if u is None or v is None or u==0 else v/u);pairs(r,key+'_difference',None if u is None or v is None else v-u)
                        ensure(F(r['coherent_cycles_per_N_growth_exact'])==F(r['coherent_instructions_per_N_growth_exact'])*F(r['coherent_cycles_per_instruction_growth_exact']),'growth factor')
                        r['factor_identity_scope']='coherent growth only; separately medianed ratios are descriptive';table.append(r)
        comparisons[name]=table
    tables=dict(calls=calls,cases=summaries,pairs=pair_table,**comparisons);proof={};recomputed=OUT/'recomputed';recomputed.mkdir(exist_ok=False)
    for name,expected in tables.items():
        csv_bytes=read(SOURCE/(name+'.csv'),info['output_sha256'][name+'.csv']);csv_rows=list(csv.reader(io.StringIO(csv_bytes.decode())));header=csv_rows[0]
        ensure(len(header)==len(set(header)) and all(len(row)==len(header) for row in csv_rows[1:]),'CSV shape')
        ensure(len(expected)==len(csv_rows)-1,'row count')
        for i,(a,b) in enumerate(zip(expected,csv_rows[1:])):
            ensure(set(a)==set(header),'field set '+name)
            ensure([ascell(a[k]) for k in header]==b,'cell mismatch '+name+' '+str(i))
        with (recomputed/(name+'.csv')).open('x',newline='') as output:
            writer=csv.DictWriter(output,fieldnames=header);writer.writeheader();writer.writerows(expected)
        proof[name]=dict(rows=len(expected),columns=len(header),cells=len(expected)*len(header),sha256=sha(recomputed/(name+'.csv')))
        ensure(proof[name]['sha256']==info['output_sha256'][name+'.csv'],'reconstructed CSV byte hash '+name)
    key_metrics=('instructions_per_N','cycles_per_instruction','cycles_per_N','wall_ns_per_N','cpu_ns_per_N')
    def pair_ratios(rows):
        return [{k:r[k] for k in ('family','graph_seed','n','order')}|{k:r['stable_base_over_reference_coherent_'+k+'_exact'] for k in key_metrics} for r in rows]
    all_pairs=pair_ratios(pair_table);largest=[r for r in all_pairs if r['n']==SIZES[-1]]
    counts={k:dict(lower=sum(F(r[k])<1 for r in all_pairs),equal=sum(F(r[k])==1 for r in all_pairs),higher=sum(F(r[k])>1 for r in all_pairs)) for k in key_metrics}
    def rng(rows,k):
        v=[F(r[k]) for r in rows];return dict(min_exact=str(min(v)),max_exact=str(max(v)),min=float(min(v)),max=float(max(v)))
    ranges={k:rng(largest,k) for k in key_metrics}
    growth=[]
    for f in FAMILIES:
        for g in SEEDS:
            for start in (1024,16384):
                r=dict(family=f,graph_seed=g,n_lo=start,n_hi=1048576)
                for k in key_metrics:
                    ref=F(lookup['reference',f,g,1048576]['coherent_'+k+'_exact'])/F(lookup['reference',f,g,start]['coherent_'+k+'_exact'])
                    new=F(lookup['stable_base',f,g,1048576]['coherent_'+k+'_exact'])/F(lookup['stable_base',f,g,start]['coherent_'+k+'_exact'])
                    low=F(lookup['stable_base',f,g,start]['coherent_'+k+'_exact'])/F(lookup['reference',f,g,start]['coherent_'+k+'_exact'])
                    high=F(lookup['stable_base',f,g,1048576]['coherent_'+k+'_exact'])/F(lookup['reference',f,g,1048576]['coherent_'+k+'_exact'])
                    ensure(new/ref==high/low,'relative flattening denominator identity')
                    r[k]=dict(reference_growth=str(ref),stable_base_growth=str(new),relative_growth=str(new/ref),low_candidate_over_reference=str(low),high_candidate_over_reference=str(high))
                growth.append(r)
    minimum_P={policy:{k:str(min(F(r['coherent_'+k+'_exact']) for r in summaries if r['policy']==policy)) for k in ('p_instruction_share','p_cycle_share','p_time_share')} for policy in POLICIES}
    status=dict(validation='pass',reference_policy='current_colocated_vector_reference',candidate_policy='stable_base',comparison_scope='Current co-located vector-reference versus stable typed slot-base. Same logical work; full solver, including changed reset emission. Not a scalar-metadata comparison or isolated pointer-only replay.',scope='Independent direct-raw stdlib arithmetic; no experiment imports or native execution/replay. Root analyzer owns completed native proof replay.',input_sha256=BIND,tables=proof,cells_checked=sum(x['cells'] for x in proof.values()),calls_retained=144,warmups_retained=48,measured_calls=96,all_24_pair_ratios=all_pairs,paired_counts=counts,largest_ranges=ranges,six_largest_pair_ratios=largest,relative_normalized_growth=growth,minimum_case_P_shares=minimum_P)
    for p,h in BIND.items():ensure(sha(p)==h,'final input drift')
    (OUT/'AUDIT.json').write_text(json.dumps(status,indent=2)+'\n')
    print(json.dumps({k:status[k] for k in ('validation','cells_checked','tables','paired_counts','largest_ranges','six_largest_pair_ratios')},indent=2))
if __name__=='__main__':main()
