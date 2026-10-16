#!/usr/bin/env python3
"""Independent stdlib arithmetic checks; never imports experiment code or launches native work."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction as Q
import hashlib
import io
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
GRAPHS=(19000013,19000043)
SIZES=(1024,16384,262144,1048576)
KEYS=('family','n','graph_seed','sampling_seed')
IDENTITY=KEYS+('m','input_fingerprint','topology_fingerprint')
CLOCKS=('wall_ns','cpu_ns')
WORK=tuple(('kkt_calls kkt_vertices kkt_edges current_depth max_depth root_after_two_vertices root_after_two_edges '
    'contraction_calls contraction_vertices contraction_edges contraction_vertex_visits contraction_edge_visits contraction_arc_visits '
    'contraction_output_vertices contraction_output_edges isolation_calls isolation_vertex_visits isolation_edge_visits sampling_calls '
    'sampling_edge_visits sampled_edges kkt_edge_visits filtered_edges verifier_calls verifier_vertices verifier_edges verifier_forest_edges '
    'verifier_components verifier_tree_calls verifier_tree_vertices verifier_tree_edges verifier_vertex_visits verifier_edge_visits '
    'verifier_arc_visits verifier_queries fbt_calls fbt_input_vertices fbt_rounds fbt_round_vertices fbt_round_edges fbt_vertex_visits '
    'fbt_edge_visits fbt_arc_visits fbt_output_vertices path_init_vertices path_visit_vertices path_query_visits path_binary_search_calls '
    'path_binary_search_steps path_max_height median_entries lca_calls lca_queries lca_vertices lca_euler_entries lca_log_entries '
    'lca_block_scan_visits lca_sparse_cells lca_mask_slots lca_micro_tables lca_micro_cells initialized_slots edge_materializations '
    'hash_lookup_calls hash_insert_items').split())
PHASES=tuple('api input recursion contraction minimum_scan sampling isolation forest_recovery partition tree_setup fbt lca_build queries query_gather mark_scatter path_solve median_table path_walk filtering output'.split())


def need(ok,message):
    if not ok:raise ValueError(message)


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def json_read(text):
    def pairs(items):
        value={}
        for key,item in items:need(key not in value,'duplicate JSON key');value[key]=item
        return value
    return json.loads(text,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))


def read(path,bound,expected=None):
    path=Path(path).resolve();sha=digest(path)
    need(expected is None or sha==expected,'hash mismatch: '+str(path))
    need(str(path) not in bound or bound[str(path)]==sha,'conflicting input hash')
    value=path.read_text();need(digest(path)==sha,'input changed during read');bound[str(path)]=sha;return value


def exact(value):return json.dumps(value,sort_keys=True,allow_nan=False)

def key(row):return tuple(row[k] for k in KEYS)

def identity(row):return {k:row[k] for k in IDENTITY}|{'N':row['n']+row['m']}

def check_case(actual,declared):
    need(type(actual) is dict and exact(actual)==exact(declared),'typed declared case differs')


def check_identity(row,declared):
    check_case({k:row[k] for k in KEYS},declared)
    for name in ('m','input_fingerprint','topology_fingerprint'):
        need(type(row[name]) is int and 0<=row[name]<2**64,'invalid identity domain: '+name)


def join_inputs(campaigns):
    seen={}
    for campaign in campaigns.values():
        for uid,values in campaign['identities'].items():
            need(uid not in seen or exact(seen[uid])==exact(values),'shared input identity differs between campaigns')
            seen[uid]=values
    return len(seen)


def median(values):
    values=sorted(Q(x) for x in values);n=len(values);need(n>0,'empty median')
    return values[n//2] if n%2 else (values[n//2-1]+values[n//2])/2


def pair_stats(a,b):
    need(len(a)==len(b)>0,'unpaired observations')
    ratios=[Q(x,y) for x,y in zip(a,b)];ma,mb=median(a),median(b)
    return dict(observations=len(ratios),wins=sum(r<1 for r in ratios),ties=sum(r==1 for r in ratios),
        losses=sum(r>1 for r in ratios),minimum=min(ratios),median=median(ratios),maximum=max(ratios),
        numerator_median_ns=ma,denominator_median_ns=mb,median_paired_ratio=median(ratios),ratio_of_separate_medians=ma/mb)


def checks(actual,expected,where):
    need(set(actual)==set(expected),'CSV schema mismatch: '+where)
    for name,value in expected.items():
        saved=actual[name]
        if type(value) in (int,bool) or type(value) is str:ok=saved==str(value)
        else:
            try:ok=float(saved)==float(value)
            except (ValueError,TypeError):ok=False
        need(ok,'CSV value mismatch: '+where+'/'+name)


def contract(reference,candidate,old):
    for stats in (reference,candidate,old):
        need(type(stats) is dict and set(stats)==set(WORK),'65-counter schema mismatch')
        need(all(type(v) is int and 0<=v<2**64 for v in stats.values()),'counter domain')
    need(reference==old,'old/reference work differs')
    vertices=reference['lca_vertices']
    for name in WORK:
        expected=(3 if name=='initialized_slots' else 2 if name=='lca_block_scan_visits' else 0)*vertices
        need(candidate[name]-reference[name]==expected,'prefix/reference work differs: '+name)
    return vertices


def word_path_bound(n,stats):
    need(type(n) is int and n>0,'invalid bound input size')
    calls,height=stats['lca_calls'],stats['path_max_height']
    need(all(type(v) is int and 0<=v<2**64 for v in (calls,height)),'invalid bound counters')
    bound=(n-1).bit_length()+2*height
    return dict(lca_calls=calls,path_max_height=height,sufficient_label_bit_bound=bound,
        sufficient_word_path_guarantee=calls>0 and bound<=64,
        status='guaranteed_by_bound' if calls>0 and bound<=64 else 'bound_inconclusive' if calls>0 else 'no_helpers',
        interpretation='sufficient source-derived guarantee; not measured label width or fallback frequency')


def load(folder,mode,bound):
    info=json_read(read(folder/'analysis.json',bound))
    need(info['schema']=='kkt_prefix_analysis_v1' and info['validation']=='pass' and 'error' not in info,'incomplete analysis')
    need(info['native_execution'] is False and info['rows_removed']==info['rows_adjusted']==0,'adjusted analysis')
    cp=Path(info['capture']).resolve();capture=json_read(read(cp,bound,info['input_sha256'][str(cp)]))
    need(capture['schema']=='kkt_prefix_capture_v1' and capture['validation']=='pass' and 'error' not in capture and capture['mode']==mode
         and capture['native_process_may_still_be_running'] is False,'incomplete capture')
    build=Path(capture['build_record']).resolve();read(build,bound,capture['build_record_sha256'])
    policies=('old_parent','reference','prefix') if mode in ('work','control') else ('reference','prefix')
    reps=1 if mode=='work' else 3;sizes=(SIZES[0],SIZES[-1]) if mode=='control' else SIZES
    graphs=GRAPHS[:1] if mode=='control' else GRAPHS
    cases=[dict(family=f,n=n,graph_seed=g,sampling_seed=3001) for gi,g in enumerate(graphs)
           for n in (sizes if gi==0 else tuple(reversed(sizes))) for f in FAMILIES]
    dec=capture['declaration'];need(exact(dec['cases'])==exact(cases) and tuple(dec['policies'])==policies
        and dec['repetitions']==reps and dec['warmups']==1,'fixed matrix differs')
    need(dec['instrumentation']=={'work':'work','phase':'phase','timing':'reference','control':'reference'}[mode],'wrong instrumentation')
    expected={(key(c),p,r) for c in cases for p in policies for r in range(reps+1)}
    rows=[];by={};children=set();declared={key(c):c for c in cases}
    for item in capture['captures']:
        ck=key(item['case']);policy=item['policy']
        need(ck in declared and type(policy) is str and policy in policies,'unexpected child identity')
        check_case(item['case'],declared[ck])
        need(item['variant']==policy+'-'+dec['instrumentation'],'wrong child variant')
        need((ck,policy) not in children,'duplicate child');children.add((ck,policy))
        raw_path=Path(item['stdout']).resolve();receipt_path=Path(item['receipt']).resolve()
        receipt=json_read(read(receipt_path,bound,capture['bound_sha256'][str(receipt_path)]))
        need(receipt['validation']=='pass' and type(receipt['exit_code']) is int and receipt['exit_code']==0,'failed child in arithmetic input')
        stdout=read(raw_path,bound,capture['bound_sha256'][str(raw_path)])
        need(receipt['stdout_sha256']==bound[str(raw_path)],'receipt/raw hash mismatch')
        parsed=[json_read(line) for line in stdout.splitlines()];need(len(parsed)==reps+1,'missing raw call')
        for rep,row in enumerate(parsed):
            check_identity(row,declared[ck])
            need(row['schema']=='kkt_scaling_diagnostic_v1' and key(row)==ck and type(row['repetition']) is int and row['repetition']==rep
                 and row['warmup'] is (rep==0) and row['validation']=='pass','raw identity/repetition differs')
            need(all(type(row[k]) is int and row[k]>0 for k in CLOCKS),'invalid clocks')
            need(type(row['m']) is int and row['m']>=0,'invalid edge count')
            index=(ck,policy,rep);need(index not in by,'duplicate raw call');by[index]=row
            rows.append(dict(row,policy=policy,variant=item['variant'],case_index=cases.index(item['case'])))
    need(set(by)==expected and len(children)==len(cases)*len(policies),'incomplete raw matrix')
    for c in cases:
        ids={tuple(by[(key(c),p,r)][k] for k in IDENTITY) for p in policies for r in range(reps+1)}
        need(len(ids)==1,'input fingerprints differ')
    stored=json_read(read(folder/'all_raw_rows.json',bound,info['output_sha256']['all_raw_rows.json']))
    need(exact(stored)==exact(rows) and info['raw_rows']==len(rows)
         and info['warmup_rows']==len(children),'exported raw matrix differs')
    tables={}
    for name in ('work','prefix_deltas','prefix_totals','word_path_bound') if mode=='work' else ('phase_times','phase_deltas') if mode=='phase' else ('times','pairs','cases'):
        tables[name]=csv_read(read(folder/(name+'.csv'),bound,info['output_sha256'][name+'.csv']))
        need(len(tables[name])==info['tables'][name],'declared table size differs')
    identities={key(c):{name:by[(key(c),policies[0],0)][name] for name in IDENTITY} for c in cases}
    return dict(mode=mode,build=capture['build_record_sha256'],cases=cases,policies=policies,reps=reps,by=by,tables=tables,identities=identities)


def csv_read(text):
    reader=csv.DictReader(io.StringIO(text))
    need(reader.fieldnames is not None and len(reader.fieldnames)==len(set(reader.fieldnames)),'missing/duplicate CSV header')
    return list(reader)


def table_index(rows,names):
    result={}
    for row in rows:
        k=tuple(row[name] for name in names);need(k not in result,'duplicate CSV row');result[k]=row
    return result


def check_work(data):
    by=data['by'];index=table_index(data['tables']['work'],KEYS+('counter',))
    deltas=table_index(data['tables']['prefix_deltas'],KEYS)
    bounds=table_index(data['tables']['word_path_bound'],KEYS)
    need(len(index)==len(data['cases'])*65 and len(deltas)==len(data['cases'])
         and len(bounds)==len(data['cases']) and len(data['tables']['prefix_totals'])==1,'work table coverage')
    total_vertices=positive=0
    for case in data['cases']:
        stats={p:by[(key(case),p,1)]['work'] for p in data['policies']}
        for p in data['policies']:
            need(exact(by[(key(case),p,0)]['work'])==exact(stats[p]),'warmup work differs')
        a,b,o=(stats[p] for p in ('reference','prefix','old_parent'))
        vertices=contract(a,b,o);total_vertices+=vertices;positive+=vertices>0
        common=identity(by[(key(case),'reference',1)]);N=common['N']
        prefix=tuple(str(case[k]) for k in KEYS)
        checks(bounds[prefix],common|word_path_bound(case['n'],a),'word_path_bound')
        for name in WORK:
            special=name in ('initialized_slots','lca_block_scan_visits')
            charge=(3 if name=='initialized_slots' else 2 if name=='lca_block_scan_visits' else 0)*vertices
            rule=('exact_plus_three_lca_vertices' if name=='initialized_slots' else
                  'exact_plus_two_lca_vertices' if name=='lca_block_scan_visits' else 'exact_across_all_policies')
            expected=common|dict(counter=name,
                counter_contract=rule,
                reference_value=a[name],prefix_value=b[name],old_parent_value=o[name],
                reference_value_per_N=Q(a[name],N),prefix_value_per_N=Q(b[name],N),old_parent_value_per_N=Q(o[name],N),
                common_value='' if special else a[name],value_per_N='' if special else Q(a[name],N),
                prefix_minus_reference=b[name]-a[name],expected_delta=charge,
                policies_equal=a[name]==b[name],old_parent_reference_equal=True,all_repetitions_equal=True)
            checks(index[prefix+(name,)],expected,'work')
        expected=common|dict(reference_lca_vertices=vertices,
            expected_initialized_slots_delta=3*vertices,expected_lca_block_scan_visits_delta=2*vertices,
            initialized_slots_delta=b['initialized_slots']-a['initialized_slots'],
            lca_block_scan_visits_delta=b['lca_block_scan_visits']-a['lca_block_scan_visits'],
            expected_initialized_slots_delta_per_N=Q(3*vertices,N),
            expected_lca_block_scan_visits_delta_per_N=Q(2*vertices,N),positive_dispatch_witness=vertices>0)
        checks(deltas[prefix],expected,'prefix_deltas')
    need(positive>0,'no positive prefix construction witness')
    expected=dict(inputs=len(data['cases']),inputs_with_positive_delta=positive,
        added_initialized_slots=3*total_vertices,added_lca_block_scan_visits=2*total_vertices,
        expected_initialized_slots_delta=3*total_vertices,expected_lca_block_scan_visits_delta=2*total_vertices,
        reference_lca_vertices=total_vertices,
        old_parent_reference_exact_fields=65,prefix_reference_exact_fields=63,
        exact_delta_fields='initialized_slots,lca_block_scan_visits',
        rule='initialized_slots += 3*reference.lca_vertices; lca_block_scan_visits += 2*reference.lca_vertices')
    checks(data['tables']['prefix_totals'][0],expected,'prefix_totals')
    return expected


def check_timing(data):
    by=data['by'];policies=data['policies'];reps=data['reps'];tables=data['tables']
    comparisons=[('prefix','reference')]
    if 'old_parent' in policies:comparisons=[('old_parent','reference'),('prefix','reference'),('prefix','old_parent')]
    times=table_index(tables['times'],KEYS+('clock','policy'))
    pairs=table_index(tables['pairs'],KEYS+('clock','numerator_policy','denominator_policy','repetition'))
    cases=table_index(tables['cases'],KEYS+('clock','numerator_policy','denominator_policy'))
    need(len(times)==len(data['cases'])*2*len(policies) and len(pairs)==len(data['cases'])*2*len(comparisons)*reps
         and len(cases)==len(data['cases'])*2*len(comparisons),'timing table coverage')
    summaries=[];losses=[]
    for case in data['cases']:
        common=identity(by[(key(case),policies[0],1)]);prefix=tuple(str(case[k]) for k in KEYS);N=common['N']
        for clock in CLOCKS:
            calls={p:[by[(key(case),p,r)][clock] for r in range(1,reps+1)] for p in policies}
            for p,values in calls.items():
                checks(times[prefix+(clock,p)],common|dict(policy=p,clock=clock,observations=reps,minimum_ns=min(values),
                    median_ns=median(values),mean_ns=Q(sum(values),reps),maximum_ns=max(values),median_ns_per_N=median(values)/N),'times')
            for a,b in comparisons:
                stats=pair_stats(calls[a],calls[b]);row=common|dict(clock=clock,numerator_policy=a,denominator_policy=b)|stats
                checks(cases[prefix+(clock,a,b)],row,'cases')
                for r,(x,y) in enumerate(zip(calls[a],calls[b]),1):
                    ratio=Q(x,y);pair=common|dict(clock=clock,numerator_policy=a,denominator_policy=b,repetition=r,
                        numerator_ns=x,denominator_ns=y,ratio=ratio,exact_numerator=ratio.numerator,exact_denominator=ratio.denominator)
                    checks(pairs[prefix+(clock,a,b,str(r))],pair,'pairs')
                    if ratio>1:losses.append(dict(mode=data['mode'],kind='trial',**pair))
                summaries.append(dict(mode=data['mode'],**row))
    return summaries,losses


def check_phase(data):
    by=data['by'];reps=data['reps'];names=(*PHASES,'outside_collector','total')
    times=table_index(data['tables']['phase_times'],KEYS+('policy','phase'))
    deltas=table_index(data['tables']['phase_deltas'],KEYS+('numerator_policy','denominator_policy','phase'))
    need(len(times)==len(data['cases'])*2*len(names) and len(deltas)==len(data['cases'])*len(names),'phase table coverage')
    result=[]
    for case in data['cases']:
        common=identity(by[(key(case),'reference',1)]);prefix=tuple(str(case[k]) for k in KEYS);N=common['N'];totals={}
        for rep in range(reps+1):
            reference,candidate=(by[(key(case),policy,rep)]['phases'] for policy in ('reference','prefix'))
            need(set(reference)==set(candidate)==set(PHASES),'phase schema')
            for name in PHASES:
                a,b=reference[name]['calls'],candidate[name]['calls']
                need(all(type(v) is int and 0<=v<2**64 for v in (a,b)),'phase call domain')
                need(b==(2*a if name=='lca_build' else a),'phase call-count contract: '+name)
        for policy in ('reference','prefix'):
            for rep in range(reps+1):
                row=by[(key(case),policy,rep)]
                need(set(row['phases'])==set(PHASES),'phase schema')
                need(all(type(v['wall_ns']) is int and v['wall_ns']>=0 for v in row['phases'].values()),'phase duration domain')
                need(sum(v['wall_ns'] for v in row['phases'].values())==row['phase_total_ns']<=row['wall_ns'],'raw phase sum')
            for name in names:
                values=[]
                for rep in range(1,reps+1):
                    row=by[(key(case),policy,rep)]
                    values.append(row['wall_ns'] if name=='total' else row['wall_ns']-row['phase_total_ns']
                                  if name=='outside_collector' else row['phases'][name]['wall_ns'])
                totals[(policy,name)]=sum(values)
                checks(times[prefix+(policy,name)],common|dict(policy=policy,phase=name,observations=reps,
                    minimum_ns=min(values),median_ns=median(values),mean_ns=Q(sum(values),reps),maximum_ns=max(values),mean_ns_per_N=Q(sum(values),reps*N)),'phase_times')
        exact_parts={}
        for name in names:
            a,b=totals[('prefix',name)],totals[('reference',name)];value=Q(a-b,reps*N);exact_parts[name]=value
            expected=common|dict(phase=name,numerator_policy='prefix',denominator_policy='reference',mean_delta_ns_per_N=value,
                exact_numerator=value.numerator,exact_denominator=value.denominator,ratio_of_means=Q(a,b) if b else '',
                ratio_status='defined' if b else 'both_zero' if a==0 else 'zero_denominator')
            checks(deltas[prefix+('prefix','reference',name)],expected,'phase_deltas')
            result.append(common|dict(phase=name,mean_delta_ns_per_N=value,exact_numerator=value.numerator,exact_denominator=value.denominator))
        need(sum(v for k,v in exact_parts.items() if k!='total')==exact_parts['total'],'phase exact additivity')
    return result


def csv_write(path,rows):
    need(bool(rows),'empty report table')
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        writer.writerows({k:float(v) if isinstance(v,Q) else v for k,v in row.items()} for row in rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for mode in ('work','timing','phase','control'):parser.add_argument('--'+mode,type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);bound={}
    status=dict(schema='kkt_prefix_independent_arithmetic_v1',validation='running',input_sha256=bound,
        native_execution=False,experiment_modules_imported=False,rows_removed=0,rows_adjusted=0,
        limitation='Independent arithmetic and selected raw/metadata hashes; does not replace strict native build/ownership verification.',
        not_checked=['Custom fit/residual/endpoint CSVs','Optional minimum_scan_per_edge CSV'],invocation=sys.argv)
    try:
        for path in (Path(__file__),HERE/'ARITHMETIC_REVIEW.md',HERE/'test_verify_arithmetic.py'):read(path,bound)
        data={mode:load(getattr(args,mode).resolve(),mode,bound) for mode in ('work','timing','phase','control')}
        need(len({v['build'] for v in data.values()})==1,'analyses use different builds')
        status['shared_inputs_checked']=join_inputs(data)
        status['work_contract']=check_work(data['work']);summaries=[];losses=[]
        bounds=[identity(data['work']['by'][(key(case),'reference',1)])|
                word_path_bound(case['n'],data['work']['by'][(key(case),'reference',1)]['work'])
                for case in data['work']['cases']]
        csv_write(out/'sufficient-word-path-bound.csv',bounds)
        status['word_path_guarantee_note']='Sufficient bound only; not measured label widths or fallback counts.'
        status['phase_entry_note']='All rows including warmups: lca_build entries double; other phase calls equal. Durations are never divided by entry count.'
        for mode in ('timing','control'):
            a,b=check_timing(data[mode]);summaries.extend(a);losses.extend(b)
        phases=check_phase(data['phase'])
        csv_write(out/'all-case-comparisons.csv',summaries)
        if losses:csv_write(out/'all-trial-losses.csv',losses)
        case_losses=[dict(r,ratio_of_medians_loss=r['ratio_of_separate_medians']>1,median_paired_ratio_loss=r['median_paired_ratio']>1)
                     for r in summaries if r['ratio_of_separate_medians']>1 or r['median_paired_ratio']>1]
        if case_losses:csv_write(out/'all-case-losses.csv',case_losses)
        csv_write(out/'all-phase-differences.csv',phases)
        counts=[]
        for mode in ('timing','control'):
            keys=sorted({(r['clock'],r['numerator_policy'],r['denominator_policy']) for r in summaries if r['mode']==mode})
            for clock,a,b in keys:
                rows=[r for r in summaries if (r['mode'],r['clock'],r['numerator_policy'],r['denominator_policy'])==(mode,clock,a,b)]
                counts.append(dict(mode=mode,clock=clock,numerator_policy=a,denominator_policy=b,cases=len(rows),
                    case_wins=sum(r['ratio_of_separate_medians']<1 for r in rows),case_ties=sum(r['ratio_of_separate_medians']==1 for r in rows),
                    case_losses=sum(r['ratio_of_separate_medians']>1 for r in rows),
                    median_paired_case_wins=sum(r['median_paired_ratio']<1 for r in rows),
                    median_paired_case_ties=sum(r['median_paired_ratio']==1 for r in rows),
                    median_paired_case_losses=sum(r['median_paired_ratio']>1 for r in rows),trial_wins=sum(r['wins'] for r in rows),
                    trial_ties=sum(r['ties'] for r in rows),trial_losses=sum(r['losses'] for r in rows)))
        csv_write(out/'outcome-counts.csv',counts)
        for path,sha in bound.items():need(digest(path)==sha,'final arithmetic input drift')
        status.update(validation='pass',verified_tables={mode:{name:len(rows) for name,rows in value['tables'].items()} for mode,value in data.items()},
                      case_comparisons=len(summaries),trial_losses=len(losses),case_losses=len(case_losses),phase_differences=len(phases),outcomes=counts)
    except BaseException as error:status.update(validation='failed',error=repr(error));raise
    finally:
        status['output_sha256']={p.name:digest(p) for p in out.iterdir() if p.is_file()}
        (out/'review.json').write_text(json.dumps(status,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':main()
