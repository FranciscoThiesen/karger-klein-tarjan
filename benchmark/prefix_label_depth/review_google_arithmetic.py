#!/usr/bin/env python3
"""Independent small-file arithmetic review; never imports experiment code."""
import argparse
import csv
import io
from collections import Counter
from fractions import Fraction as Q
import hashlib
import json
import math
from pathlib import Path
import statistics

# Assertions are the inherited arithmetic oracle; never silently disable them.
if not __debug__:
    raise RuntimeError('Run this arithmetic checker without Python -O.')
FAMILIES = ('leaf_hierarchy4','leaf_shuffled4','gnm_random')
GRAPHS = (19000013,19000043)
ORDERS = ('ascending','descending')
POLICIES = ('reference','prefix')
SIZES = [2**b for b in range(10,21)]
CLOCKS = {'wall_ns':'elapsed_ns','cpu_ns':'process_cpu_elapsed_ns'}
MODELS = ('(1)','lgN','N','NlgN','N^2','N^3')
bound = {}


def read(path):
    path=Path(path).resolve()
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    assert str(path) not in bound or bound[str(path)] == digest
    bound[str(path)] = digest
    return data.decode()


def close(a,b,absolute=1e-12):
    assert math.isclose(float(a),float(b),rel_tol=3e-10,abs_tol=absolute),(a,b)


def strict_json(text):
    def pairs(items):
        out={}
        for key,value in items:
            if key in out: raise ValueError('duplicate JSON key')
            out[key]=value
        return out
    def nonfinite(value): raise ValueError('nonfinite JSON: '+value)
    return json.loads(text,object_pairs_hook=pairs,parse_constant=nonfinite)


def csv_rows(text):
    reader=csv.DictReader(io.StringIO(text,newline=''))
    assert reader.fieldnames and len(reader.fieldnames)==len(set(reader.fieldnames)), 'CSV header'
    rows=list(reader)
    assert all(None not in r and None not in r.values() for r in rows), 'CSV width'
    return rows


def table(path,manifest):
    text = read(path)
    assert manifest['output_sha256'][path.name] == bound[str(path)]
    return csv_rows(text)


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


def check_comparison(row,candidate,reference):
    same=candidate['selected_model']==reference['selected_model']
    assert row['coefficient_comparison']==('same_model' if same else 'different_models_not_comparable')
    for clock in ('cpu','manual'):
        value=row[clock+'_coefficient_prefix_over_reference']
        if same: close(value,float(candidate[clock+'_coefficient_ns'])/float(reference[clock+'_coefficient_ns']))
        else: assert value=='', 'coefficients with different bases are not comparable'
    close(row['reference_cpu_rms'],reference['cpu_normalized_rms'])
    close(row['prefix_cpu_rms'],candidate['cpu_normalized_rms'])


def paired_statistics(candidate,reference):
    assert len(candidate)==len(reference)==6
    assert all(type(v) is int and v>0 for v in candidate+reference)
    ratios=[Q(a,b) for a,b in zip(candidate,reference)]
    return dict(paired=statistics.median(ratios),
                separate=statistics.median([Q(v) for v in candidate])/statistics.median([Q(v) for v in reference]),
                minimum=min(ratios),maximum=max(ratios),wins=sum(q<1 for q in ratios),
                ties=sum(q==1 for q in ratios),losses=sum(q>1 for q in ratios))


def endpoint_rows(medians,fingerprints):
    """Both predeclared ranges, all families/seeds/orders/clocks; exact ratios from raw medians."""
    expected={(f,g,o,p,c,n) for f in FAMILIES for g in GRAPHS for o in ORDERS
              for p in POLICIES for c in CLOCKS for n in SIZES}
    assert set(medians)==expected and all(type(t) is Q and t>0 for t in medians.values())
    rows=[]
    for f in FAMILIES:
        for g in GRAPHS:
            for order in ORDERS:
                for clock in CLOCKS:
                    for lo in (1024,16384):
                        hi=1048576
                        row=dict(family=f,graph_seed=g,sampling_seed=3001,size_order=order,clock=clock,
                                 smallest_n=lo,largest_n=hi,numerator_policy='prefix',denominator_policy='reference',
                                 observations_per_endpoint=6)
                        for label,n in (('smallest',lo),('largest',hi)):
                            m,N,input_fp,topology_fp=fingerprints[(f,g,n)]
                            assert m==n*(16 if f=='gnm_random' else 32) and N==n+m
                            for name,value in (('m',m),('N',N),('input_fingerprint',input_fp),('topology_fingerprint',topology_fp)):
                                row[label+'_'+name]=value
                        rates={p:[medians[(f,g,order,p,clock,n)]/fingerprints[(f,g,n)][1] for n in (lo,hi)] for p in POLICIES}
                        growth={p:rates[p][1]/rates[p][0] for p in POLICIES}
                        ratios=[rates['prefix'][i]/rates['reference'][i] for i in (0,1)]
                        relative=growth['prefix']/growth['reference']; assert relative==ratios[1]/ratios[0]
                        values={}
                        for p in POLICIES:
                            values[p+'_low_ns_per_N'],values[p+'_high_ns_per_N']=rates[p]
                            values[p+'_normalized_growth']=growth[p]
                        values.update(ratio_of_separate_medians_low=ratios[0],ratio_of_separate_medians_high=ratios[1],
                                      relative_normalized_growth=relative,high_ratio_over_low_ratio=ratios[1]/ratios[0])
                        for name,value in values.items():
                            row[name]=float(value);row[name+'_exact_numerator']=value.numerator;row[name+'_exact_denominator']=value.denominator
                        rows.append(row)
    assert len(rows)==48
    return rows


def verify(capture_path,analysis_path,adjacent_path):
    """Return independently checked summary and complete plotting tables; no experiment imports."""
    bound.clear()
    read(__file__)
    capture_path,analysis_path,adjacent_path=(Path(p).resolve() for p in (capture_path,analysis_path,adjacent_path))
    CAPTURE,ANALYSIS,ADJACENT=capture_path.parent,analysis_path.parent,adjacent_path.parent
    capture=strict_json(read(capture_path))
    analysis=strict_json(read(analysis_path))
    adjacent_manifest=strict_json(read(adjacent_path))
    assert capture['schema']=='kkt_prefix_google_capture_v1'
    assert analysis['schema']=='kkt_prefix_google_analysis_v1' and analysis['native_execution'] is False
    assert adjacent_manifest['schema']=='kkt_adjacent_growth_v1' and adjacent_manifest['native_execution'] is False
    assert all(type(analysis[k]) is int and analysis[k]==v for k,v in
               (('raw_rows',2376),('warmup_rows',792),('rows_removed',0),('rows_adjusted',0)))
    assert all(type(adjacent_manifest[k]) is int and adjacent_manifest[k]==v for k,v in
               (('input_rows',528),('adjacent_rows',480),('rows_removed',0),('rows_adjusted',0)))
    assert analysis['input_sha256'][str(capture_path)]==bound[str(capture_path)]
    assert adjacent_manifest['input_sha256'][str(analysis_path)]==bound[str(analysis_path)]
    assert all(x['validation']=='pass' and 'error' not in x for x in (capture,analysis,adjacent_manifest))
    assert len(capture['captures'])==24
    expected_curves={(f,g,o,p) for f in FAMILIES for g in GRAPHS for o in ORDERS for p in POLICIES}
    original=[];libraries={}
    text_fields={'family','algorithm','size_order','phase','validation'}
    for entry in capture['captures']:
        spec=entry['spec'];ck=(spec['family'],spec['graph_seed'],spec['size_order'],entry['policy'])
        assert ck in expected_curves and ck not in libraries
        assert spec['sampling_seed']==3001 and spec['algorithm']=='kkt' and type(spec['graph_seed']) is int
        for key in ('raw_csv','benchmark_json'):
            path=Path(entry[key]);read(path)
            assert capture['bound_sha256'][str(path)]==bound[str(path)]
        document=strict_json(read(Path(entry['benchmark_json'])))
        libraries[ck]=(document,entry)
        for row in csv_rows(read(Path(entry['raw_csv']))):
            r={k:(v if k in text_fields else int(v)) for k,v in row.items()}
            r['policy']=entry['policy'];assert curve(r)==ck
            assert all(type(r[k]) is int and 0<=r[k]<(1<<64) for k in
                       ('n','m','N','input_fingerprint','topology_fingerprint'))
            assert all(type(r[k]) is int and r[k]>0 for k in ('elapsed_ns','process_cpu_elapsed_ns'))
            assert r['algorithm']=='kkt' and r['validation']=='pass' and r['sampling_seed']==3001
            assert r['m']==r['n']*(16 if r['family']=='gnm_random' else 32) and r['N']==r['n']+r['m']
            original.append(r)
    assert len(original)==2376 and sum(r['phase']=='warmup' for r in original)==792
    assert set(libraries)==expected_curves
    exported=strict_json(read(ANALYSIS/'all-raw-rows.json'))
    assert analysis['output_sha256']['all-raw-rows.json']==bound[str(ANALYSIS/'all-raw-rows.json')]
    assert json.dumps(exported,sort_keys=True,allow_nan=False)==json.dumps(original,sort_keys=True,allow_nan=False)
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
    expected_points={(*ck,c,n) for ck in expected_curves for c in CLOCKS for n in SIZES}
    for row in times:
        ck=curve(row);n=int(row['n']);field=CLOCKS[row['clock']]
        rs=[indexed[(*ck,n,v,'timed',i)] for v in range(3) for i in range(2)]
        ns=[Q(r[field]) for r in rs];median=statistics.median(ns)
        assert int(row['observations'])==6 and Q(row['median_ns'])==median
        assert int(row['minimum_ns'])==min(ns) and int(row['maximum_ns'])==max(ns)
        assert int(row['N'])==rs[0]['N'];close(row['median_ns_per_N'],median/rs[0]['N'])
        k=sizekey(row);assert k in expected_points and k not in meds;meds[k]=median
        fp=tuple(rs[0][x] for x in ('m','N','input_fingerprint','topology_fingerprint'))
        assert all(tuple(r[x] for x in ('m','N','input_fingerprint','topology_fingerprint'))==fp for r in rs)
        identity=(ck[0],ck[1],n);assert identity not in fingerprints or fingerprints[identity]==fp
        fingerprints[identity]=fp
    assert set(meds)==expected_points
    for row in original:
        fp=fingerprints[(row['family'],row['graph_seed'],row['n'])]
        assert tuple(row[x] for x in ('m','N','input_fingerprint','topology_fingerprint'))==fp
    assert adjacent_manifest['input_sha256'][str(ANALYSIS/'native-times.csv')]==bound[str(ANALYSIS/'native-times.csv')]
    # Every exported identity is rejoined to raw dimensions and both fingerprints.
    for row in times+cases+pairs:
        assert int(row['sampling_seed'])==3001
        fp=fingerprints[(row['family'],int(row['graph_seed']),int(row['n']))]
        assert tuple(int(row[x]) for x in ('m','N','input_fingerprint','topology_fingerprint'))==fp
    all_pairs={c:[] for c in CLOCKS};pair_index={}
    for row in pairs:
        f,g,o=row['family'],int(row['graph_seed']),row['size_order'];n=int(row['n'])
        v,i=int(row['invocation']),int(row['iteration']);clock=row['clock'];field=CLOCKS[clock]
        num=indexed[(f,g,o,'prefix',n,v,'timed',i)][field]
        den=indexed[(f,g,o,'reference',n,v,'timed',i)][field]
        ratio=Q(num,den)
        assert int(row['prefix_ns'])==num and int(row['reference_ns'])==den
        assert Q(int(row['exact_numerator']),int(row['exact_denominator']))==ratio
        close(row['prefix_over_reference'],ratio)
        key=(f,g,o,clock,n,v,i);assert key not in pair_index;pair_index[key]=ratio
        all_pairs[clock].append(ratio)
    losses=[];largest=[];case_summary={};seen_cases=set()
    for row in cases:
        f,g,o,c,n=row['family'],int(row['graph_seed']),row['size_order'],row['clock'],int(row['n'])
        casekey=(f,g,o,c,n);assert casekey not in seen_cases;seen_cases.add(casekey)
        assert int(row['observations'])==6
        q=[pair_index[(f,g,o,c,n,v,i)] for v in range(3) for i in range(2)]
        ns={p:[indexed[(f,g,o,p,n,v,'timed',i)][CLOCKS[c]] for v in range(3) for i in range(2)] for p in POLICIES}
        stats=paired_statistics(ns['prefix'],ns['reference'])
        paired,separate=stats['paired'],stats['separate']
        assert separate==meds[(f,g,o,'prefix',c,n)]/meds[(f,g,o,'reference',c,n)]
        assert Q(int(row['paired_exact_numerator']),int(row['paired_exact_denominator']))==paired
        assert Q(int(row['separate_exact_numerator']),int(row['separate_exact_denominator']))==separate
        assert tuple(int(row[x]) for x in ('wins','ties','losses'))==tuple(stats[x] for x in ('wins','ties','losses'))
        close(row['median_paired_ratio'],paired);close(row['ratio_of_separate_medians'],separate)
        close(row['minimum'],stats['minimum']);close(row['maximum'],stats['maximum'])
        assert Q(row['reference_median_ns'])==meds[(f,g,o,'reference',c,n)]
        assert Q(row['prefix_median_ns'])==meds[(f,g,o,'prefix',c,n)]
        record=dict(family=f,graph_seed=g,size_order=o,clock=c,n=n,ratio=float(separate),paired_ratio=float(paired),trial_wins=sum(x<1 for x in q))
        if separate>=1 or paired>=1:losses.append(record)
        if n==SIZES[-1]:largest.append(record)
    assert seen_cases=={(f,g,o,c,n) for f in FAMILIES for g in GRAPHS for o in ORDERS for c in CLOCKS for n in SIZES}
    assert set(pair_index)=={(*k,v,i) for k in seen_cases for v in range(3) for i in range(2)}
    for c,qs in all_pairs.items():
        cc=[r for r in cases if r['clock']==c]
        case_summary[c]=dict(positions=len(cc),trial_pairs=len(qs),trial_wins=sum(q<1 for q in qs),trial_ties=sum(q==1 for q in qs),trial_losses=sum(q>1 for q in qs),
            separate_median_wins=sum(Q(int(r['separate_exact_numerator']),int(r['separate_exact_denominator']))<1 for r in cc),
            paired_median_wins=sum(Q(int(r['paired_exact_numerator']),int(r['paired_exact_denominator']))<1 for r in cc))
    choice_index={curve(r):r for r in choices};fit_index={(*curve(r),r['model']):r for r in checks}
    assert len(choice_index)==24 and set(choice_index)==expected_curves
    assert len(fit_index)==144 and set(fit_index)=={(*ck,m) for ck in expected_curves for m in MODELS}
    assert all(int(r['sampling_seed'])==3001 for r in choices+checks+comparisons)
    actual=[]
    for ck,(document,entry) in libraries.items():
        rows=document['benchmarks'];iterations=[r for r in rows if r.get('run_type')=='iteration']
        big=[r for r in rows if r.get('aggregate_name')=='BigO'];rms=[r for r in rows if r.get('aggregate_name')=='RMS']
        assert len(iterations)==33 and len(big)==len(rms)==1
        assert big[0]==entry['library_big_o'] and rms[0]==entry['library_rms']
        assert big[0]['time_unit']=='ns'
        cpu=[];manual=[];seen=set()
        for row in iterations:
            n,m,v=int(row['vertices']),int(row['edges']),row['repetition_index'];N=n+m
            assert type(v) is int and row['iterations']==2 and row['time_unit']=='ms' and (n,v) not in seen;seen.add((n,v))
            assert m==n*(16 if ck[0]=='gnm_random' else 32)
            assert all(type(row[k]) in (int,float) and math.isfinite(row[k]) and row[k]>0 for k in ('cpu_time','real_time'))
            cpu.append((N,row['cpu_time']*1e6));manual.append((N,row['real_time']*1e6))
            exact=sum(Q(indexed[(*ck,n,v,'timed',i)]['elapsed_ns']) for i in range(2))/2
            assert abs(row['real_time']*1e6-float(exact))<1
        assert seen=={(n,v) for n in SIZES for v in range(3)}
        scores={name:fit(cpu,name) for name in MODELS};selected=min(MODELS,key=lambda name:scores[name][1])
        assert selected==big[0]['big_o']==choice_index[ck]['selected_model']
        coefficient,residual,_=scores[selected];manual_coefficient=fit(manual,selected)[0]
        close(coefficient,big[0]['cpu_coefficient'],1e-30);close(manual_coefficient,big[0]['real_coefficient'],1e-30);close(residual,rms[0]['rms'])
        assert choice_index[ck]['sizes']=='11' and choice_index[ck]['callbacks']=='33' and choice_index[ck]['manual_rms_exported']=='False'
        for field,value in (('cpu_coefficient_ns',coefficient),('manual_coefficient_ns',manual_coefficient),('cpu_normalized_rms',residual)):
            close(choice_index[ck][field],value,1e-30 if 'coefficient' in field else 1e-12)
        for name,(co,rr,sse) in scores.items():
            exported=fit_index[(*ck,name)];close(exported['coefficient_ns'],co,1e-30);close(exported['normalized_rms'],rr);close(exported['sse_seconds_squared'],sse/1e18)
            assert exported['selected'] in ('True','False')
            assert (exported['selected']=='True')==(name==selected)
        actual.append(dict(family=ck[0],graph_seed=ck[1],size_order=ck[2],policy=ck[3],model=selected,cpu_coefficient_ns=coefficient,manual_coefficient_ns=manual_coefficient,cpu_rms=residual))
    seen_comparisons=set()
    for row in comparisons:
        ck=(row['family'],int(row['graph_seed']),row['size_order'])
        assert ck not in seen_comparisons;seen_comparisons.add(ck)
        a,b=(choice_index[(*ck,p)] for p in ('prefix','reference'))
        assert row['prefix_model']==a['selected_model'] and row['reference_model']==b['selected_model']
        check_comparison(row,a,b)
    assert seen_comparisons=={(f,g,o) for f in FAMILIES for g in GRAPHS for o in ORDERS}
    adjacent=table(ADJACENT/'adjacent-growth.csv',adjacent_manifest);assert len(adjacent)==480
    adjacent_keys=set();last_intervals=[]
    for row in adjacent:
        ck=curve(row);clock=row['clock'];n0,n1=int(row['first_n']),int(row['last_n'])
        assert ck in expected_curves and clock in CLOCKS and int(row['sampling_seed'])==3001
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
        if n1==SIZES[-1] and ck[3]=='prefix':last_intervals.append(dict(family=ck[0],graph_seed=ck[1],size_order=ck[2],clock=clock,time_ratio=float(q),rate_ratio=float(q/2),alpha=refs['local_alpha']))
    assert adjacent_keys=={(*ck,c,n) for ck in libraries for c in CLOCKS for n in SIZES[:-1]}
    endpoints=endpoint_rows(meds,fingerprints)
    recheck(bound)
    summary=dict(schema='kkt_prefix_google_arithmetic_v1',validation='pass',native_execution=False,scope='Independent direct raw CSV/library JSON arithmetic; no native receipt/object revalidation.',
        native_rows=2376,warmups=792,native_points_checked=528,paired_trials_checked=1584,case_ratios_checked=264,
        actual_library_curves_checked=24,library_model_scores_checked=144,adjacent_intervals_checked=480,endpoint_comparisons_checked=48,
        native=case_summary,models={p:dict(Counter(r['model'] for r in actual if r['policy']==p)) for p in ('reference','prefix')},
        actual_choices=actual,nonwinning_cases=losses,largest_cases=largest,last_prefix_intervals=last_intervals,input_sha256=dict(bound))
    return summary,dict(times=times,cases=cases,pairs=pairs,choices=choices,fits=checks,
                        adjacent=adjacent,endpoints=endpoints)


def recheck(proof):
    for path,digest in proof.items(): assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest, 'input drift: '+path


def write_csv(path,rows):
    with path.open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','analysis','adjacent','output'): parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    record=dict(schema='kkt_prefix_google_arithmetic_v1',validation='running',native_execution=False)
    try:
        record,tables=verify(args.capture,args.analysis,args.adjacent)
        write_csv(out/'normalized-endpoints.csv',tables['endpoints'])
        recheck(record['input_sha256'])
        record['output_sha256']={'normalized-endpoints.csv':hashlib.sha256((out/'normalized-endpoints.csv').read_bytes()).hexdigest()}
    except BaseException as error:
        record.update(validation='failed',error=repr(error));raise
    finally:
        (out/'review.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:record[k] for k in ('validation','native_rows','actual_library_curves_checked','adjacent_intervals_checked','endpoint_comparisons_checked','native','models')},indent=2))


if __name__=='__main__':main()

