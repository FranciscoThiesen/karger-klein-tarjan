#!/usr/bin/env python3
"""Analyze one COMPLETE causal-scaling pass; no child launches or live clocks.

Calls the frozen runner's read-only check once, then derives exact coherent
quantities. Each invocation has one capture/output; passes are never pooled.
Offline fits describe four/three sizes, not a new Google Benchmark execution.
"""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT/'benchmark/causal_scaling/run.py'
RUNNER_SHA = 'f6b6a2f90dbbc0707abd8575e39dc39096691e23593b9cf7f9def59033c83844'
FORMULA = Path('/Users/random_person/Desktop/kkt-benchmark-dependencies/google-benchmark-v1.5.2-attempt04/src/complexity.cc')
FORMULA_SHA = '4ed74169a0db8eed8948448e9f70ce0d60cfa832db4f0afc7bdf6ed448d72b09'
GOOGLE_COMMIT = '73d4d5e8d6d449fc8663765a42aa8aeeee844489'
POLICIES = ('reference', 'fused')
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (1024, 16384, 262144, 1048576)
RANGES = (('1K_to_1M', SIZES), ('16K_to_1M', SIZES[1:]))
MODELS = ('(1)', 'lgN', 'N', 'NlgN', 'N^2', 'N^3')
IDENTITY = ('family', 'n', 'm', 'graph_seed', 'sampling_seed', 'input_fingerprint', 'topology_fingerprint')
COUNTERS = ('instructions', 'cycles', 'pinstructions', 'pcycles', 'user_time_mach',
            'system_time_mach', 'user_ptime_mach', 'system_ptime_mach')
TOTALS = COUNTERS + ('cpu_ns', 'wall_ns')
FIT_METRICS = ('instructions', 'cycles', 'cpu_ns', 'wall_ns')
METRICS = ('instructions_per_N', 'cycles_per_instruction', 'cycles_per_N',
           'cpu_ns_per_N', 'wall_ns_per_N', 'p_instruction_share', 'p_cycle_share',
           'p_time_share', 'kernel_time_share', 'cycles_per_cpu_ns', 'cpu_over_wall',
           'p_cycles_per_instruction', 'e_cycles_per_instruction')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strict(path):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'duplicate JSON key')
            out[key] = value
        return out
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def fraction(a, b):
    return Q(a, b) if b else None


def put(row, name, value):
    row[name+'_exact'] = str(value) if value is not None else None
    row[name] = float(value) if value is not None else None


def quantities(totals, N, calls):
    i, c = totals['instructions'], totals['cycles']
    pi, pc = totals['pinstructions'], totals['pcycles']
    ticks = totals['user_time_mach'] + totals['system_time_mach']
    pticks = totals['user_ptime_mach'] + totals['system_ptime_mach']
    result = dict(instructions_per_N=Q(i, calls*N), cycles_per_instruction=Q(c, i),
                  cycles_per_N=Q(c, calls*N), cpu_ns_per_N=Q(totals['cpu_ns'], calls*N),
                  wall_ns_per_N=Q(totals['wall_ns'], calls*N),
                  p_instruction_share=fraction(pi, i), p_cycle_share=fraction(pc, c),
                  p_time_share=fraction(pticks, ticks),
                  kernel_time_share=fraction(totals['system_time_mach'], ticks),
                  cycles_per_cpu_ns=Q(c, totals['cpu_ns']),
                  cpu_over_wall=Q(totals['cpu_ns'], totals['wall_ns']),
                  p_cycles_per_instruction=fraction(pc, pi),
                  e_cycles_per_instruction=fraction(c-pc, i-pi))
    need(result['cycles_per_N'] == result['instructions_per_N']*result['cycles_per_instruction'],
         'coherent factor identity')
    need(result['cycles_per_N'] == result['cycles_per_cpu_ns']*result['cpu_ns_per_N'],
         'coherent counted-rate identity')
    return result


def add_quantities(row, totals, N, calls):
    for name, value in quantities(totals, N, calls).items():
        put(row, name, value)


def call_tables(info, validated, summary, receipts):
    calls = []
    groups = {}
    contexts = summary['host']
    need(len(validated) == 144 and len(contexts) == 48, 'complete pass required')
    for item in validated:
        raw = item['row']; index = item['index']; receipt = receipts[index]
        context = contexts[index]
        need(context['index'] == index, 'host/child index mismatch')
        observation = raw['rusage']; before, after = observation['before'], observation['after']
        values = {k: after[k]-before[k] for k in COUNTERS}
        values.update(cpu_ns=raw['cpu_ns'], wall_ns=raw['wall_ns'])
        need(all(v >= 0 for v in values.values()), 'negative delta')
        need(all(values[k] > 0 for k in FIT_METRICS), 'nonpositive fit observation')
        need(all(values[p] <= values[t] for p, t in
                 (('pinstructions','instructions'), ('pcycles','cycles'),
                  ('user_ptime_mach','user_time_mach'), ('system_ptime_mach','system_time_mach'))),
             'P subset exceeds total')
        row = dict(pass_index=info['pass_index'], launch_index=index,
                   case_index=item['case_index'], block=item['block'],
                   source_block=item['source_block'], order=item['order'], position=item['position'],
                   policy=item['policy'], **{k: raw[k] for k in IDENTITY}, N=raw['n']+raw['m'],
                   repetition=raw['repetition'], warmup=raw['warmup'], pid=observation['pid'],
                   utc_start_ns=raw['utc_start_ns'], utc_end_ns=raw['utc_end_ns'],
                   child_start_continuous_ns=receipt['started_continuous_ns'],
                   child_finish_continuous_ns=receipt['finished_continuous_ns'],
                   timebase_numer=observation['timebase_numer'], timebase_denom=observation['timebase_denom'],
                   **values)
        for side in ('before', 'after'):
            host = context[side]
            row[side+'_host_utc_ns'] = host['utc_ns']
            row[side+'_logical_cpus'] = host['logical_cpus']
            for j, duration in enumerate((1, 5, 15)):
                row[f'{side}_load_{duration}m'] = host['load_average'][j]
            row[side+'_busy'] = (host['load_average'][0] > host['logical_cpus']
                                if type(host['logical_cpus']) is int and host['logical_cpus'] > 0 else None)
        for field in ('user_time_mach', 'system_time_mach', 'user_ptime_mach', 'system_ptime_mach'):
            put(row, field.replace('_mach', '_ns'), Q(values[field]*row['timebase_numer'], row['timebase_denom']))
        add_quantities(row, values, row['N'], 1)
        calls.append(row)
        groups.setdefault(index, []).append(row)
    need(len(groups) == 48 and sum(r['warmup'] for r in calls) == 48, 'call matrix')
    cases = []
    metadata = ('pass_index', 'launch_index', 'case_index', 'block', 'source_block', 'order',
                'position', 'policy') + IDENTITY + ('N', 'pid', 'timebase_numer', 'timebase_denom')
    for index in sorted(groups):
        rows = groups[index]
        need([r['repetition'] for r in rows] == [0, 1, 2]
             and [r['warmup'] for r in rows] == [True, False, False], 'warmup/repetition matrix')
        need(all(all(r[k] == rows[0][k] for k in metadata) for r in rows), 'case identity drift')
        selected = rows[1:]
        row = {k: rows[0][k] for k in metadata}
        row.update(measured_calls=2, excluded_warmup_calls=1,
                   first_measured_utc_ns=selected[0]['utc_start_ns'],
                   last_measured_utc_ns=selected[-1]['utc_end_ns'],
                   child_start_continuous_ns=rows[0]['child_start_continuous_ns'],
                   child_finish_continuous_ns=rows[0]['child_finish_continuous_ns'],
                   before_load_1m=rows[0]['before_load_1m'], after_load_1m=rows[0]['after_load_1m'],
                   before_busy=rows[0]['before_busy'], after_busy=rows[0]['after_busy'])
        totals = {k: sum(r[k] for r in selected) for k in TOTALS}
        row.update({'sum_'+k: v for k, v in totals.items()})
        for k in FIT_METRICS:
            row[k+'_repeat_1'], row[k+'_repeat_2'] = [r[k] for r in selected]
            put(row, k+'_repeat_max_over_min_minus_one', Q(max(r[k] for r in selected), min(r[k] for r in selected))-1)
        add_quantities(row, totals, row['N'], 2)
        cases.append(row)
    expected = {(p,f,g,n) for p in POLICIES for f in FAMILIES for g in SEEDS for n in SIZES}
    need({(r['policy'],r['family'],r['graph_seed'],r['n']) for r in cases} == expected, 'case coverage')
    return calls, cases


def comparisons(cases):
    lookup = {(r['policy'],r['family'],r['graph_seed'],r['n']):r for r in cases}
    pairs, curves = [], []
    for f in FAMILIES:
        for g in SEEDS:
            for n in SIZES:
                a,b = [lookup[p,f,g,n] for p in POLICIES]
                need(all(a[k] == b[k] for k in IDENTITY+('N','case_index','order','pass_index'))
                     and {a['position'],b['position']} == {0,1}, 'paired identity')
                row = {k:a[k] for k in ('pass_index','case_index','order')+IDENTITY+('N',)}
                row.update(reference_launch_index=a['launch_index'], fused_launch_index=b['launch_index'])
                for k in METRICS:
                    av,bv = [Q(x[k+'_exact']) if x[k+'_exact'] is not None else None for x in (a,b)]
                    put(row, 'reference_'+k, av);put(row, 'fused_'+k, bv)
                    put(row, 'fused_over_reference_'+k, bv/av if av not in (None,0) and bv is not None else None)
                    put(row, 'fused_minus_reference_'+k, bv-av if av is not None and bv is not None else None)
                need(Q(row['fused_over_reference_cycles_per_N_exact']) ==
                     Q(row['fused_over_reference_instructions_per_N_exact'])*Q(row['fused_over_reference_cycles_per_instruction_exact']), 'pair factor identity')
                for k in ('cycles_per_N','cpu_ns_per_N','wall_ns_per_N'):
                    ratio = Q(row['fused_over_reference_'+k+'_exact'])
                    row[k+'_direction'] = 'lower' if ratio < 1 else 'higher' if ratio > 1 else 'equal'
                pairs.append(row)
            for p in POLICIES:
                for label,sizes in RANGES:
                    a,b = lookup[p,f,g,sizes[0]],lookup[p,f,g,sizes[-1]]
                    row = dict(pass_index=a['pass_index'],policy=p,family=f,graph_seed=g,
                               sampling_seed=a['sampling_seed'],interval=label,low_n=a['n'],high_n=b['n'],
                               low_N=a['N'],high_N=b['N'],low_launch_index=a['launch_index'],high_launch_index=b['launch_index'])
                    for k in METRICS:
                        av,bv = [Q(x[k+'_exact']) if x[k+'_exact'] is not None else None for x in (a,b)]
                        put(row,'low_'+k,av);put(row,'high_'+k,bv)
                        put(row,k+'_growth',bv/av if av not in (None,0) and bv is not None else None)
                    need(Q(row['cycles_per_N_growth_exact']) == Q(row['instructions_per_N_growth_exact'])*Q(row['cycles_per_instruction_growth_exact']), 'endpoint factor identity')
                    curves.append(row)
    need(len(pairs)==24 and len(curves)==24, 'comparison counts')
    return pairs,curves


def basis(model, n):
    if model == '(1)': return 1.0
    if model == 'lgN': return 1.44269504088896340736*math.log(float(n))
    if model == 'N': return float(n)
    if model == 'NlgN': return 1.44269504088896340736*n*math.log(float(n))
    return math.pow(n, 2 if model == 'N^2' else 3)


def fit(points, model):
    xx = sy = xy = 0.0
    for n,y in points:
        x = basis(model,n);xx += x*x;sy += y;xy += y*x
    coefficient = xy/xx
    sse = 0.0
    for n,y in points:
        sse += math.pow(y-coefficient*basis(model,n),2)
    rms = math.sqrt(sse/len(points))/(sy/len(points))
    return coefficient,sse,rms


def fits(calls):
    result,choices,residuals = [],[],[]
    for p in POLICIES:
        for f in FAMILIES:
            for g in SEEDS:
                for label,sizes in RANGES:
                    rows = [r for r in calls if not r['warmup'] and r['policy']==p and r['family']==f and r['graph_seed']==g and r['n'] in sizes]
                    need(len(rows)==2*len(sizes), 'fit point coverage')
                    # Retain actual launch/call order; no result-dependent selection.
                    rows.sort(key=lambda r:(r['launch_index'],r['repetition']))
                    for metric in FIT_METRICS:
                        group = dict(pass_index=rows[0]['pass_index'],policy=p,family=f,graph_seed=g,
                                     interval=label,metric=metric,distinct_sizes=len(sizes),observations=len(rows),
                                     aggregation='individual_measured_calls',actual_google_execution=False)
                        points = [(r['N'],r[metric]) for r in rows]
                        options = []
                        for model in MODELS:
                            coefficient,sse,rms = fit(points,model)
                            record = dict(group,model=model,coefficient=coefficient,sse=sse,
                                          normalized_rms=rms,normalized_rms_percent=100*rms)
                            options.append(record);result.append(record)
                            for r in rows:
                                predicted = coefficient*basis(model,r['N'])
                                residuals.append(dict(group,model=model,n=r['n'],N=r['N'],launch_index=r['launch_index'],
                                                      repetition=r['repetition'],observed=r[metric],predicted=predicted,
                                                      residual=r[metric]-predicted))
                        best = options[0]
                        for option in options[1:]:
                            if option['normalized_rms'] < best['normalized_rms']:best=option
                        choices.append(dict(group,best_model=best['model'],best_normalized_rms_percent=best['normalized_rms_percent'],
                                            **{r['model']+'_rms_percent':r['normalized_rms_percent'] for r in options}))
    need((len(result),len(choices),len(residuals))==(576,96,4032),'fit export counts')
    return result,choices,residuals


def write_csv(path, rows):
    with path.open('x',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--capture',type=Path,required=True);cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args();capture=args.capture.resolve();output=args.output.resolve()
    need(capture.name=='capture.json' and capture.is_file(),'complete published capture.json required')
    need(not output.exists(),'fresh analysis output required')
    bound={}
    def bind(path, expected=None):
        p=str(Path(path).resolve())
        if p in bound:
            need(expected is None or bound[p]==expected,'conflicting input binding: '+p)
            return
        h=sha(p)
        need(expected is None or h==expected,'input hash drift: '+p)
        need(p not in bound or bound[p]==h,'conflicting input binding: '+p);bound[p]=h
    bind(__file__);bind(RUNNER,RUNNER_SHA);bind(FORMULA,FORMULA_SHA);bind(capture)
    # check() is read-only and uses recorded clock samples. No launch CLI is called.
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location('causal_solver_readonly_runner',RUNNER)
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    info,validated=runner.check(capture)
    need(info['pass_index'] in (1,2),'undeclared pass')
    for p,h in info['source_sha256'].items():bind(p,h)
    bind(info['build'],info['build_sha256'])
    bind(capture.parent/'continuous-campaign.json',info['clock_sha256'])
    summary=strict(capture.parent/'continuous-campaign.json');receipts={}
    for index,item in enumerate(info['commands']):
        need(item['case_binding']['index']==index,'command index')
        for p,h in item['bound_sha256'].items():bind(p,h)
        path=capture.parent/(item['label']+'.json');bind(path,info['receipt_sha256'][item['label']])
        r=strict(path);receipts[index]=r
        for suffix in ('stdout','stderr'):bind(capture.parent/(item['label']+'.'+suffix),r[suffix+'_sha256'])
    calls,cases=call_tables(info,validated,summary,receipts)
    pairs,curves=comparisons(cases);models,choices,residuals=fits(calls)
    tables=dict(calls=calls,cases=cases,pairs=pairs,curves=curves,fits=models,choices=choices,residuals=residuals)
    for p,h in bound.items():need(sha(p)==h,'final input drift: '+p)
    output.mkdir(parents=True,exist_ok=False)
    for name,rows in tables.items():write_csv(output/(name+'.csv'),rows)
    proof=dict(schema='kkt_causal_solver_analysis_v1',validation='pass',pass_index=info['pass_index'],
               capture=str(capture),capture_sha256=bound[str(capture)],input_sha256=bound,
               output_sha256={n+'.csv':sha(output/(n+'.csv')) for n in tables},
               table_rows={n:len(r) for n,r in tables.items()},warmup_rows=48,measured_rows=96,
               rows_removed=0,rows_adjusted=0,passes_pooled=False,native_execution=False,
               metrics=list(METRICS),formula_google_commit=GOOGLE_COMMIT,formula_source_sha256=FORMULA_SHA,
               formula_source_url='https://github.com/google/benchmark/blob/'+GOOGLE_COMMIT+'/src/complexity.cc',
               models_in_tie_order=list(MODELS),intervals={k:list(v) for k,v in RANGES},
               fit_method='No intercept; unit weight per measured call; absolute squared residuals; RMS divided by mean(y); strictly smaller RMS wins.',
               actual_google_execution=False,fit_claim='Finite four/three-size descriptive fit, not asymptotic or causal evidence; Python double/libm is not bitwise native equivalence.',
               ratio_method='Ratios of coherent two-call totals. Exact fractions exported; separate medians are not multiplied.',
               counter_scope='Task user+kernel counts; P is a subset, residual is descriptive E/non-P. Counter envelope differs from CPU/wall boundaries.',
               timing_scope='Guard accepted, host quietness/core/frequency unverified. Passes separate; inter-pass gap unmonitored.',
               repeat_scope='Two measured calls share one process; max/min-1 spreads are not confidence intervals.')
    for p,h in bound.items():need(sha(p)==h,'publication input drift: '+p)
    with (output/'analysis.json').open('x') as stream:json.dump(proof,stream,indent=2);stream.write('\n')
    print(json.dumps({'validation':'pass','pass_index':info['pass_index'],'table_rows':proof['table_rows']}))


if __name__=='__main__':main()
