#!/usr/bin/env python3
"""Generate the complete diagnostic report only from explicitly bound closed results."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import io
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds')
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
SEEDS=('19000013','19000043');SIZES=('1024','16384','262144','1048576')
METRICS=('instructions_per_N','cycles_per_instruction','cycles_per_N','cpu_ns_per_N','wall_ns_per_N')
NAMES=dict(zip(FAMILIES,('Hierarchy','Shuffled weights','Random')))
BOUND={}
def need(ok,why):
    if not ok:raise RuntimeError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def raw(p,expected=None):
    p=Path(p).resolve();data=p.read_bytes();h=hashlib.sha256(data).hexdigest()
    need(expected is None or h==expected,'input changed: '+str(p));need(str(p) not in BOUND or BOUND[str(p)]==h,'input drift')
    BOUND[str(p)]=h;return data
def read(p,expected=None):return json.loads(raw(p,expected))
def passed(record):need(record.get('validation')=='pass' and 'error' not in record,'incomplete record');return record
def ratio(r,k):return F(r['fused_over_reference_coherent_'+k+'_exact'])
def label(r):return NAMES[r['family']]+' G'+str(1 if r['graph_seed']==SEEDS[0] else 2)
def link(path):return '../../benchmark/results/fused-boruvka-rusage-2026-10-17/'+path
def table(header,rows):return '| '+' | '.join(header)+' |\n| '+' | '.join(['---']*len(header))+' |\n'+''.join('| '+' | '.join(row)+' |\n' for row in rows)
def fmt(value,places=3):return 'undefined' if value in ('',None) else f'{float(F(value)):.{places}f}'

def host_rows(mapping):
    from datetime import datetime
    result=[]
    for path,h in mapping.items():
        r=read(path,h);v=r['load_average'];need(len(v)==3 and all(type(x) in (float,int) and x>=0 for x in v) and type(r['logical_cpus']) is int and r['logical_cpus']>0 and r['quietness']=='unverified','sparse host shape')
        datetime.fromisoformat(r['utc']);result.append((path,r))
    return sorted(result,key=lambda x:x[1]['utc'])

def replicate(binding):
    records=binding['records02'];need(all(type(v['sha256']) is str and len(v['sha256'])==64 for v in records.values()),'pending replicate closed bindings')
    values={k:read(v['path'],v['sha256']) for k,v in records.items()}
    info=passed(values['analysis']);cap=passed(values['capture']);audit=passed(values['audit']);qa=passed(values['visual_review']);render=values['render']
    need(info['schema']=='kkt_fused_boruvka_rusage_arithmetic_v1' and info['candidate_policy']=='fused' and info['reference_policy']=='fresh_composed_prefix031' and info['table_rows']==dict(calls=144,cases=48,pairs=24,adjacent=36,endpoints=24),'replicate matrix')
    need(audit['cells_checked']==27000 and len(cap['captures'])==48 and cap['owned_groups_empty'] is True and cap['native_process_may_still_be_running'] is False,'replicate audit/ownership')
    first=read(binding['records']['capture']['path'],binding['records']['capture']['sha256'])
    need(cap['build_record_sha256']==first['build_record_sha256'] and cap['declaration']==first['declaration'],'identical repeat binaries and schedule')
    for k in ('capture','analysis'):need(audit['input_sha256'][records[k]['path']]==records[k]['sha256'],'replicate audit join')
    for n,v in audit['tables'].items():need(v['sha256']==info['output_sha256'][n+'.csv'],'replicate CSV join')
    need(render['validation']=='rendered_pending_visual_review' and render['cases']==24 and render['plotted_values']==72 and render['input_sha256'][records['analysis']['path']]==records['analysis']['sha256'],'replicate figure join')
    fig=Path(records['render']['path']).parent
    need(qa['render_sha256']==records['render']['sha256'] and qa['png_sha256']==sha(fig/'paired-counter-cost.png'),'replicate QA')
    for n,h in render['output_sha256'].items():raw(fig/n,h)
    base=Path(records['analysis']['path']).parent
    for n,h in info['output_sha256'].items():raw(base/n,h)
    def rows(n):return list(csv.DictReader(io.StringIO(raw(base/(n+'.csv')).decode())))
    pair,case,endpoints,calls=rows('pairs'),rows('cases'),rows('endpoints'),rows('calls')
    need((len(pair),len(case),len(endpoints),len(calls))==(24,48,24,144),'repeat tables')
    pair.sort(key=lambda r:(FAMILIES.index(r['family']),SEEDS.index(r['graph_seed']),int(r['n'])))
    largest=[r for r in pair if r['n']=='1048576'];by={(r['policy'],r['family'],r['graph_seed'],r['n']):r for r in case}
    hosts=host_rows(binding['host_sha25602']);counts=[sum(ratio(r,k)<1 for r in pair) for k in METRICS]
    text='\n## Predeclared full replicate: capture02\n\nThis is a separate unchanged 24-case / 48-child / 144-call campaign using the same passed binaries and declaration. It was predeclared after the first rate discontinuity, not selected from winning cases. Capture01 remains intact; there is no pooled estimator or corrected-clock result. Sparse one-minute load was '+', '.join(f"{r['load_average'][0]:.2f} at {r['utc']} ({r['logical_cpus']} logical CPUs)" for _,r in hosts)+'. Host quietness remains unverified.\n\n'
    raw_groups=[]
    for launch in (0,24,47):
        item=cap['captures'][launch];raw_groups.append([json.loads(line) for line in raw(item['stdout'],item['stdout_sha256']).splitlines()])
    item=cap['captures'][24];receipt=read(item['receipt'],cap['bound_sha256'][item['receipt']])
    campaign_uptime=F(cap['finished_monotonic_ns']-cap['started_monotonic_ns'],1_000_000_000)
    solver_utc=F(raw_groups[2][-1]['utc_end_ns']-raw_groups[0][0]['utc_start_ns'],1_000_000_000)
    child_uptime=F(receipt['finished_monotonic_ns']-receipt['started_monotonic_ns'],1_000_000_000)
    child_utc=F(raw_groups[1][-1]['utc_end_ns']-raw_groups[1][0]['utc_start_ns'],1_000_000_000)
    text+='**Capture02 timing quality is rejected: confirmed thermal-sleep contamination.** The Python campaign clock records '+fmt(campaign_uptime,3)+' seconds while first-to-last solver UTC spans '+fmt(solver_utc,3)+' seconds. Child 24 records '+fmt(child_uptime,3)+' seconds in its receipt versus '+fmt(child_utc,3)+' seconds across its raw solver UTC intervals. The capture passed the original validator, whose timeout clock measured awake uptime; that status does not establish a 300-second suspend-inclusive bound. A separate timing-quality rejection applies without changing any original record. Receipts are not rewritten. The long warmup wall observation is retained and is not claimed as equivalent CPU work. No suspension interval is subtracted or used to correct either clock.\n\n'
    text+='Root’s bounded pmset log records Sleep at 2026-10-17 08:01:06 -0700, reason Dark Wake Thermal Emergency, followed by DarkWake at 08:16:48 after 942 seconds. This establishes thermal-sleep contamination beyond the counter-rate inference. [Bounded log and command provenance]('+link('sleep-evidence01/PROVENANCE.json')+'); [clock arithmetic]('+link('clock-domain-audit01/NOTE.md')+'); [primary-source clock semantics]('+link('darwin-clock-source-audit01/NOTE.md')+'). The separate [timing-quality sidecar]('+link('TIMING_QUALITY.json')+') preserves the original validation outcomes.\n\n'
    text+='Capture02 lower-value counts for I/N, C/I, C/N, CPU/N and wall/N are respectively '+', '.join(str(x)+'/24' for x in counts)+'. Below-one paired ratios do not remove the observed rate confounding.\n\n'
    text+=table(['Input','n','I/N','C/I','C/N','CPU/N','wall/N'],[[label(r),f"{int(r['n']):,}"]+[f'{float(ratio(r,k)):.6f}' for k in METRICS] for r in pair])
    text+='\n![Capture02 all paired counters]('+link('figures02/paired-counter-cost.png')+')\n\nThe second figure is separately rendered and root-QA bound; it contains only I/CPI/C. Clock reversals remain in the table.\n\n'
    text+='Largest absolute values, reference → fused; CPU/wall are seconds per measured call:\n\n'
    text+=table(['Input','I/N','C/I','C/N','CPU seconds','Wall seconds'],[[label(r)]+[' → '.join(fmt(by[pol,r['family'],r['graph_seed'],r['n']]['coherent_'+k+'_exact']) for pol in ('reference','fused')) for k in METRICS[:3]]+[' → '.join(fmt(F(int(by[pol,r['family'],r['graph_seed'],r['n']]['sum_'+k+'_ns']),2_000_000_000),6) for pol in ('reference','fused')) for k in ('cpu','wall')] for r in largest])
    for lo in ('1024','16384'):
        text+=f'\nCapture02 growth {int(lo):,} → 1,048,576, reference → fused:\n\n'
        text+=table(['Input','I/N','C/I','C/N','CPU/N','wall/N'],[[label(r)]+[' → '.join(fmt(next(x for x in endpoints if x['policy']==pol and x['family']==r['family'] and x['graph_seed']==r['graph_seed'] and x['n_lo']==lo)['coherent_'+k+'_growth_exact']) for pol in ('reference','fused')) for k in METRICS] for r in largest])
    rows6=sorted((r for r in calls if r['family']=='leaf_hierarchy4' and r['graph_seed']==SEEDS[1] and r['n']=='1048576'),key=lambda r:(int(r['launch_index']),int(r['repetition'])))
    need(len(rows6)==6,'replicate six raw hierarchy calls')
    text+='\nHierarchy G2/1M again has a material clock/counter mismatch, now in the opposite paired direction. All six raw calls below retain the extremely long reference warmup wall time; it is not a measured sample and is not deleted from the record. Measured reference calls also differ in counted rate from fused calls. This is not evidence that the candidate acquired a true wall-time speedup equal to that paired ratio.\n\n'
    text+=table(['Launch','Policy','Repetition','Warmup','CPU seconds','Wall seconds','C/CPU_ns','P cycle share','P time share'],[[r['launch_index'],r['policy'],r['repetition'],r['warmup'],fmt(F(int(r['cpu_ns']),1_000_000_000),6),fmt(F(int(r['wall_ns']),1_000_000_000),6),fmt(F(int(r['cycles']),int(r['cpu_ns'])),6),fmt(r['p_cycle_share_exact'],6),fmt(r['p_time_share_exact'],6)] for r in rows6])
    text+='\nAcross the two complete campaigns, compare the paired outcomes and each policy’s endpoint growth separately. The repeat retains lower instruction/cycle observations where present, but its changed clock regime does not certify runtime performance or remove chronological confounding. No further repeats were selected from these outcomes. [Capture02]('+link('capture02/capture.json')+'); [audit02]('+link('independent-audit02/NOTE.md')+'); [all calls02]('+link('analysis02/calls.csv')+'); [cases02]('+link('analysis02/cases.csv')+'); [adjacent02]('+link('analysis02/adjacent.csv')+'); [endpoints02]('+link('analysis02/endpoints.csv')+').\n'
    return text

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--released',action='store_true');args=cli.parse_args();need(args.released,'root release required')
    raw(__file__);binding=read(HERE/'RESULT_BINDINGS.json')
    need(binding['status']=='bound_completed_results' and all(type(x['sha256']) is str and len(x['sha256'])==64 for x in binding['records'].values()),'pending closed-result bindings')
    need(binding['host_sha256'] and all(type(h)is str and len(h)==64 for h in binding['host_sha256'].values()),'pending host bindings')
    need(binding['thermal_sha256'],'thermal evidence binding required')
    for p,h in binding['thermal_sha256'].items():raw(p,h)
    records={k:read(v['path'],v['sha256']) for k,v in binding['records'].items()}
    info=passed(records['analysis']);capture=passed(records['capture']);audit=passed(records['audit']);build=passed(records['build']);qa=passed(records['visual_review']);render=records['render']
    need(info['schema']=='kkt_fused_boruvka_rusage_arithmetic_v1' and info['table_rows']==dict(calls=144,cases=48,pairs=24,adjacent=36,endpoints=24) and info['reference_policy']=='fresh_composed_prefix031' and info['candidate_policy']=='fused','analysis schema/matrix')
    need(audit['cells_checked']==27000 and audit['calls_retained']==144 and audit['warmups_retained']==48,'independent audit matrix')
    for name,v in audit['tables'].items():need(v['sha256']==info['output_sha256'][name+'.csv'],'independent audit CSV join')
    need(len(capture['captures'])==48 and capture['owned_groups_empty'] is True and capture['native_process_may_still_be_running'] is False and len(build['commands'])==6,'capture/build matrix')
    for k in ('capture','analysis'):need(audit['input_sha256'][binding['records'][k]['path']]==binding['records'][k]['sha256'],'independent audit binding')
    need(capture['build_record_sha256']==binding['records']['build']['sha256'],'capture/build join')
    need(render['validation']=='rendered_pending_visual_review' and render['cases']==24 and render['plotted_values']==72,'render matrix')
    need(render['input_sha256'][binding['records']['analysis']['path']]==binding['records']['analysis']['sha256'] and qa['render_sha256']==binding['records']['render']['sha256'],'render/analysis/QA join')
    figdir=Path(binding['records']['render']['path']).parent
    for name,h in render['output_sha256'].items():raw(figdir/name,h)
    need(qa['image_sha256']==sha(figdir/'paired-counter-cost.png'),'PNG QA join')
    data=Path(binding['records']['analysis']['path']).parent
    for name,h in info['output_sha256'].items():raw(data/name,h)
    def rows(name):return list(csv.DictReader(io.StringIO(raw(data/(name+'.csv')).decode())))
    pairs,cases,endpoints,calls=rows('pairs'),rows('cases'),rows('endpoints'),rows('calls')
    expected={(f,g,n) for f in FAMILIES for g in SEEDS for n in SIZES}
    need(len(pairs)==24 and {(r['family'],r['graph_seed'],r['n']) for r in pairs}==expected,'complete paired matrix')
    need(len(cases)==48 and {(r['policy'],r['family'],r['graph_seed'],r['n']) for r in cases}=={(p,*k) for p in ('reference','fused') for k in expected} and len(calls)==144 and len(endpoints)==24,'complete exported matrix')
    pairs.sort(key=lambda r:(FAMILIES.index(r['family']),SEEDS.index(r['graph_seed']),int(r['n'])))
    largest=[r for r in pairs if r['n']=='1048576'];case_map={(r['policy'],r['family'],r['graph_seed'],r['n']):r for r in cases}
    hosts=host_rows(binding['host_sha256'])
    busy=any(r['load_average'][0]>r['logical_cpus'] for _,r in hosts)
    counts=[sum(ratio(r,k)<1 for r in pairs) for k in METRICS];lc=[sum(ratio(r,k)<1 for r in largest) for k in METRICS]
    text='# Fused Boruvka rounds: complete paired diagnostic\n\n'
    text+=('**At least one sparse snapshot showed a busy host; this is not a certified speedup.** ' if busy else '**Host quietness was not established; this is not a certified speedup.** ')
    text+='One-minute load observations were '+', '.join(f"{r['load_average'][0]:.2f} at {r['utc']} ({r['logical_cpus']} logical CPUs)" for _,r in hosts)+'. Sparse snapshots do not locate interference within individual children or measure external load alone. All rows remain.\n\n'
    text+=f'Fusion had lower I/N in {counts[0]}/24 cases, C/I in {counts[1]}/24, C/N in {counts[2]}/24, CPU/N in {counts[3]}/24 and wall/N in {counts[4]}/24. At 1M vertices the respective counts were '+', '.join(str(x)+'/6' for x in lc)+'. These are descriptive counts, not significance or adoption tests.\n\n'
    text+='The separately predeclared capture02 is **rejected for timing quality because of confirmed thermal sleep**. Its entire dataset, opposite-direction clock anomaly and original validator PASS remain separately visible below; it supplies no certified runtime or adoption claim.\n\n'
    text+='The reference is freshly compiled selected031 composed/prefix KKT; the candidate fuses its two retained-parallel contractions. Only the KKT object differs; seven production objects and counter main 836cc9c0 are exact shared inputs. Assertions stay enabled. This is not the old default KKT or a co-location comparison.\n\n'
    text+='## Same decisions, different storage and scans\n\n'
    text+='The original path scans m input edges, materializes its x1-edge first quotient, then processes that quotient. Fusion retains the first component map, obtains second-round minima from original edges through that map, composes the final map and emits only the final quotient. It preserves both ordered selected-ID sequences and the stable final graph.\n\n'
    text+='When both rounds remain nonterminal, counted edge visits change from **3m + 3x1 to 4m**. Fusion therefore saves visits only when **x1 > m/3**; lower crossing volume can increase visits. It also avoids x1 populated 16-byte Edge records (**16×x1 bytes of populated payload**), which is not a measured RSS, cache-traffic or time saving. The other terminal branches have separate exact formulas in the helper proof.\n\n'
    text+='The omitted allocation/population competes with added dependent component-map loads, remap scans, assertions and frame/spill/code-size costs. Actual machine-code notes retain these costs; counters alone cannot identify a cache level or causal bottleneck. [Manual codegen review]('+link('native-gates01/manual-review.json')+'). Four work fields intentionally differ: contraction edge/vertex visits, initialized slots and Edge materializations. Logical virtual round volumes remain labeled logical.\n\n'
    text+='## All 24 comparisons\n\nRatios are fused/reference; below one is lower. N=n+m. I/N and C/N use the same two-call sums; C/I uses their ratio, so the coherent factors multiply exactly. Independently aggregated medians do not share that identity. CPU/wall boundaries are narrower than the task user/kernel counter envelope.\n\n'
    text+=table(['Input','n','I/N','C/I','C/N','CPU/N','wall/N'],[[label(r),f"{int(r['n']):,}"]+[f'{float(ratio(r,k)):.6f}' for k in METRICS] for r in pairs])
    text+='\n![All 24 paired counter comparisons]('+link('figures01/paired-counter-cost.png')+')\n\nThe figure shows I/CPI/C only; both clocks and their disagreements are retained above. Root rendered and visually reviewed all 72 plotted values on shared axes. [Render/QA]('+link('figures01/VISUAL_REVIEW.json')+').\n\n'
    text+='Three families × four sizes × two actual graph seeds, sampler 3001, 12 AB/12 BA pairs, 48 children and 144 calls are retained. Each child has one declared warmup and two measured calls; 48 warmups remain in the raw tables. G1=19000013 uses ascending sizes; G2=19000043 descending, so seed and size order remain confounded. Calls within a process are not independent sessions. [Capture]('+link('capture01/capture.json')+'); [all calls]('+link('analysis01/calls.csv')+').\n\n'
    text+='## Largest absolute observations\n\nReference → fused; times are two-call means in seconds.\n\n'
    rows_out=[]
    for r in largest:
        a,b=[case_map[p,r['family'],r['graph_seed'],r['n']] for p in ('reference','fused')]
        vals=[' → '.join(fmt(v['coherent_'+k+'_exact']) for v in (a,b)) for k in METRICS[:3]]
        vals+=[' → '.join(f"{int(v['sum_'+k+'_ns'])/2e9:.6f}" for v in (a,b)) for k in ('cpu','wall')];rows_out.append([label(r)]+vals)
    text+=table(['Input','I/N','C/I','C/N','CPU seconds','Wall seconds'],rows_out)
    text+='\n## Both growth intervals\n\nHigh/low per-N growth, reference → fused. A disturbed low-size denominator can make a curve flatter. These are four-size diagnostics, not Google Benchmark fits.\n'
    for lo in ('1024','16384'):
        text+=f'\n{int(lo):,} →1,048,576 vertices:\n\n';rows_out=[]
        for r in largest:
            selected=[next(x for x in endpoints if x['policy']==p and x['family']==r['family'] and x['graph_seed']==r['graph_seed'] and x['n_lo']==lo) for p in ('reference','fused')]
            rows_out.append([label(r)]+[' → '.join(fmt(x['coherent_'+k+'_growth_exact']) for x in selected) for k in METRICS])
        text+=table(['Input','I/N','C/I','C/N','CPU/N','wall/N'],rows_out)
    text+='\n## Execution-context limits\n\n'
    disagree=[r for r in pairs if any((ratio(r,'cycles_per_N')<1)!=(ratio(r,k)<1) for k in ('cpu_ns_per_N','wall_ns_per_N'))]
    text+=f'Cycles and at least one clock disagree in direction in {len(disagree)} cases: '+(', '.join(label(r)+f"/{int(r['n']):,}" for r in disagree) or 'none')+'. This is retained evidence, not automatically noise.\n\n'
    text+='Capture01 also shows a chronological counted-cycle/CPU-time discontinuity. In this schedule the 1M Hierarchy G2 reference is launch 24 and fused is launch 25 (zero-based); G2 starts at the largest size and then descends. The following table retains the preceding G1 largest inputs and both policies for all G2 largest inputs. C/CPU_ns is a descriptive ratio of counted cycles to the original CPU clock, not a measured GHz or proof of a frequency cause.\n\n'
    chronology=sorted((r for r in cases if r['n']=='1048576'),key=lambda r:int(r['launch_index']))
    text+=table(['Launch','Input','Policy','C/CPU_ns','CPU seconds','P cycle share','P time share'],[[r['launch_index'],label(r),r['policy'],fmt(F(int(r['sum_cycles']),int(r['sum_cpu_ns'])),6),fmt(F(int(r['sum_cpu_ns']),2_000_000_000),6),fmt(r['coherent_p_cycle_share_exact'],6),fmt(r['coherent_p_time_share_exact'],6)] for r in chronology])
    anomalous=sorted((r for r in calls if r['family']=='leaf_hierarchy4' and r['graph_seed']==SEEDS[1] and r['n']=='1048576'),key=lambda r:(int(r['launch_index']),int(r['repetition'])))
    need(len(anomalous)==6,'complete hierarchy G2 largest raw observations')
    all_p=all(r['cycles']==r['pcycles'] and r['instructions']==r['pinstructions'] and int(r['user_time_mach'])+int(r['system_time_mach'])==int(r['user_ptime_mach'])+int(r['system_ptime_mach']) for r in anomalous)
    text+='\nAll six Hierarchy G2 largest calls, including warmups, are shown below. '+('Their P instruction, cycle and time subsets equal the overall totals; an E-core mixture does not explain this particular contrast. ' if all_p else 'Their P subsets are retained without treating either process as pinned. ')
    text+='The sustained fused-repeat change and subsequent low counted rates in both policies must not be dismissed as one rogue call or attributed to fusion alone. Raw task-time minus original CPU-time differences retain the wider observation boundary.\n\n'
    text+=table(['Launch','Policy','Repetition','Warmup','CPU seconds','Wall seconds','C/CPU_ns','Kernel share','Task time − CPU (µs)'],[[r['launch_index'],r['policy'],r['repetition'],r['warmup'],fmt(F(int(r['cpu_ns']),1_000_000_000),6),fmt(F(int(r['wall_ns']),1_000_000_000),6),fmt(F(int(r['cycles']),int(r['cpu_ns'])),6),fmt(r['kernel_tick_share_exact'],6),fmt((F(r['user_time_ns_exact'])+F(r['system_time_ns_exact'])-int(r['cpu_ns']))/1000,3)] for r in anomalous])
    text+='\nBecause G2 is largest-first, this chronology can alter endpoint growth differently for reference and fused: the reference largest-size observation precedes the discontinuity, while its smaller inputs follow it. Both full and later endpoint intervals above are retained without a causal correction. One full identical 24-case replicate was predeclared to investigate reproducibility; capture01 stays intact and is never pooled with or replaced by that separate campaign. No selected-case retry or new Google fit is used here.\n\n'
    hg=[next(r for r in endpoints if r['policy']==policy and r['family']=='leaf_hierarchy4' and r['graph_seed']==SEEDS[1] and r['n_lo']=='16384') for policy in ('reference','fused')]
    text+='For Hierarchy G2, the 16K→1M reference growth is '+fmt(hg[0]['coherent_cycles_per_N_growth_exact'],6)+' in C/N but '+fmt(hg[0]['coherent_cpu_ns_per_N_growth_exact'],6)+' in CPU/N ('+fmt(hg[0]['coherent_wall_ns_per_N_growth_exact'],6)+' in wall/N). The fused growth is '+fmt(hg[1]['coherent_cycles_per_N_growth_exact'],6)+' in C/N and '+fmt(hg[1]['coherent_cpu_ns_per_N_growth_exact'],6)+' in CPU/N. The reference timing therefore shows misleading apparent flattening: arithmetically, CPU/N growth equals C/N growth divided by the counted-C/CPU_ns growth, here '+fmt(F(hg[0]['coherent_cycles_per_N_growth_exact'])/F(hg[0]['coherent_cpu_ns_per_N_growth_exact']),6)+'. This identity explains the observed normalization difference without identifying a physical frequency or scheduling cause; no actual Google N-fit was run.\n\n'
    text+='Largest-input coherent P/kernel shares, reference → fused (undefined stays undefined):\n\n';rows_out=[]
    for r in largest:
        selected=[case_map[p,r['family'],r['graph_seed'],r['n']] for p in ('reference','fused')]
        rows_out.append([label(r)]+[' → '.join(fmt(x['coherent_'+k+'_exact'],6) for x in selected) for k in ('p_instruction_share','p_cycle_share','p_time_share','kernel_tick_share')])
    text+=table(['Input','P instruction share','P cycle share','P time share','Kernel tick share'],rows_out)
    for k in ('instructions','cycles','cpu_ns','wall_ns'):
        r=max(cases,key=lambda x:F(x[k+'_repeat_max_over_min_exact']));text+=f"\nLargest two-call {k} max/min−1 spread: {100*(float(F(r[k+'_repeat_max_over_min_exact']))-1):.2f}% ({r['policy']}, {label(r)}/{int(r['n']):,}).\n"
    text+='\nAll raw repeat values, warmups, both clocks and P/kernel subsets remain in [calls]('+link('analysis01/calls.csv')+') and [cases]('+link('analysis01/cases.csv')+'). [Adjacent]('+link('analysis01/adjacent.csv')+') and [endpoint]('+link('analysis01/endpoints.csv')+') tables retain all growth comparisons. No overhead subtraction, CI, core-frequency inference, cache attribution, complexity fit or general speed certification is applied.\n\n'
    text+=replicate(binding)
    text+='## Validation and scope\n\nThe finite prerequisite gate completed 79 build/profile/guard, 8 actual-codegen and 14 correctness commands. The helper covers 13,017 graphs with independent BFS and all four exact delta branches. Full native/SAN output retains all 1,344 records and all 65 fields; within-policy output is exact, while 61 fields/IDs are exact across policies. The 1,368-case private/public observer preserves ordered selections, full RNG state and immutable input, with 18 phase entries equal. Contraction/minimum_scan scopes intentionally differ; no separate exclusive-phase timing comparison is made here. Full solver theory scope remains loop-free, distinct-weight, distinct-ID inputs. [Correctness]('+link('native-gates01/correctness/stage.json')+').\n\n'
    text+='The strict analyzer replays complete native/receipt prerequisites. The independent stdlib raw audit checks all 27,000 export cells/five CSVs; this is arithmetic validation, not new native execution. [Audit]('+link('independent-audit01/NOTE.md')+'); [analysis]('+link('analysis01/analysis.json')+'). No new Google run or adoption follows from this paired diagnostic.\n'
    text+='\nThe earlier [stable-base report]('+link('historical-context/stable-base-RESULTS.txt')+') compared a stable pointer against co-located vector-reference metadata. It is a different baseline and capture; its ratios are not multiplied into this selected-prefix comparison. [Root-contraction omission]('+link('held-designs/root-contraction-omission/NOTE.md')+') remains explicitly held theory/design, not part of the fused implementation or a validated result here. Incomplete Google preparation is excluded; any later actual Google run needs separate completed evidence.\n'
    diag=binding['diagnostic_figure'];dr=read(diag['render']['path'],diag['render']['sha256']);dq=passed(read(diag['visual_review']['path'],diag['visual_review']['sha256']));need(dr['validation']=='rendered_pending_visual_review' and dr['input_sha256'][binding['records']['analysis']['path']]==binding['records']['analysis']['sha256'] and dr['plotted_values']==72 and dq['render_sha256']==diag['render']['sha256'],'chronology figure join');dd=Path(diag['render']['path']).parent
    for n,h in dr['output_sha256'].items():raw(dd/n,h)
    need(dq['png_sha256']==sha(dd/'chronology-wall.png'),'chronology PNG QA')
    text+='\n![Capture01 chronology and all wall ratios]('+link('rate-wall-figures01/chronology-wall.png')+')\n\nThe companion retains all 48 process totals and all 24 wall ratios. Marker shape distinguishes P subsets equal to total from other observations; it does not establish pinned execution or actual frequency.\n'
    for p,h in BOUND.items():need(sha(p)==h,'input drift before publication')
    need(not (HERE/'RESULTS.md').exists() and not (HERE/'REPORT_GENERATION.json').exists(),'report output collision')
    with (HERE/'RESULTS.md').open('x') as f:f.write(text)
    record=dict(validation='pass',schema='kkt_fused_boruvka_report_generation_v1',report_sha256=sha(HERE/'RESULTS.md'),input_sha256=BOUND,paired_rows_per_campaign=24,largest_rows_per_campaign=6,growth_tables=4,raw_calls_retained=288,campaigns=2,independent_report_review='still required',native_execution=False)
    with (HERE/'REPORT_GENERATION.json').open('x') as f:json.dump(record,f,indent=2);f.write('\n')
    print(record['report_sha256'])
if __name__=='__main__':main()
