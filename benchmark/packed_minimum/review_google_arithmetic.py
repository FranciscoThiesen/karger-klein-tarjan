#!/usr/bin/env python3
"""Independent small-file arithmetic review; never imports experiment code."""
import csv
from collections import Counter
from fractions import Fraction as Q
import hashlib
import json
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT/'benchmark/results/packed-minimum-2026-10-16'
CAPTURE = RESULTS/'google01'
ANALYSIS = RESULTS/'google-analysis01'
ADJACENT = RESULTS/'adjacent-growth01'
SIZES = [2**b for b in range(10,21)]
CLOCKS = {'wall_ns':'elapsed_ns','cpu_ns':'process_cpu_elapsed_ns'}
MODELS = ('(1)','lgN','N','NlgN','N^2','N^3')
bound = {}


def read(path):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    assert str(path) not in bound or bound[str(path)] == digest
    bound[str(path)] = digest
    return data.decode()


def close(a,b):
    assert math.isclose(float(a),float(b),rel_tol=3e-10,abs_tol=1e-8),(a,b)


def table(path,manifest):
    text = read(path)
    assert manifest['output_sha256'][path.name] == bound[str(path)]
    return list(csv.DictReader(text.splitlines()))


def curve(r):
    return r['family'],int(r['graph_seed']),r['size_order'],r['policy']


def sizekey(r):
    return (*curve(r),r['clock'],int(r['n']))


def basis(name,N):
    return {'(1)':1.0,'lgN':math.log2(N),'N':N,'NlgN':N*math.log2(N),
            'N^2':N*N,'N^3':N*N*N}[name]


def fit(points,name):
    xs=[basis(name,N) for N,t in points]
    ys=[t for N,t in points]
    coefficient=math.fsum(x*y for x,y in zip(xs,ys))/math.fsum(x*x for x in xs)
    sse=math.fsum((y-coefficient*x)**2 for x,y in zip(xs,ys))
    rms=math.sqrt(sse/len(ys))/(math.fsum(ys)/len(ys))
    return coefficient,rms,sse


def main():
    capture=json.loads(read(CAPTURE/'capture.json'))
    analysis=json.loads(read(ANALYSIS/'analysis.json'))
    adjacent_manifest=json.loads(read(ADJACENT/'analysis.json'))
    assert all(x['validation']=='pass' and 'error' not in x for x in (capture,analysis,adjacent_manifest))
    assert len(capture['captures'])==24
    original=[];libraries={}
    text_fields={'family','algorithm','size_order','phase','validation'}
    for entry in capture['captures']:
        spec=entry['spec'];ck=(spec['family'],spec['graph_seed'],spec['size_order'],entry['policy'])
        assert ck not in libraries
        for key in ('raw_csv','benchmark_json'):
            path=Path(entry[key]);read(path)
            assert capture['bound_sha256'][str(path)]==bound[str(path)]
        document=json.loads(read(Path(entry['benchmark_json'])))
        libraries[ck]=(document,entry)
        for row in csv.DictReader(read(Path(entry['raw_csv'])).splitlines()):
            r={k:(v if k in text_fields else int(v)) for k,v in row.items()}
            r['policy']=entry['policy'];assert curve(r)==ck
            assert r['algorithm']=='kkt' and r['validation']=='pass' and r['sampling_seed']==3001
            assert r['m']==r['n']*(16 if r['family']=='gnm_random' else 32) and r['N']==r['n']+r['m']
            original.append(r)
    assert len(original)==2376 and sum(r['phase']=='warmup' for r in original)==792
    exported=json.loads(read(ANALYSIS/'all-raw-rows.json'))
    assert analysis['output_sha256']['all-raw-rows.json']==bound[str(ANALYSIS/'all-raw-rows.json')]
    assert exported==original
    indexed={(*curve(r),r['n'],r['invocation'],r['phase'],r['iteration']):r for r in original}
    expected={(*ck,n,v,phase,i) for ck in libraries for n in SIZES for v in range(3)
              for phase,i in (('warmup',0),('timed',0),('timed',1))}
    assert len(indexed)==len(original) and set(indexed)==expected
    times=table(ANALYSIS/'native-times.csv',analysis)
    cases=table(ANALYSIS/'native-cases.csv',analysis)
    pairs=table(ANALYSIS/'native-pairs.csv',analysis)
    choices=table(ANALYSIS/'actual-library-choices.csv',analysis)
    checks=table(ANALYSIS/'independent-library-fit-checks.csv',analysis)
    comparisons=table(ANALYSIS/'library-coefficient-comparisons.csv',analysis)
    assert tuple(map(len,(times,cases,pairs,choices,checks,comparisons)))==(528,264,1584,24,144,12)
    meds={};fingerprints={}
    for row in times:
        ck=curve(row);n=int(row['n']);field=CLOCKS[row['clock']]
        rs=[indexed[(*ck,n,v,'timed',i)] for v in range(3) for i in range(2)]
        ns=[Q(r[field]) for r in rs];median=statistics.median(ns)
        assert int(row['observations'])==6 and Q(row['median_ns'])==median
        assert int(row['minimum_ns'])==min(ns) and int(row['maximum_ns'])==max(ns)
        assert int(row['N'])==rs[0]['N'];close(row['median_ns_per_N'],median/rs[0]['N'])
        k=sizekey(row);assert k not in meds;meds[k]=median
        fp=tuple(rs[0][x] for x in ('m','N','input_fingerprint','topology_fingerprint'))
        assert all(tuple(r[x] for x in ('m','N','input_fingerprint','topology_fingerprint'))==fp for r in rs)
        identity=(ck[0],ck[1],n);assert identity not in fingerprints or fingerprints[identity]==fp
        fingerprints[identity]=fp
    all_pairs={c:[] for c in CLOCKS};pair_index={}
    for row in pairs:
        f,g,o=row['family'],int(row['graph_seed']),row['size_order'];n=int(row['n'])
        v,i=int(row['invocation']),int(row['iteration']);clock=row['clock'];field=CLOCKS[clock]
        num=indexed[(f,g,o,'packed',n,v,'timed',i)][field]
        den=indexed[(f,g,o,'reference',n,v,'timed',i)][field]
        ratio=Q(num,den)
        assert int(row['packed_ns'])==num and int(row['reference_ns'])==den
        assert Q(int(row['exact_numerator']),int(row['exact_denominator']))==ratio
        close(row['packed_over_reference'],ratio)
        key=(f,g,o,clock,n,v,i);assert key not in pair_index;pair_index[key]=ratio
        all_pairs[clock].append(ratio)
    losses=[];largest=[];case_summary={}
    for row in cases:
        f,g,o,c,n=row['family'],int(row['graph_seed']),row['size_order'],row['clock'],int(row['n'])
        q=[pair_index[(f,g,o,c,n,v,i)] for v in range(3) for i in range(2)]
        paired=statistics.median(q);separate=meds[(f,g,o,'packed',c,n)]/meds[(f,g,o,'reference',c,n)]
        assert Q(int(row['paired_exact_numerator']),int(row['paired_exact_denominator']))==paired
        assert Q(int(row['separate_exact_numerator']),int(row['separate_exact_denominator']))==separate
        assert tuple(int(row[x]) for x in ('wins','ties','losses'))==tuple(sum(r<1 if op==0 else r==1 if op==1 else r>1 for r in q) for op in range(3))
        close(row['median_paired_ratio'],paired);close(row['ratio_of_separate_medians'],separate)
        record=dict(family=f,graph_seed=g,size_order=o,clock=c,n=n,ratio=float(separate),paired_ratio=float(paired),trial_wins=sum(x<1 for x in q))
        if separate>=1 or paired>=1:losses.append(record)
        if n==SIZES[-1]:largest.append(record)
    for c,qs in all_pairs.items():
        cc=[r for r in cases if r['clock']==c]
        case_summary[c]=dict(positions=len(cc),trial_pairs=len(qs),trial_wins=sum(q<1 for q in qs),trial_ties=sum(q==1 for q in qs),trial_losses=sum(q>1 for q in qs),
            separate_median_wins=sum(Q(int(r['separate_exact_numerator']),int(r['separate_exact_denominator']))<1 for r in cc),
            paired_median_wins=sum(Q(int(r['paired_exact_numerator']),int(r['paired_exact_denominator']))<1 for r in cc))
    choice_index={curve(r):r for r in choices};fit_index={(*curve(r),r['model']):r for r in checks}
    actual=[]
    for ck,(document,entry) in libraries.items():
        rows=document['benchmarks'];iterations=[r for r in rows if r.get('run_type')=='iteration']
        big=[r for r in rows if r.get('aggregate_name')=='BigO'];rms=[r for r in rows if r.get('aggregate_name')=='RMS']
        assert len(iterations)==33 and len(big)==len(rms)==1
        assert big[0]==entry['library_big_o'] and rms[0]==entry['library_rms']
        cpu=[];manual=[];seen=set()
        for row in iterations:
            n,m,v=int(row['vertices']),int(row['edges']),row['repetition_index'];N=n+m
            assert row['iterations']==2 and row['time_unit']=='ms' and (n,v) not in seen;seen.add((n,v))
            cpu.append((N,row['cpu_time']*1e6));manual.append((N,row['real_time']*1e6))
            exact=sum(Q(indexed[(*ck,n,v,'timed',i)]['elapsed_ns']) for i in range(2))/2
            assert abs(row['real_time']*1e6-float(exact))<1
        assert seen=={(n,v) for n in SIZES for v in range(3)}
        scores={name:fit(cpu,name) for name in MODELS};selected=min(MODELS,key=lambda name:scores[name][1])
        assert selected==big[0]['big_o']==choice_index[ck]['selected_model']
        coefficient,residual,_=scores[selected];manual_coefficient=fit(manual,selected)[0]
        close(coefficient,big[0]['cpu_coefficient']);close(manual_coefficient,big[0]['real_coefficient']);close(residual,rms[0]['rms'])
        for field,value in (('cpu_coefficient_ns',coefficient),('manual_coefficient_ns',manual_coefficient),('cpu_normalized_rms',residual)):close(choice_index[ck][field],value)
        for name,(co,rr,sse) in scores.items():
            exported=fit_index[(*ck,name)];close(exported['coefficient_ns'],co);close(exported['normalized_rms'],rr);close(exported['sse_seconds_squared'],sse/1e18)
            assert (exported['selected']=='True')==(name==selected)
        actual.append(dict(family=ck[0],graph_seed=ck[1],size_order=ck[2],policy=ck[3],model=selected,cpu_coefficient_ns=coefficient,manual_coefficient_ns=manual_coefficient,cpu_rms=residual))
    for row in comparisons:
        ck=(row['family'],int(row['graph_seed']),row['size_order'])
        a,b=(choice_index[(*ck,p)] for p in ('packed','reference'))
        assert row['packed_model']==a['selected_model'] and row['reference_model']==b['selected_model']
        assert a['selected_model']==b['selected_model'] and row['coefficient_comparison']=='same_model'
        for clock in ('cpu','manual'):close(row[clock+'_coefficient_packed_over_reference'],float(a[clock+'_coefficient_ns'])/float(b[clock+'_coefficient_ns']))
    adjacent=table(ADJACENT/'adjacent-growth.csv',adjacent_manifest);assert len(adjacent)==480
    adjacent_keys=set();last_intervals=[]
    for row in adjacent:
        ck=curve(row);clock=row['clock'];n0,n1=int(row['first_n']),int(row['last_n'])
        assert n1==2*n0 and n0 in SIZES[:-1]
        key=(*ck,clock,n0);assert key not in adjacent_keys;adjacent_keys.add(key)
        a,b=meds[(*ck,clock,n0)],meds[(*ck,clock,n1)]
        for prefix,n,t in (('first',n0,a),('last',n1,b)):
            fp=fingerprints[(ck[0],ck[1],n)]
            assert tuple(int(row[prefix+'_'+x]) for x in ('m','N','input_fingerprint','topology_fingerprint'))==fp
            assert Q(row[prefix+'_median_ns_exact'])==t and Q(row[prefix+'_median_ns'])==t
        N0,N1=int(row['first_N']),int(row['last_N']);assert N1==2*N0
        q=b/a;assert Q(row['time_ratio_exact'])==q and Q(row['rate_ratio_exact'])==q/2
        refs={'time_ratio':float(q),'rate_ratio':float(q/2),'local_alpha':math.log2(float(q)),
            'linear_time_ratio':2,'linear_rate_ratio':1,'linear_alpha':1,
            'nlogn_time_ratio':2*math.log2(N1)/math.log2(N0),'nlogn_rate_ratio':math.log2(N1)/math.log2(N0),
            'nlogn_alpha':math.log2(2*math.log2(N1)/math.log2(N0))}
        for name,value in refs.items():close(row[name],value)
        if n1==SIZES[-1] and ck[3]=='packed':last_intervals.append(dict(family=ck[0],graph_seed=ck[1],size_order=ck[2],clock=clock,time_ratio=float(q),rate_ratio=float(q/2),alpha=refs['local_alpha']))
    assert adjacent_keys=={(*ck,c,n) for ck in libraries for c in CLOCKS for n in SIZES[:-1]}
    for path,digest in bound.items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
    summary=dict(validation='pass',scope='Independent direct raw CSV/library JSON arithmetic; no native receipt/object revalidation.',
        native_rows=2376,warmups=792,native_points_checked=528,paired_trials_checked=1584,case_ratios_checked=264,
        actual_library_curves_checked=24,library_model_scores_checked=144,adjacent_intervals_checked=480,
        native=case_summary,models={p:dict(Counter(r['model'] for r in actual if r['policy']==p)) for p in ('reference','packed')},
        actual_choices=actual,nonwinning_cases=losses,largest_cases=largest,last_packed_intervals=last_intervals,input_sha256=bound)
    target=Path(__file__).with_name('INDEPENDENT_GOOGLE_ARITHMETIC_RESULTS.json')
    with target.open('x') as stream:json.dump(summary,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({k:summary[k] for k in ('validation','native_rows','native_points_checked','actual_library_curves_checked','adjacent_intervals_checked','native','models')},indent=2))


if __name__=='__main__':main()
