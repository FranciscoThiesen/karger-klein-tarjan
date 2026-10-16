#!/usr/bin/env python3
"""Exact descriptive LCA branch counts. No elapsed-time or working-set analysis."""
import argparse
import csv
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BRANCHES=('same','adjacent','middle')
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
SIZES=(1024,16384,262144,1048576)
SEEDS=(19000013,19000043)
SCALARS=('builds','vertices','euler_entries','sparse_cells')
WEIGHTS=('vertices','euler_entries','sparse_cells')
IDENTITY=('family','n','m','graph_seed','sampling_seed','input_fingerprint','topology_fingerprint')


def require(ok,message):
    if not ok:raise ValueError(message)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def exact_ratio(a,b):return str(Fraction(a,b)) if b else None
def integer(value):return type(value) is int and value>=0


def summarize(buckets,denominator,input_queries):
    """Aggregate integer numerators first; never average per-bucket means."""
    result={name:sum(b[name] for b in buckets) for name in SCALARS}
    counts=[sum(b['queries'][i] for b in buckets) for i in range(3)]
    total=sum(counts);result.update(queries=total,queries_per_call_per_N=exact_ratio(total,denominator),
        share_of_input_queries=exact_ratio(total,input_queries))
    for name in WEIGHTS:
        weighted=[sum(b['query_weighted_'+name][i] for b in buckets) for i in range(3)]
        result['query_weighted_'+name]=sum(weighted)
        result['query_weighted_mean_'+name]=exact_ratio(sum(weighted),total)
        result[name+'_per_build']=exact_ratio(result[name],result['builds'])
        for i,branch in enumerate(BRANCHES):
            result[branch+'_query_weighted_'+name]=weighted[i]
            result[branch+'_query_weighted_mean_'+name]=exact_ratio(weighted[i],counts[i])
    for i,branch in enumerate(BRANCHES):
        result[branch+'_queries']=counts[i]
        result[branch+'_share']=exact_ratio(counts[i],total)
        result[branch+'_share_of_input_queries']=exact_ratio(counts[i],input_queries)
        result[branch+'_queries_per_call_per_N']=exact_ratio(counts[i],denominator)
    return result


def difference(a,b):
    if a is None or b is None:return None
    return str(Fraction(b)-Fraction(a))


def change(start,end,kind):
    result={name:start[name] for name in ('family','graph_seed','sampling_seed')}
    result.update(kind=kind,start_n=start['n'],end_n=end['n'],start_m=start['m'],end_m=end['m'],
                  start_N=start['N'],end_N=end['N'])
    deltas=[]
    for branch in BRANCHES:
        name=branch+'_share';delta=difference(start[name],end[name]);deltas.append(delta)
        result['start_'+name]=start[name];result['end_'+name]=end[name]
        result[branch+'_share_change']=delta
    result['branch_total_variation']=str(sum(abs(Fraction(x)) for x in deltas)/2) if all(x is not None for x in deltas) else None
    for name in ('queries_per_call_per_N',*('query_weighted_mean_'+w for w in WEIGHTS)):
        a,b=start[name],end[name]
        result['start_'+name]=a;result['end_'+name]=b;result[name+'_change']=difference(a,b)
        result[name+'_ratio']=str(Fraction(b)/Fraction(a)) if a is not None and b is not None and Fraction(a)!=0 else None
    return result


def build_tables(records):
    """Arithmetic over records already validated by run.load; no native work."""
    expected={(f,n,g) for f in FAMILIES for n in SIZES for g in SEEDS}
    require(len(records)==24,'need the complete 24-input matrix')
    tables={name:[] for name in ('inputs','branches','buckets','middle_levels','interval_changes','endpoint_changes')}
    seen=set();inputs={}
    for index,record in enumerate(records):
        raw=record['raw'];sidecar=record['sidecar']
        require(len(raw)==2 and [r['repetition'] for r in raw]==[0,1]
                and raw[0]['warmup'] is True and raw[1]['warmup'] is False,'two-call boundary')
        require(all(raw[0][name]==raw[1][name] for name in IDENTITY)
                and raw[0]['work']==raw[1]['work'] and len(raw[0]['work'])==65,'both raw rows must agree')
        common={name:raw[0][name] for name in IDENTITY}
        key=tuple(common[name] for name in ('family','n','graph_seed'))
        require(key in expected and key not in seen and common['sampling_seed']==3001,'duplicate/undeclared input')
        seen.add(key)
        require(all(integer(common[name]) for name in IDENTITY if name!='family')
                and common['m']==common['n']*(16 if common['family']=='gnm_random' else 32),'input dimensions')
        require(sidecar['schema']=='kkt_lca_branch_sidecar_v1' and sidecar['validation']=='observed'
                and sidecar['aggregation']=='whole_invocation' and sidecar['solver_calls']==2
                and sidecar['includes_warmup'] is True and sidecar['timing_usable'] is False
                and all(sidecar[k]==common[k] for k in ('family','n','graph_seed','sampling_seed')),'sidecar scope/identity')
        buckets=sidecar['buckets']
        require(len(buckets)==32 and [b['vertex_log2'] for b in buckets]==list(range(32)),'complete ordered bucket matrix')
        for b in buckets:
            require(all(integer(b[k]) for k in SCALARS),'noninteger construction counts')
            for name,width in [('queries',3),*[(f'query_weighted_{w}',3) for w in WEIGHTS],('middle_levels',32)]:
                require(len(b[name])==width and all(integer(v) for v in b[name]),'counter width/domain')
            require(sum(b['middle_levels'])==b['queries'][2],'bucket middle histogram mismatch')
        total=sum(sum(b['queries']) for b in buckets);N=common['n']+common['m']
        denominator=2*N
        common.update(case_index=index,N=N,solver_calls=2,includes_warmup=True,
                      normalization_input_units=denominator,counts_scope='whole_invocation')
        row={**common,**summarize(buckets,denominator,total)}
        for name,field in (('builds','lca_calls'),('vertices','lca_vertices'),('euler_entries','lca_euler_entries'),
                           ('sparse_cells','lca_sparse_cells'),('queries','lca_queries')):
            require(row[name]==sum(r['work'][field] for r in raw),'two-call raw count reconciliation')
        tables['inputs'].append(row);inputs[key]=row
        for branch in BRANCHES:
            branch_row={**common,'branch':branch,'queries':row[branch+'_queries'],'share':row[branch+'_share'],
                        'queries_per_call_per_N':row[branch+'_queries_per_call_per_N']}
            for name in WEIGHTS:
                branch_row['query_weighted_'+name]=row[branch+'_query_weighted_'+name]
                branch_row['query_weighted_mean_'+name]=row[branch+'_query_weighted_mean_'+name]
            tables['branches'].append(branch_row)
        for b in buckets:
            tables['buckets'].append({**common,'vertex_log2':b['vertex_log2'],**summarize([b],denominator,total)})
        for level in range(32):
            count=sum(b['middle_levels'][level] for b in buckets)
            tables['middle_levels'].append({**common,'middle_level':level,'queries':count,
                'share_of_middle_queries':exact_ratio(count,row['middle_queries']),
                'share_of_input_queries':exact_ratio(count,total),'queries_per_call_per_N':exact_ratio(count,denominator)})
    require(seen==expected,'missing input')
    for family in FAMILIES:
        for seed in SEEDS:
            for lo,hi in zip(SIZES,SIZES[1:]):
                tables['interval_changes'].append(change(inputs[(family,lo,seed)],inputs[(family,hi,seed)],'adjacent_sizes'))
            for lo in SIZES[:2]:
                tables['endpoint_changes'].append(change(inputs[(family,lo,seed)],inputs[(family,SIZES[-1],seed)],'endpoint'))
    require({name:len(rows) for name,rows in tables.items()}==dict(inputs=24,branches=72,buckets=768,
            middle_levels=768,interval_changes=18,endpoint_changes=12),'export matrix mismatch')
    return tables


def recheck(bound):
    for path,digest in bound.items():require(sha(path)==digest,'bound artifact changed: '+str(path))


def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')


def checked_capture(path):
    spec=importlib.util.spec_from_file_location('lca_counts_checked_runner',HERE/'run.py')
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    return runner.load(path)


def run(capture,out):
    capture=Path(capture).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    bound={str(path):sha(path) for path in (Path(__file__).resolve(),HERE/'test_analyze.py',HERE/'ANALYSIS.md')}
    info=dict(schema='kkt_lca_branch_analysis_v1',validation='running',capture=str(capture),timing_usable=False,
        counts_scope='two solver calls including one warmup; one aggregate observation per input',
        normalization='invocation queries / (2 * (n + m)); N includes input vertices and edges',
        undefined_ratios='JSON null; empty CSV cell; all defined ratios are exact reduced rational strings',
        interpretation='Descriptive query mixture and query-weighted table dimensions, not timing, peak/live memory, cache behavior or causality.',
        bound_sha256=bound,output_sha256={})
    write_json(out/'analysis.json',info)
    try:
        metadata,sidecars,checked=checked_capture(capture)
        for path,digest in checked.items():
            require(path not in bound or bound[path]==digest,'conflicting artifact identity');bound[path]=digest
        require(len(metadata['captures'])==len(sidecars)==24,'incomplete checked capture')
        records=[];sidecar_sources=[]
        (out/'sidecars').mkdir()
        for index,(item,sidecar) in enumerate(zip(metadata['captures'],sidecars)):
            raw_path=capture.parent/item['profile']/(item['label']+'.stdout')
            original=Path(item['sidecar'])
            require(str(raw_path) in bound and str(original) in bound
                    and sha(raw_path)==bound[str(raw_path)] and sha(original)==bound[str(original)],'unbound/changed raw sidecar')
            lines=raw_path.read_text().splitlines();require(len(lines)==3,'raw boundary changed')
            raw=[json.loads(line) for line in lines]
            require(raw[2]==sidecar and json.loads(original.read_text())==sidecar,'raw/sidecar drift after strict load')
            records.append(dict(raw=raw[:2],sidecar=sidecar))
            copied=out/'sidecars'/f'{index:02d}.json'
            with copied.open('xb') as stream:stream.write(original.read_bytes())
            require(sha(copied)==bound[str(original)],'copied sidecar differs')
            info['output_sha256'][str(copied.relative_to(out))]=sha(copied)
            sidecar_sources.append(dict(case_index=index,case=item['case'],original=str(original),raw_stdout=str(raw_path),
                                       original_sha256=bound[str(original)],copied=str(copied.relative_to(out))))
        tables=build_tables(records)
        for name,rows in tables.items():
            path=out/(name+'.csv')
            with path.open('x',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
            info['output_sha256'][path.name]=sha(path)
        write_json(out/'inputs.json',tables['inputs']);info['output_sha256']['inputs.json']=sha(out/'inputs.json')
        write_json(out/'sidecar_provenance.json',sidecar_sources)
        info['output_sha256']['sidecar_provenance.json']=sha(out/'sidecar_provenance.json')
        info.update(row_counts={name:len(rows) for name,rows in tables.items()},capture_sha256=sha(capture),
                    build_record=metadata['build_record'],build_record_sha256=metadata['build_record_sha256'],
                    accepted_build_sha256=metadata['accepted_build_sha256'])
        recheck(bound)
        for name,digest in info['output_sha256'].items():require(sha(out/name)==digest,'output drift')
        info['validation']='pass'
    except BaseException as error:info.update(validation='failed',error=repr(error));raise
    finally:write_json(out/'analysis.json',info)
    return info


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--capture',type=Path,required=True);cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args();result=run(args.capture,args.output)
    print(json.dumps(dict(validation=result['validation'],row_counts=result['row_counts'],timing_usable=False)))
