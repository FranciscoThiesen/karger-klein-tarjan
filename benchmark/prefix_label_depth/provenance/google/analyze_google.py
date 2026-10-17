#!/usr/bin/env python3
"""Read-only Google report with independent arithmetic, exact raw pair ratios, no refit relabeling."""
import argparse
from collections import Counter,defaultdict
import csv
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import statistics

HERE=Path(__file__).resolve().parent
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
GRAPHS=(19000013,19000043)
ORDERS=('ascending','descending')
POLICIES=('reference','prefix')
SIZES=tuple(2**i for i in range(10,21))
MODELS=('(1)','lgN','N','NlgN','N^2','N^3')
CLOCKS=(('wall_ns','elapsed_ns'),('cpu_ns','process_cpu_elapsed_ns'))


def require(ok,why):
    if not ok:raise ValueError(why)


def close(a,b,label,absolute=1e-7):
    require(math.isclose(float(a),float(b),rel_tol=3e-10,abs_tol=absolute),'arithmetic mismatch: '+label)


def identity(row):
    return (row['family'],row['n'],row['graph_seed'],row['sampling_seed'],row['size_order'])


def native_tables(rows):
    expected={(f,n,g,3001,o,p,v,phase,i) for f in FAMILIES for n in SIZES for g in GRAPHS for o in ORDERS
              for p in POLICIES for v in range(3) for phase,i in (('warmup',0),('timed',0),('timed',1))}
    indexed={};fingerprints={}
    for row in rows:
        key=(*identity(row),row['policy'],row['invocation'],row['phase'],row['iteration'])
        require(key not in indexed and row['algorithm']=='kkt' and row['validation']=='pass','raw duplicate/algorithm/status')
        require(row['m']==row['n']*(16 if row['family']=='gnm_random' else 32) and row['N']==row['n']+row['m'],'N=n+m')
        require(all(type(row[k]) is int and row[k]>0 for k in ('elapsed_ns','process_cpu_elapsed_ns')),'native clocks')
        fpkey=(row['family'],row['n'],row['graph_seed']);fp=(row['m'],row['input_fingerprint'],row['topology_fingerprint'])
        require(fpkey not in fingerprints or fingerprints[fpkey]==fp,'cross-policy/order fingerprint mismatch');fingerprints[fpkey]=fp
        indexed[key]=row
    require(set(indexed)==expected and len(rows)==2376,'complete24curve native matrix')
    pairs=[];cases=[];times=[];means=[]
    for f in FAMILIES:
        for g in GRAPHS:
            for o in ORDERS:
                for n in SIZES:
                    ident=(f,n,g,3001,o);example=indexed[(*ident,'reference',0,'timed',0)]
                    common={k:example[k] for k in ('family','n','m','N','graph_seed','sampling_seed','size_order','input_fingerprint','topology_fingerprint')}
                    for clock,field in CLOCKS:
                        absolute={p:[] for p in POLICIES};ratios=[]
                        for invocation in range(3):
                            for p in POLICIES:
                                ns=[indexed[(*ident,p,invocation,'timed',iteration)][field] for iteration in (0,1)]
                                mean=Fraction(sum(ns),2);means.append(dict(common,policy=p,clock=clock,invocation=invocation,
                                    mean_ns=float(mean),exact_numerator=mean.numerator,exact_denominator=mean.denominator))
                            for iteration in (0,1):
                                a=indexed[(*ident,'prefix',invocation,'timed',iteration)][field]
                                b=indexed[(*ident,'reference',invocation,'timed',iteration)][field];q=Fraction(a,b)
                                ratios.append(q);absolute['prefix'].append(a);absolute['reference'].append(b)
                                pairs.append(dict(common,clock=clock,invocation=invocation,iteration=iteration,
                                    prefix_ns=a,reference_ns=b,prefix_over_reference=float(q),exact_numerator=q.numerator,exact_denominator=q.denominator))
                        med={p:statistics.median([Fraction(v) for v in ns]) for p,ns in absolute.items()};separate=med['prefix']/med['reference'];paired=statistics.median(ratios)
                        cases.append(dict(common,clock=clock,observations=6,wins=sum(q<1 for q in ratios),ties=sum(q==1 for q in ratios),losses=sum(q>1 for q in ratios),
                            minimum=float(min(ratios)),maximum=float(max(ratios)),median_paired_ratio=float(paired),
                            paired_exact_numerator=paired.numerator,paired_exact_denominator=paired.denominator,
                            reference_median_ns=float(med['reference']),prefix_median_ns=float(med['prefix']),ratio_of_separate_medians=float(separate),
                            separate_exact_numerator=separate.numerator,separate_exact_denominator=separate.denominator))
                        for p,ns in absolute.items():times.append(dict(common,policy=p,clock=clock,observations=6,minimum_ns=min(ns),median_ns=float(med[p]),maximum_ns=max(ns),median_ns_per_N=float(med[p]/common['N'])))
    require(tuple(map(len,(pairs,cases,times,means)))==(1584,264,528,1584),'native table dimensions')
    return {'native-pairs':pairs,'native-cases':cases,'native-times':times,'native-callback-means':means}


def basis(model,N):
    if model=='(1)':return 1.0
    if model=='lgN':return 1.44269504088896340736*math.log(float(N))
    if model=='N':return float(N)
    if model=='NlgN':return 1.44269504088896340736*N*math.log(float(N))
    return math.pow(N,2 if model=='N^2' else 3)


def fit(points,model):
    x=[basis(model,N) for N,_ in points];y=[v for _,v in points]
    coefficient=sum(a*b for a,b in zip(x,y))/sum(a*a for a in x)
    sse=sum((b-coefficient*a)**2 for a,b in zip(x,y))
    return coefficient,math.sqrt(sse/len(y))/(sum(y)/len(y)),sse


def library_tables(captures,documents,native_means):
    expected={(f,g,3001,o,p) for f in FAMILIES for g in GRAPHS for o in ORDERS for p in POLICIES}
    means={(r['family'],r['n'],r['graph_seed'],r['sampling_seed'],r['size_order'],r['policy'],r['clock'],r['invocation']):r for r in native_means}
    choices=[];comparisons=[];points=[];observations=[];fits=[];indexed={}
    for curve,doc in zip(captures,documents):
        spec=curve['spec'];policy=curve['policy'];ident=(spec['family'],spec['graph_seed'],spec['sampling_seed'],spec['size_order'],policy)
        require(ident not in indexed and spec['algorithm']=='kkt','duplicate library curve')
        big=[r for r in doc['benchmarks'] if r.get('aggregate_name')=='BigO'];rms=[r for r in doc['benchmarks'] if r.get('aggregate_name')=='RMS']
        require(len(big)==len(rms)==1 and big[0]==curve['library_big_o'] and rms[0]==curve['library_rms'],'actual library output identity')
        big,rms=big[0],rms[0];require(big['time_unit']=='ns','actual coefficient units')
        reports=[r for r in doc['benchmarks'] if r['run_type']=='iteration']
        require(len(reports)==33,'33 library callback means');by=defaultdict(list);cpu=[];manual=[]
        common=dict(spec,policy=policy)
        for r in reports:
            require(r['time_unit']=='ms' and r['iterations']==2,'library iteration units/count')
            n=int(r['vertices']);m=int(r['edges']);N=n+m;v=r['repetition_index'];by[n].append(r)
            require(n in SIZES and m==n*(16 if spec['family']=='gnm_random' else 32),'library dimensions')
            native_key=(spec['family'],n,spec['graph_seed'],spec['sampling_seed'],spec['size_order'],policy)
            manual_ns=r['real_time']*1e6;cpu_ns=r['cpu_time']*1e6
            close(manual_ns,means[(*native_key,'wall_ns',v)]['mean_ns'],'manual/native wall callback',absolute=1)
            cpu.append((N,r['cpu_time']*.001));manual.append((N,r['real_time']*.001))
            observations.append(dict(common,n=n,m=m,N=N,invocation=v,library_manual_ns=manual_ns,library_cpu_ns=cpu_ns,
                native_elapsed_mean_ns=means[(*native_key,'wall_ns',v)]['mean_ns'],native_cpu_mean_ns=means[(*native_key,'cpu_ns',v)]['mean_ns']))
        require(set(by)==set(SIZES) and all(len(rs)==3 and {r['repetition_index'] for r in rs}=={0,1,2} for rs in by.values()),'callback identities')
        fitted={model:fit(cpu,model) for model in MODELS};selected=min(MODELS,key=lambda model:fitted[model][1])
        require(big['big_o']==selected,'independent actual CPU-selected model')
        cc,rr,_=fitted[selected];mc,_,_=fit(manual,selected)
        close(big['cpu_coefficient'],cc*1e9,'CPU coefficient',absolute=1e-12);close(big['real_coefficient'],mc*1e9,'manual coefficient',absolute=1e-12)
        close(rms['rms'],rr,'exported CPU RMS',absolute=1e-12)
        row=dict(common,selected_model=big['big_o'],cpu_coefficient_ns=big['cpu_coefficient'],manual_coefficient_ns=big['real_coefficient'],
                 cpu_normalized_rms=rms['rms'],sizes=11,callbacks=33,manual_rms_exported=False)
        choices.append(row);indexed[ident]=row
        for model,(coefficient,normalized,sse) in fitted.items():fits.append(dict(common,model=model,coefficient_ns=coefficient*1e9,normalized_rms=normalized,sse_seconds_squared=sse,selected=model==selected))
        for n,rs in by.items():
            m=int(rs[0]['edges']);N=n+m
            for clock,field in (('wall_ns','real_time'),('cpu_ns','cpu_time')):
                ns=[r[field]*1e6 for r in rs]
                points.append(dict(common,n=n,m=m,N=N,clock=clock,clock_kind='library_manual' if clock=='wall_ns' else 'library_process_cpu',
                    minimum_ns=min(ns),median_ns=statistics.median(ns),maximum_ns=max(ns),selected_model=big['big_o'],
                    coefficient_ns=big['real_coefficient' if clock=='wall_ns' else 'cpu_coefficient']))
    require(set(indexed)==expected and len(captures)==len(documents)==24,'complete24library matrix')
    for f in FAMILIES:
        for g in GRAPHS:
            for o in ORDERS:
                a=indexed[(f,g,3001,o,'prefix')];b=indexed[(f,g,3001,o,'reference')];same=a['selected_model']==b['selected_model']
                comparisons.append(dict(family=f,graph_seed=g,sampling_seed=3001,size_order=o,prefix_model=a['selected_model'],reference_model=b['selected_model'],
                    coefficient_comparison='same_model' if same else 'different_models_not_comparable',
                    cpu_coefficient_prefix_over_reference=a['cpu_coefficient_ns']/b['cpu_coefficient_ns'] if same else None,
                    manual_coefficient_prefix_over_reference=a['manual_coefficient_ns']/b['manual_coefficient_ns'] if same else None,
                    reference_cpu_rms=b['cpu_normalized_rms'],prefix_cpu_rms=a['cpu_normalized_rms']))
    require(tuple(map(len,(choices,comparisons,points,observations,fits)))==(24,12,528,792,144),'library table dimensions')
    return {'actual-library-choices':choices,'library-coefficient-comparisons':comparisons,'library-points':points,'library-observations':observations,'independent-library-fit-checks':fits}


def write_csv(path,rows):
    with path.open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def compare_plot_tables(folder,tables,read):
    specs=(('google-native-time-points.csv','native-times',('family','n','graph_seed','sampling_seed','size_order','policy','clock'),('minimum_ns','median_ns','maximum_ns')),
           ('google-native-ratio-points.csv','native-cases',('family','n','graph_seed','sampling_seed','size_order','clock'),('minimum','maximum','median_paired_ratio','ratio_of_separate_medians')),
           ('google-library-points.csv','library-points',('family','n','graph_seed','sampling_seed','size_order','policy','clock'),('minimum_ns','median_ns','maximum_ns','coefficient_ns')),
           ('actual-google-fit-choices.csv','actual-library-choices',('family','graph_seed','sampling_seed','size_order','policy'),('cpu_coefficient_ns','manual_coefficient_ns','cpu_normalized_rms')))
    result={}
    for file,name,keys,fields in specs:
        actual=list(csv.DictReader(read(folder/file).splitlines()));wanted={tuple(str(r[k]) for k in keys):r for r in tables[name]};seen=set()
        for row in actual:
            key=tuple(row[k] for k in keys);require(key in wanted and key not in seen,'plot table matrix');seen.add(key)
            for dimension in ('n','m','N'):
                if dimension in wanted[key]:
                    require(row.get(dimension)==str(wanted[key][dimension]),'plot exact dimension: '+dimension)
            if 'N' in wanted[key]:require(int(row['N'])==int(row['n'])+int(row['m']),'plot N=n+m')
            for field in fields:close(row[field],wanted[key][field],'plot '+file+' '+field)
            if 'selected_model' in wanted[key]:require(row['selected_model']==wanted[key]['selected_model'],'plot model label')
        require(seen==set(wanted),'incomplete plot table');result[file]=len(actual)
    return result


def summary(tables):
    cases=tables['native-cases'];choices=tables['actual-library-choices'];result={}
    for clock,_ in CLOCKS:
        selected=[r for r in cases if r['clock']==clock]
        result[clock]=dict(input_order_positions=len(selected),trial_pairs=sum(r['observations'] for r in selected),trial_wins=sum(r['wins'] for r in selected),trial_ties=sum(r['ties'] for r in selected),trial_losses=sum(r['losses'] for r in selected),
            separate_median_wins=sum(r['separate_exact_numerator']<r['separate_exact_denominator'] for r in selected),paired_median_wins=sum(r['paired_exact_numerator']<r['paired_exact_denominator'] for r in selected),
            separate_median_ratio_range=[min(r['ratio_of_separate_medians'] for r in selected),max(r['ratio_of_separate_medians'] for r in selected)],
            trial_ratio_range=[min(r['minimum'] for r in selected),max(r['maximum'] for r in selected)])
    return dict(native=result,actual_models={p:dict(Counter(r['selected_model'] for r in choices if r['policy']==p)) for p in POLICIES},
        case_nonwins=[r for r in cases if r['separate_exact_numerator']>=r['separate_exact_denominator'] or r['paired_exact_numerator']>=r['paired_exact_denominator']],
        largest_input_positions=[r for r in cases if r['n']==max(SIZES)])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--plot-tables',type=Path);args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);bound={}
    def read(path):
        path=Path(path).resolve();data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
        require(str(path) not in bound or bound[str(path)]==digest,'input drift');bound[str(path)]=digest;return data.decode()
    result=dict(schema='kkt_prefix_google_analysis_v1',validation='running',native_execution=False,input_sha256=bound,rows_removed=0,rows_adjusted=0,
        scope='66 unique family/size/graph identities, each observed in 2 size orders = 132 positions; 6 timed calls per policy/position clustered in 3 callbacks within 1 process curve.',
        uncertainty='No bootstrap: calls are nested within callbacks and one process; size orders reuse the same graphs. Ranges and separate order/seed curves are descriptive, not population confidence intervals.')
    try:
        read(__file__);runner=HERE/'google.py';read(runner)
        spec=importlib.util.spec_from_file_location('prefix_google_analysis_validator',runner);google=importlib.util.module_from_spec(spec);spec.loader.exec_module(google)
        info,rows,proof=google.load(args.capture.resolve())
        for p,h in proof.items():require(p not in bound or bound[p]==h,'proof disagreement');bound[p]=h
        # Independently decode the original CSV, then join to every validated row.
        original=[];documents=[]
        for item in info['captures']:
            for r in csv.DictReader(read(item['raw_csv']).splitlines()):
                for key,value in list(r.items()):
                    if key not in ('family','algorithm','size_order','phase','validation'):r[key]=int(value)
                original.append(dict(r,policy=item['policy']))
            documents.append(json.loads(read(item['benchmark_json'])))
        require(original==rows,'strict-loader/native CSV disagreement')
        tables=native_tables(original);tables.update(library_tables(info['captures'],documents,tables['native-callback-means']))
        if args.plot_tables:result['plot_tables_verified']=compare_plot_tables(args.plot_tables.resolve(),tables,read)
        for name,values in tables.items():write_csv(out/(name+'.csv'),values)
        (out/'all-raw-rows.json').write_text(json.dumps(original,indent=2)+'\n')
        report=summary(tables);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
        google.base.recheck(bound);result.update(validation='pass',raw_rows=len(rows),warmup_rows=sum(r['phase']=='warmup' for r in rows),table_counts={name:len(values) for name,values in tables.items()},summary=report)
    except BaseException as error:result.update(validation='failed',error=repr(error));raise
    finally:
        result['output_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()}
        (out/'analysis.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:result[k] for k in ('validation','raw_rows','warmup_rows','table_counts')}))


if __name__=='__main__':main()
