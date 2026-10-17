#!/usr/bin/env python3
"""Independent exact arithmetic over completed prefix phase/work artifacts only."""
from pathlib import Path
from fractions import Fraction as F
import csv, hashlib, json

ROOT=Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
RESULT=ROOT/'benchmark/results/prefix-label-depth-2026-10-16'
OUT=Path('/tmp/kkt-prefix-scaling-diagnosis')
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
GRAPHS=(19000013,19000043)
SIZES=(1024,16384,262144,1048576)
POLICIES=('reference','prefix')
PHASES=('query_gather','mark_scatter','contraction')
COUNTERS={'query_gather':'lca_queries','mark_scatter':'verifier_queries','contraction':'contraction_edges'}
bound={}

def read(path, expected=None):
    path=Path(path).resolve(); data=path.read_bytes(); h=hashlib.sha256(data).hexdigest()
    assert expected is None or h==expected, ('hash',str(path))
    assert str(path) not in bound or bound[str(path)]==h
    bound[str(path)]=h
    return data.decode()

def load(mode):
    folder=RESULT/(mode+'-analysis01'); meta=json.loads(read(folder/'analysis.json'))
    assert meta['schema']=='kkt_prefix_analysis_v1' and meta['validation']=='pass' and 'error' not in meta
    assert meta['native_execution'] is False and meta['rows_removed']==meta['rows_adjusted']==0
    cap_path=Path(meta['capture']).resolve(); cap=json.loads(read(cap_path,meta['input_sha256'][str(cap_path)]))
    assert cap['schema']=='kkt_prefix_capture_v1' and cap['mode']==mode and cap['validation']=='pass' and 'error' not in cap
    assert cap['native_process_may_still_be_running'] is False
    read(cap['build_record'],cap['build_record_sha256'])
    cases=cap['declaration']['cases']; assert len(cases)==24
    expected_cases={(f,n,g,3001) for f in FAMILIES for n in SIZES for g in GRAPHS}
    ck=lambda r:tuple(r[k] for k in ('family','n','graph_seed','sampling_seed'))
    assert {ck(c) for c in cases}==expected_cases
    policies=('old_parent','reference','prefix') if mode=='work' else POLICIES
    reps=1 if mode=='work' else 3
    assert cap['declaration']['policies']==list(policies) and cap['declaration']['repetitions']==reps
    assert cap['declaration']['warmups']==1
    rows=[]; keyed={}
    for item in cap['captures']:
        raw=Path(item['stdout']).resolve(); receipt_path=Path(item['receipt']).resolve()
        receipt=json.loads(read(receipt_path,cap['bound_sha256'][str(receipt_path)]))
        assert receipt['validation']=='pass' and type(receipt['exit_code']) is int and receipt['exit_code']==0
        parsed=[json.loads(line) for line in read(raw,cap['bound_sha256'][str(raw)]).splitlines()]
        assert receipt['stdout_sha256']==bound[str(raw)] and len(parsed)==reps+1
        for rep,row in enumerate(parsed):
            assert row['validation']=='pass' and row['warmup'] is (rep==0) and type(row['repetition']) is int and row['repetition']==rep
            assert ck(row)==ck(item['case']) and item['policy'] in policies
            assert row['m']==row['n']*(16 if row['family']=='gnm_random' else 32)
            idx=(*ck(row),item['policy'],rep); assert idx not in keyed; keyed[idx]=row
            rows.append(dict(row,policy=item['policy'],variant=item['variant'],case_index=cases.index(item['case'])))
    assert set(keyed)=={(*k,p,r) for k in expected_cases for p in policies for r in range(reps+1)}
    exported=json.loads(read(folder/'all_raw_rows.json',meta['output_sha256']['all_raw_rows.json']))
    assert rows==exported and len(rows)==meta['raw_rows']
    return keyed,meta,cap['build_record_sha256']

def save(name, rows):
    with (OUT/(name+'.csv')).open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader()
        writer.writerows(rows)

def exact_fields(row, **values):
    for name,value in values.items():
        value=F(value); row[name]=float(value);row[name+'_exact']=str(value)
    return row

def main():
    OUT.mkdir(exist_ok=False)
    read(__file__)
    for source in ('verifier/verifier_v2.cpp','verifier/experimental_prefix_label_depth.hpp',
                   'verifier/experimental_depth_queries.hpp','verifier/experimental_compressed_queries.hpp',
                   'kkt/experimental_multigraph_contraction.hpp','common/phase_stats.hpp'):
        read(ROOT/source)
    work,wm,wb=load('work');phase,pm,pb=load('phase');assert wb==pb
    points=[]; indexed={};all_phases=[]
    ident_fields=('family','n','m','graph_seed','sampling_seed','input_fingerprint','topology_fingerprint')
    for family in FAMILIES:
      for graph in GRAPHS:
       for n in SIZES:
        k=(family,n,graph,3001); reference=work[(*k,'reference',1)];wref=reference['work']
        assert len(wref)==65
        for policy in ('old_parent',*POLICIES):
            w=work[(*k,policy,1)]['work'];assert set(w)==set(wref)
            assert all(type(v) is int and 0<=v<2**64 for v in w.values())
            assert work[(*k,policy,0)]['work']==w
            for field in w:
                delta=(3 if field=='initialized_slots' else 2 if field=='lca_block_scan_visits' else 0)*wref['lca_vertices'] if policy=='prefix' else 0
                assert w[field]-wref[field]==delta
        assert wref['verifier_queries']==2*wref['lca_queries']>0
        for rep in range(4):
            pa,pbrow=(phase[(*k,p,rep)]['phases'] for p in POLICIES)
            assert set(pa)==set(pbrow) and len(pa)==20
            for name in pa:assert pbrow[name]['calls']==pa[name]['calls']*(2 if name=='lca_build' else 1)
        for policy in POLICIES:
            w=work[(*k,policy,1)]['work'];N=n+reference['m']
            calls=[phase[(*k,policy,r)] for r in range(4)]
            for row in calls:
                assert all(row[x]==reference[x] for x in ident_fields)
                assert all(type(v['wall_ns']) is int and v['wall_ns']>=0 for v in row['phases'].values())
                assert sum(v['wall_ns'] for v in row['phases'].values())==row['phase_total_ns']<=row['wall_ns']
            common={x:reference[x] for x in ident_fields};common.update(N=N,policy=policy,observations=3)
            total=F(sum(r['wall_ns'] for r in calls[1:]),3)
            for name in (*calls[0]['phases'],'outside_collector','total'):
                durations=[r['wall_ns'] if name=='total' else r['wall_ns']-r['phase_total_ns'] if name=='outside_collector' else r['phases'][name]['wall_ns'] for r in calls[1:]]
                mean=F(sum(durations),3)
                all_phases.append(exact_fields(dict(common,phase=name),mean_ns=mean,mean_ns_per_N=mean/N,fraction_of_total=mean/total))
            for name in PHASES:
                events=w[COUNTERS[name]];assert events>0
                durations=[r['phases'][name]['wall_ns'] for r in calls[1:]];mean=F(sum(durations),3)
                row=dict(common,phase=name,counter=COUNTERS[name],events=events,
                    minimum_phase_ns=min(durations),maximum_phase_ns=max(durations),
                    lca_queries=w['lca_queries'],verifier_queries=w['verifier_queries'],
                    contraction_vertices=w['contraction_vertices'],contraction_vertex_visits=w['contraction_vertex_visits'],
                    contraction_edge_visits=w['contraction_edge_visits'],contraction_output_edges=w['contraction_output_edges'])
                exact_fields(row,mean_ns=mean,mean_ns_per_N=mean/N,events_per_N=F(events,N),mean_ns_per_event=mean/events,
                    contraction_vertex_visits_per_input_edge=F(w['contraction_vertex_visits'],w['contraction_edges']))
                points.append(row);indexed[(family,graph,n,policy,name)]=(mean,N,events)
    assert len(points)==144 and len(all_phases)==1056
    endpoints=[]
    for family in FAMILIES:
     for graph in GRAPHS:
      for policy in POLICIES:
       for name in PHASES:
        for low in SIZES[:2]:
            a,N0,q0=indexed[(family,graph,low,policy,name)];b,N1,q1=indexed[(family,graph,SIZES[-1],policy,name)]
            w0,w1=F(q0,N0),F(q1,N1);r0,r1=a/q0,b/q1
            wg,rg=w1/w0,r1/r0;tg=(b/N1)/(a/N0);assert tg==wg*rg
            dw=(w1-w0)*(r0+r1)/2;dr=(r1-r0)*(w0+w1)/2;dt=b/N1-a/N0;assert dt==dw+dr
            row=dict(family=family,graph_seed=graph,sampling_seed=3001,policy=policy,phase=name,counter=COUNTERS[name],
                smallest_n=low,largest_n=SIZES[-1],smallest_N=N0,largest_N=N1,smallest_events=q0,largest_events=q1)
            exact_fields(row,low_events_per_N=w0,high_events_per_N=w1,events_per_N_growth=wg,
                low_ns_per_event=r0,high_ns_per_event=r1,ns_per_event_growth=rg,time_per_N_growth=tg,
                low_ns_per_N=a/N0,high_ns_per_N=b/N1,delta_ns_per_N=dt,work_factor_delta_ns_per_N=dw,rate_factor_delta_ns_per_N=dr)
            endpoints.append(row)
    assert len(endpoints)==72
    # Independent join to every exported phase mean, not only selected phases.
    exported=list(csv.DictReader(read(RESULT/'phase-analysis01/phase_times.csv',pm['output_sha256']['phase_times.csv']).splitlines()))
    ex={(r['family'],int(r['n']),int(r['graph_seed']),r['policy'],r['phase']):r for r in exported}
    assert len(ex)==len(exported)==1056
    for r in all_phases:
        x=ex[(r['family'],r['n'],r['graph_seed'],r['policy'],r['phase'])]
        assert float(x['mean_ns'])==r['mean_ns'] and float(x['mean_ns_per_N'])==r['mean_ns_per_N']
    save('all-points',points);save('all-endpoints',endpoints);save('all-phase-composition',all_phases)
    for path,h in bound.items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h
    record=dict(schema='kkt_prefix_scaling_diagnosis_v1',validation='pass',native_execution=False,experiment_imports=False,
        scope='Independent raw/selected hash and exact arithmetic check; not native gate or hardware-cause verification.',
        raw_work_rows=len(work),raw_phase_rows=len(phase),point_rows=len(points),endpoint_rows=len(endpoints),phase_composition_rows=len(all_phases),
        work_contract='old_parent/reference all65 exact; prefix63exact plus3V initialized and2V scans; eachwarmup exact',
        phase_contract='allcalls includingwarmups same counts except2x prefix lca_build',normalization='N=n+m; meanof3timedphasecalls',
        denominator_semantics={'query_gather':'oneLCAperexaminededge; phasealsoincludesancestorsstore,2requestregistrations/assertions',
            'mark_scatter':'verifier_queries equals2*lca_queries inall24inputs; oneunitperendpointlookup, phasealsoincludesedgeaccess/marking',
            'contraction':'summedinputedgesoncepercontraction; exclusivephaseexcludesminimum_scan butmixesvertexwalks,edgepasses,allocation/output; scaledenominatoronly'},
        input_sha256=bound,build_record_sha256=wb,outputs_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()})
    (OUT/'analysis.json').write_text(json.dumps(record,indent=2)+'\n')
    for r in endpoints:
        if r['phase']=='query_gather':print(r['family'],r['graph_seed'],r['policy'],r['smallest_n'],
            'Q/N',round(r['events_per_N_growth'],6),'ns/Q',round(r['ns_per_event_growth'],6),'T/N',round(r['time_per_N_growth'],6),
            'low/highnsQ',round(r['low_ns_per_event'],4),round(r['high_ns_per_event'],4))

if __name__=='__main__':main()
