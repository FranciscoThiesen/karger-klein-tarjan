#!/usr/bin/env python3
"""Exact descriptive arithmetic for the frozen prefix working-set capture."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
RUNNER=Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/prefix_working_set/run.py')
SEEDS=(19000013,19000043)
CURVES=((SEEDS[0],'ascending'),(SEEDS[0],'descending'),(SEEDS[1],'descending'),(SEEDS[1],'ascending'))
CLOCKS=('wall','cpu')
COUNTS=dict(raw=480,calls=960,conditions=240,pairs=360,comparisons=120,anchors=120,footprints=120,curves=4,endpoints=8)


def require(ok,why):
    if not ok: raise ValueError(why)


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def exact(a,b): return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def integer(value): return type(value) is int and 0<=value<2**64


def strict_json(text):
    def unique(pairs):
        result={}
        for key,value in pairs:
            require(key not in result,'duplicate JSON key'); result[key]=value
        return result
    value=json.loads(text,object_pairs_hook=unique,
                     parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
    def finite(item):
        if type(item) is float: require(math.isfinite(item),'nonfinite JSON')
        elif type(item) is dict:
            for child in item.values(): finite(child)
        elif type(item) is list:
            for child in item: finite(child)
    finite(value); return value


def read(path):
    before=sha(path); value=strict_json(Path(path).read_text())
    require(sha(path)==before,'JSON changed while reading'); return value,before


def add(bound,path,digest=None):
    path=str(Path(path).resolve()); digest=sha(path) if digest is None else digest
    require(path not in bound or bound[path]==digest,'conflicting hash binding'); bound[path]=digest


def recheck(bound):
    for path,digest in bound.items(): require(sha(path)==digest,'artifact drift: '+path)


def median(values):
    values=sorted(Q(v) for v in values); require(bool(values),'empty median')
    middle=len(values)//2
    return values[middle] if len(values)%2 else (values[middle-1]+values[middle])/2


def fraction(row,name,value):
    value=Q(value); row[name+'_exact']=str(value); row[name]=float(value)


def paired(target,anchor):
    require(len(target)==len(anchor)==3 and all(integer(v) and v>0 for v in target+anchor),'three positive integer timings')
    ratios=[Q(t,a) for t,a in zip(target,anchor)]
    return dict(ratio_of_medians=median(target)/median(anchor),median_of_paired_ratios=median(ratios),
                minimum_paired_ratio=min(ratios),maximum_paired_ratio=max(ratios),
                target_faster=sum(v<1 for v in ratios),ties=sum(v==1 for v in ratios),target_slower=sum(v>1 for v in ratios))


def summarize(curves):
    """Independent arithmetic; CLI first obtains these rows via strict run.load.

    Synthetic helper tests cover this arithmetic, not the native-proof loader.
    Pairing uses matching repetition ordinals in sequential condition groups.
    """
    require(type(curves) is list and len(curves)==4,'four curves required')
    tables={name:[] for name in COUNTS}; stream_identities={}
    for ci,(rows,(seed,order)) in enumerate(zip(curves,CURVES)):
        require(len(rows)==120,'complete 120-row process required')
        widths=list(range(6,21)); widths=widths if order=='ascending' else widths[::-1]
        grouped={}; first=rows[0]
        process_fields='height n q seed order rotation cacheline_bytes page_bytes label_base_address pair_buffer_address full_label_bytes pair_buffer_bytes coverage_buffer_bytes coverage_buffer_address maximum_label_bits constructor_ns setup_ns'.split()
        process_signature=tuple(first[k] for k in process_fields)
        for index,row in enumerate(rows):
            position=index//8; cpos=(index%8)//4; rep=index%4
            condition='target' if cpos==(position+ci)%2 else 'anchor'
            width=widths[position] if condition=='target' else 6
            require(row['schema']=='kkt_prefix_working_set_row_v1' and row['validation']=='pass','raw status')
            expected=dict(height=22,n=(1<<23)-1,q=1<<20,seed=seed,order=order,rotation=ci,
                          position=position,target_bits=widths[position],condition_position=cpos,
                          condition=condition,width_bits=width,repetition=rep,warmup=rep==0,checksum=1<<20)
            require(all(type(row[k]) is type(v) and row[k]==v for k,v in expected.items()),'raw matrix/identity')
            require(tuple(row[k] for k in process_fields)==process_signature,'process metadata changed')
            require(all(integer(row[k]) and row[k]>0 for k in ('wall_ns','cpu_ns','unique_endpoints','touched_label_bytes','touched_cachelines','touched_pages')),'positive exact raw values')
            require(row['touched_label_bytes']==16*row['unique_endpoints']
                    and row['addressable_label_bytes']==32*(1<<width)
                    and row['touched_label_bytes']<=row['addressable_label_bytes'],'footprint arithmetic')
            sig=(row['stream_digest'],row['unique_endpoints'],row['touched_label_bytes'])
            require(stream_identities.setdefault((seed,width),sig)==sig,'same seed/mask stream mismatch')
            grouped.setdefault((position,condition),[]).append(row)
            tables['raw'].append(dict(curve_index=ci,**row))
            for clock in CLOCKS:
                call=dict(curve_index=ci,seed=seed,order=order,position=position,target_bits=widths[position],
                          condition_position=cpos,condition=condition,width_bits=width,repetition=rep,warmup=rep==0,
                          clock=clock,time_ns=row[clock+'_ns'],touched_label_bytes=row['touched_label_bytes'],
                          addressable_label_bytes=row['addressable_label_bytes'],stream_digest=row['stream_digest'])
                fraction(call,'ns_per_query',Q(row[clock+'_ns'],row['q'])); tables['calls'].append(call)
        tables['curves'].append(dict(curve_index=ci,**{k:first[k] for k in process_fields}))
        by_comparison={}; first_anchor={}
        for position,target_bits in enumerate(widths):
            common=dict(curve_index=ci,seed=seed,order=order,position=position,target_bits=target_bits)
            for condition in ('target','anchor'):
                group=grouped[position,condition]; sample=group[0]
                require([r['repetition'] for r in group]==[0,1,2,3],'condition call set')
                metadata='width_bits condition_position stream_digest unique_endpoints touched_label_bytes addressable_label_bytes cacheline_bytes page_bytes touched_cachelines touched_pages full_label_bytes pair_buffer_bytes coverage_buffer_bytes'.split()
                require(all(tuple(r[k] for k in metadata)==tuple(sample[k] for k in metadata) for r in group),'condition metadata drift')
                footprint=dict(**common,condition=condition,**{k:sample[k] for k in metadata})
                footprint['requested_cacheline_capacity_bytes']=sample['touched_cachelines']*sample['cacheline_bytes']
                footprint['requested_page_capacity_bytes']=sample['touched_pages']*sample['page_bytes']
                fraction(footprint,'label_coverage_fraction',Q(sample['touched_label_bytes'],sample['addressable_label_bytes']))
                tables['footprints'].append(footprint)
                for clock in CLOCKS:
                    values=[r[clock+'_ns'] for r in group[1:]]
                    cond=dict(**common,condition=condition,width_bits=sample['width_bits'],condition_position=sample['condition_position'],
                              clock=clock,median_ns=int(median(values)),minimum_ns=min(values),maximum_ns=max(values),warmup_ns=group[0][clock+'_ns'],
                              touched_label_bytes=sample['touched_label_bytes'],addressable_label_bytes=sample['addressable_label_bytes'])
                    for metric,value in (('median',median(values)),('minimum',min(values)),('maximum',max(values)),('warmup',group[0][clock+'_ns'])):
                        fraction(cond,metric+'_ns_per_query',Q(value)/sample['q'])
                    tables['conditions'].append(cond)
            for clock in CLOCKS:
                target=[r[clock+'_ns'] for r in grouped[position,'target'][1:]]
                anchor=[r[clock+'_ns'] for r in grouped[position,'anchor'][1:]]
                values=paired(target,anchor)
                comparison=dict(**common,clock=clock,target_touched_label_bytes=grouped[position,'target'][0]['touched_label_bytes'],
                                target_addressable_label_bytes=grouped[position,'target'][0]['addressable_label_bytes'])
                for name,value in values.items():
                    if type(value) is int: comparison[name]=value
                    else: fraction(comparison,name,value)
                fraction(comparison,'target_median_ns_per_query',median(target)/(1<<20))
                fraction(comparison,'anchor_median_ns_per_query',median(anchor)/(1<<20))
                tables['comparisons'].append(comparison); by_comparison[target_bits,clock]=comparison
                for rep,(t,a) in enumerate(zip(target,anchor),1):
                    pair=dict(**common,clock=clock,repetition=rep,target_ns=t,anchor_ns=a)
                    fraction(pair,'target_over_anchor',Q(t,a)); tables['pairs'].append(pair)
                first_anchor.setdefault(clock,median(anchor))
                anchor_row=dict(**common,clock=clock,reference_anchor_position=0)
                fraction(anchor_row,'median_ns_per_query',median(anchor)/(1<<20))
                fraction(anchor_row,'ratio_to_first_anchor',median(anchor)/first_anchor[clock])
                tables['anchors'].append(anchor_row)
        for clock in CLOCKS:
            low,high=[by_comparison[w,clock] for w in (6,20)]
            target_growth=Q(high['target_median_ns_per_query_exact'])/Q(low['target_median_ns_per_query_exact'])
            anchor_growth=Q(high['anchor_median_ns_per_query_exact'])/Q(low['anchor_median_ns_per_query_exact'])
            ratio_growth=Q(high['ratio_of_medians_exact'])/Q(low['ratio_of_medians_exact'])
            require(ratio_growth==target_growth/anchor_growth,'endpoint normalization identity')
            chronological=[r for r in tables['anchors'] if r['curve_index']==ci and r['clock']==clock]
            endpoint=dict(curve_index=ci,seed=seed,order=order,clock=clock,low_width_bits=6,high_width_bits=20)
            for name,value in (('target_high_over_low',target_growth),('anchor_at_high_over_low',anchor_growth),
                               ('ratio_high_over_low',ratio_growth),('last_over_first_anchor',Q(chronological[-1]['ratio_to_first_anchor_exact'])),
                               ('minimum_anchor_over_first',min(Q(r['ratio_to_first_anchor_exact']) for r in chronological)),
                               ('maximum_anchor_over_first',max(Q(r['ratio_to_first_anchor_exact']) for r in chronological))):
                fraction(endpoint,name,value)
            tables['endpoints'].append(endpoint)
    require({name:len(rows) for name,rows in tables.items()}==COUNTS,'complete exported matrices')
    outcomes={}
    for clock in CLOCKS:
        cases=[r for r in tables['comparisons'] if r['clock']==clock]
        outcomes[clock]={}
        for metric in ('ratio_of_medians','median_of_paired_ratios'):
            ratios=[Q(r[metric+'_exact']) for r in cases]
            outcomes[clock][metric]=dict(target_faster=sum(v<1 for v in ratios),ties=sum(v==1 for v in ratios),
                                        target_slower=sum(v>1 for v in ratios),minimum_exact=str(min(ratios)),maximum_exact=str(max(ratios)))
        outcomes[clock]['ordinal_pairs']={key:sum(r[key] for r in cases) for key in ('target_faster','ties','target_slower')}
    return dict(processes=4,warmups=120,timed_calls=360,table_rows=COUNTS,outcomes=outcomes,
                independence='four fresh processes; nested calls/widths are not independent samples',
                interpretation='descriptive query-locality diagnostic; no hardware attribution, full-solver or complexity claim'),tables


def inspect_capture(path):
    path=Path(path).resolve(); bound={}
    for p in (Path(__file__),HERE/'REPORTING.md',RUNNER): add(bound,p)
    spec=importlib.util.spec_from_file_location('working_set_analysis_native',RUNNER)
    runner=importlib.util.module_from_spec(spec); spec.loader.exec_module(runner)
    info,curves,proof=runner.load(path)
    for p,h in proof.items(): add(bound,p,h)
    summary,tables=summarize(curves)
    require(info['summary']['rows']==480,'native summary identity')
    recheck(bound); return summary,tables,bound


def cells(rows):
    require(bool(rows),'empty table')
    keys=list(rows[0]); require(all(list(row)==keys for row in rows),'table column drift')
    return keys,[{k:str(row[k]) for k in keys} for row in rows]


def write_csv(path,rows):
    keys,values=cells(rows)
    with Path(path).open('x',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=keys); writer.writeheader(); writer.writerows(values)


def check_csv(path,rows):
    keys,values=cells(rows)
    with Path(path).open(newline='') as source:
        reader=csv.DictReader(source)
        require(reader.fieldnames==keys,'CSV header differs/duplicates'); actual=list(reader)
    require(actual==values,'CSV cells differ from raw arithmetic')


def produce(capture,output):
    output=Path(output).resolve(); output.mkdir(parents=True,exist_ok=False); capture=Path(capture).resolve()
    info=dict(schema='kkt_prefix_working_set_analysis_v1',validation='running',capture_record=str(capture),tables={})
    try:
        info['capture_sha256']=sha(capture)
        summary,tables,bound=inspect_capture(capture)
        info.update(summary=summary,bound_sha256=bound)
        for name,rows in tables.items():
            path=output/(name+'.csv'); write_csv(path,rows)
            info['tables'][name]=dict(path=str(path),sha256=sha(path),rows=len(rows),columns=list(rows[0]))
        recheck(bound); require(sha(capture)==info['capture_sha256'],'capture drift'); info['validation']='pass'
    except BaseException as error:
        info.update(validation='failed',error=repr(error)); raise
    finally: (output/'analysis.json').write_text(json.dumps(info,indent=2,allow_nan=False)+'\n')


def load_analysis(path):
    path=Path(path).resolve(); info,digest=read(path)
    require(info.get('schema')=='kkt_prefix_working_set_analysis_v1' and info.get('validation')=='pass' and 'error' not in info,'failed analysis')
    require(sha(info['capture_record'])==info['capture_sha256'],'capture binding drift')
    summary,tables,bound=inspect_capture(info['capture_record'])
    require(exact(info['summary'],summary) and info['bound_sha256']==bound and set(info['tables'])==set(COUNTS),'analysis proof/summary/matrix differs')
    for name,rows in tables.items():
        expected=path.parent/(name+'.csv'); value=info['tables'][name]
        require(value['path']==str(expected) and value['rows']==len(rows) and value['columns']==list(rows[0]),'table declaration differs')
        add(bound,expected,value['sha256']); check_csv(expected,rows)
    add(bound,path,digest); recheck(bound); return info,tables,bound


def main():
    cli=argparse.ArgumentParser(); cli.add_argument('--capture',required=True,type=Path); cli.add_argument('--output',required=True,type=Path)
    args=cli.parse_args(); produce(args.capture,args.output)


if __name__=='__main__': main()
