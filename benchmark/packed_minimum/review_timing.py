#!/usr/bin/env python3
"""Independent stdlib arithmetic review; imports neither runner nor analyzer."""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import statistics
import time


def require(value, why):
    if not value: raise RuntimeError(why)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True)
    parser.add_argument('--analysis',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();started=time.monotonic();bound={}
    def read(path):
        data=Path(path).read_bytes();bound[str(Path(path).resolve())]=hashlib.sha256(data).hexdigest();return data.decode()
    def table(name):
        return list(csv.DictReader(read(args.analysis/(name+'.csv')).splitlines()))
    def close(actual,expected,label):
        require(math.isclose(float(actual),float(expected),rel_tol=3e-12,abs_tol=1e-7),label)
    read(Path(__file__))
    cap=json.loads(read(args.capture));require(cap['validation']=='pass' and cap['mode']=='timing','complete timing capture')
    families=('leaf_hierarchy4','leaf_shuffled4','gnm_random');sizes=(1024,16384,262144,1048576)
    seeds=(19000013,19000043);policies=('reference','packed');clocks=('wall_ns','cpu_ns')
    expected={(f,n,g,3001,p,r) for f in families for n in sizes for g in seeds for p in policies for r in range(4)}
    raw={};fingerprints={}
    for item in cap['captures']:
        case=item['case'];p=item['policy'];rows=[json.loads(line) for line in read(item['stdout']).splitlines()]
        require(len(rows)==4,'four raw rows per child')
        for r in rows:
            require(all(r[k]==case[k] for k in case),'raw input/capture mismatch')
            key=(r['family'],r['n'],r['graph_seed'],r['sampling_seed'],p,r['repetition'])
            require(key not in raw and r['warmup']==(r['repetition']==0),'duplicate or warmup mismatch')
            require(r['validation']=='pass' and r['m']==r['n']*(16 if r['family']=='gnm_random' else 32),'raw shape/status')
            require(all(type(r[c]) is int and r[c]>0 for c in clocks),'raw clock')
            identity=key[:4];finger=(r['m'],r['input_fingerprint'],r['topology_fingerprint'])
            require(identity not in fingerprints or fingerprints[identity]==finger,'paired fixture drift')
            fingerprints[identity]=finger;raw[key]=r
    require(set(raw)==expected and len(raw)==192,'full192raw matrix')
    def calls(identity,p,c):return [raw[(*identity,p,r)][c] for r in (1,2,3)]
    def dim(identity):return identity[1]+fingerprints[identity][0]
    pairs=table('pairs');cases=table('cases');times=table('times');fits=table('fits');residuals=table('residuals');ends=table('endpoint_growth')
    require(tuple(map(len,(pairs,cases,times,fits,residuals,ends)))==(144,48,96,144,960,24),'table counts')
    def ident(r):return (r['family'],int(r['n']),int(r['graph_seed']),int(r['sampling_seed']))
    seen=set()
    for r in pairs:
        identity=ident(r);clock=r['clock'];rep=int(r['repetition']);a=raw[(*identity,'packed',rep)][clock];b=raw[(*identity,'reference',rep)][clock];q=Fraction(a,b)
        key=(*identity,clock,rep);require(key not in seen,'duplicate pair');seen.add(key)
        require((r['numerator_policy'],r['denominator_policy'])==('packed','reference'),'pair direction')
        require((int(r['numerator_ns']),int(r['denominator_ns']),int(r['exact_numerator']),int(r['exact_denominator']))==(a,b,q.numerator,q.denominator),'pair exact arithmetic')
        close(r['ratio'],q,'pair ratio')
    losses=[];wins={c:{'trial_wins':0,'trial_losses':0,'case_separate_wins':0,'case_paired_wins':0} for c in clocks};largest=[]
    seen=set()
    for r in cases:
        identity=ident(r);clock=r['clock'];key=(*identity,clock);require(key not in seen,'duplicate case');seen.add(key)
        a,b=(calls(identity,p,clock) for p in ('packed','reference'));ratios=[Fraction(x,y) for x,y in zip(a,b)]
        am,bm=statistics.median(a),statistics.median(b);pm=statistics.median(ratios);separate=Fraction(am,bm)
        for name,wanted in (('observations',3),('wins',sum(q<1 for q in ratios)),('ties',sum(q==1 for q in ratios)),('losses',sum(q>1 for q in ratios)),('numerator_median_ns',am),('denominator_median_ns',bm)):
            require(int(r[name])==wanted,'case '+name)
        for name,wanted in (('minimum',min(ratios)),('median',pm),('maximum',max(ratios)),('median_paired_ratio',pm),('ratio_of_separate_medians',separate)):
            close(r[name],wanted,'case '+name)
        wins[clock]['trial_wins']+=sum(q<1 for q in ratios);wins[clock]['trial_losses']+=sum(q>1 for q in ratios)
        wins[clock]['case_separate_wins']+=separate<1;wins[clock]['case_paired_wins']+=pm<1
        if separate>=1 or pm>=1:losses.append(dict(family=identity[0],n=identity[1],graph_seed=identity[2],clock=clock,separate=float(separate),paired=float(pm)))
        if identity[1]==sizes[-1]:largest.append(dict(family=identity[0],graph_seed=identity[2],clock=clock,separate=float(separate),paired=float(pm),reduction_percent=float(100*(1-separate))))
    for r in times:
        identity=ident(r);ns=calls(identity,r['policy'],r['clock']);med=statistics.median(ns)
        for name,wanted in (('observations',3),('minimum_ns',min(ns)),('median_ns',med),('maximum_ns',max(ns))):require(int(r[name])==wanted,'time '+name)
        close(r['mean_ns'],Fraction(sum(ns),3),'time mean');close(r['median_ns_per_N'],Fraction(med,dim(identity)),'time/N')
    model_results={};selections=[]
    for f in families:
        for g in seeds:
            for p in policies:
                for clock in clocks:
                    for aggregation in ('all_calls','size_means','size_medians'):
                        points=[]
                        for n in sizes:
                            identity=(f,n,g,3001);ns=calls(identity,p,clock);N=dim(identity)
                            ys=ns if aggregation=='all_calls' else [Fraction(sum(ns),3)] if aggregation=='size_means' else [statistics.median(ns)]
                            points.extend((n,N,(i+1 if aggregation=='all_calls' else 0),Fraction(y)) for i,y in enumerate(ys))
                        scores={}
                        for model in ('N','NlgN'):
                            xs=[float(N) if model=='N' else N*math.log2(N) for _,N,_,_ in points];ys=[float(y) for _,_,_,y in points]
                            coefficient=sum(x*y for x,y in zip(xs,ys))/sum(x*x for x in xs)
                            sse=sum((y-coefficient*x)**2 for x,y in zip(xs,ys));rms=math.sqrt(sse/len(ys))/(sum(ys)/len(ys))
                            key=(f,g,3001,p,clock,aggregation,model);scores[model]=sse
                            model_results[key]=(coefficient,rms,points,xs,sse)
                        selected=min(scores,key=scores.get);selections.append(dict(family=f,graph_seed=g,policy=p,clock=clock,aggregation=aggregation,selected_model=selected,sse_N=scores['N'],sse_NlgN=scores['NlgN']))
    selected_keys={(r['family'],r['graph_seed'],3001,r['policy'],r['clock'],r['aggregation'],r['selected_model']) for r in selections}
    fit_seen=set()
    for r in fits:
        key=(r['family'],int(r['graph_seed']),int(r['sampling_seed']),r['policy'],r['clock'],r['aggregation'],r['model'])
        require(key not in fit_seen,'duplicate fit');fit_seen.add(key);coefficient,rms,points,_,_=model_results[key]
        close(r['coefficient_ns'],coefficient,'fit coefficient');close(r['normalized_rms'],rms,'fit RMS')
        require(int(r['distinct_sizes'])==4 and int(r['observations'])==len(points),'fit cardinality')
        require(r['selected_between_two']==str(key in selected_keys),'SSE-selected model')
    for r in residuals:
        key=(r['family'],int(r['graph_seed']),int(r['sampling_seed']),r['policy'],r['clock'],r['aggregation'],r['model'])
        coefficient,rms,points,xs,_=model_results[key]
        matches=[(pt,x) for pt,x in zip(points,xs) if (pt[0],pt[2])==(int(r['n']),int(r['repetition']))]
        require(len(matches)==1,'residual point identity');pt,x=matches[0];y=pt[3]
        require((int(r['observed_exact_numerator']),int(r['observed_exact_denominator']))==(y.numerator,y.denominator),'exact residual observed')
        close(r['observed_ns'],y,'residual observed');close(r['predicted_ns'],coefficient*x,'residual predicted');close(r['residual_ns'],float(y)-coefficient*x,'residual')
    for r in ends:
        f,g,p,c=r['family'],int(r['graph_seed']),r['policy'],r['clock'];a=(f,sizes[0],g,3001);b=(f,sizes[-1],g,3001)
        left=Fraction(statistics.median(calls(a,p,c)),dim(a));right=Fraction(statistics.median(calls(b,p,c)),dim(b))
        require(int(r['smallest_n'])==sizes[0] and int(r['largest_n'])==sizes[-1],'endpoint sizes')
        close(r['smallest_median_ns_per_N'],left,'small endpoint');close(r['largest_median_ns_per_N'],right,'large endpoint');close(r['endpoint_time_per_N_ratio'],right/left,'endpoint growth')
    result=dict(validation='pass',native_launches=0,independent_of_analyzer_source=True,raw_rows=192,warmups=48,timed_calls=144,
                table_rows_checked=dict(pairs=144,cases=48,times=96,fits=144,residuals=960,endpoints=24),wins=wins,
                losses=losses,largest=largest,selected_model_counts={m:sum(x['selected_model']==m for x in selections) for m in ('N','NlgN')},
                N_selections=[r for r in selections if r['selected_model']=='N'],input_sha256=bound,
                duration_s=time.monotonic()-started,interpretation='Fresh four-size native screen. These two-model fits are not actual Google Benchmark output.')
    with args.output.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({k:result[k] for k in ('validation','raw_rows','table_rows_checked','wins','selected_model_counts','duration_s')}))


if __name__=='__main__':main()
