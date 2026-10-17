#!/usr/bin/env python3
"""Stdlib-only descriptive application of frozen Google Benchmark least squares.

No experiment-module import, subprocess, benchmark, overhead correction or model
selection by a newly run library. All ranges, metrics and aggregations are fixed.
"""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
import json
import math
from pathlib import Path

ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
ANALYSIS = Path('/private/tmp/kkt-prefix-rusage-analysis01/analysis.json')
GOOGLE = ROOT/'benchmark/results/prefix-label-depth-2026-10-16'
MODELS = ('(1)', 'lgN', 'N', 'NlgN', 'N^2', 'N^3')
METRICS = ('instructions', 'cycles', 'cpu_ns', 'wall_ns')
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (1024, 16384, 262144, 1048576)
RANGES = (('1K_to_1M', SIZES), ('16K_to_1M', SIZES[1:]))
AGGREGATIONS = ('measured_calls', 'size_mean')
REVISION = '031062b944b6d060b7549f2d1a0925c8343e5d20'
COMMIT = '73d4d5e8d6d449fc8663765a42aa8aeeee844489'
PINS = {
    str(ANALYSIS): 'cefa0551a004e3e5da8b17b699db3b0026cbe23b359df091950aea74794f68b9',
    '/private/tmp/kkt-prefix-rusage-capture01/capture.json': '99edb7d45cb6f83754d84386070e3c052785b3ba3b975708a13f59a6edd9f26a',
    str(GOOGLE/'google-analysis01/analysis.json'): '4a4035c4305dbe63c8bfa605fcbc79a21dcb0af5bfc97db98fbf6b68401613e3',
    str(GOOGLE/'google01/capture.json'): 'd7aab476751db6f4da3e8ebe49955deba7845764ff9b87442eb65ba234a44380',
    str(ROOT/'.build/prefix-label-depth/google-build01/build.json'): '9416f40603cfde2e8805e0fdd81b17084c15a005b2bf28a5ef79563abce077d6',
    str(ROOT/'docs/prefix-label-depth/RETIRED_INSTRUCTIONS.md'): 'b87868f7d1bb0998649db6aea1f1ab8b1a87d3bddbc3942f3744451969d50e3e',
    str(ROOT/'benchmark/results/prefix-rusage-2026-10-17/independent-audit01/NOTE.md'): 'fcbdbe93cdf0328363e6bd3d9662b404270442428930f1f0111be2552fdaeae4',
}
BOUND = {}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, expected=None):
    path = Path(path).resolve()
    data = path.read_bytes()
    h = digest(data)
    require(expected is None or h == expected, 'hash mismatch: '+str(path))
    require(str(path) not in BOUND or BOUND[str(path)] == h, 'input drift')
    BOUND[str(path)] = h
    return data


def strict(data):
    def pairs(items):
        d = {}
        for k, v in items:
            require(k not in d, 'duplicate JSON key')
            d[k] = v
        return d
    def invalid(x):
        raise ValueError('nonfinite JSON: '+x)
    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid)


def record(path, expected=None):
    return strict(read(path, expected))


def csv_rows(path, expected):
    reader = csv.DictReader(io.StringIO(read(path, expected).decode()))
    require(len(reader.fieldnames) == len(set(reader.fieldnames)), 'duplicate CSV column')
    rows = list(reader)
    require(all(None not in r and None not in r.values() for r in rows), 'malformed CSV')
    return rows


def basis(model, n):
    # FittingCurve, exact expression order and literal in frozen complexity.cc.
    if model == '(1)': return 1.0
    if model == 'lgN': return 1.44269504088896340736 * math.log(float(n))
    if model == 'N': return float(n)
    if model == 'NlgN': return 1.44269504088896340736 * n * math.log(float(n))
    return math.pow(n, 2 if model == 'N^2' else 3)


def fit(points, model):
    # MinimalLeastSq: no intercept; absolute squared residuals; unit weights.
    xx = sy = xy = 0.0
    for n, y in points:
        x = basis(model, n)
        xx += x*x
        sy += y
        xy += y*x
    coefficient = xy/xx
    sse = 0.0
    for n, y in points:
        sse += math.pow(y-coefficient*basis(model, n), 2)
    rms = math.sqrt(sse/len(points))/(sy/len(points))
    return coefficient, sse, rms


def exact_polynomial_check(points, model, coefficient, sse, rms):
    if model not in ('(1)', 'N', 'N^2', 'N^3'):
        return '', '', ''
    power = {'(1)': 0, 'N': 1, 'N^2': 2, 'N^3': 3}[model]
    x, y = [Q(n**power) for n, _ in points], [Q(v) for _, v in points]
    a = sum(p*q for p,q in zip(x,y))/sum(p*p for p in x)
    error = sum((q-a*p)**2 for p,q in zip(x,y))
    rms_squared = error*len(y)/sum(y)**2
    require(math.isclose(coefficient, float(a), rel_tol=2e-14), 'exact coefficient mismatch')
    require(math.isclose(sse, float(error), rel_tol=2e-10, abs_tol=1e-20), 'exact SSE mismatch')
    require(math.isclose(rms*rms, float(rms_squared), rel_tol=2e-10, abs_tol=1e-25), 'exact RMS mismatch')
    return str(a), str(error), str(rms_squared)


def inputs():
    read(__file__)
    read(Path(__file__).with_name('METHOD.md'))
    for p, h in PINS.items(): read(p, h)
    ga = record(GOOGLE/'google-analysis01/analysis.json')
    gc = record(GOOGLE/'google01/capture.json')
    gb = record(gc['build_record'], gc['build_record_sha256'])
    require(ga['validation'] == gc['validation'] == gb['validation'] == 'pass', 'Google proof incomplete')
    sources = ga['input_sha256']
    source = Path('/Users/random_person/Desktop/kkt-benchmark-dependencies/google-benchmark-v1.5.2-attempt04/src/complexity.cc')
    text = read(source, sources[str(source)]).decode()
    require(digest(text.encode()) == '4ed74169a0db8eed8948448e9f70ce0d60cfa832db4f0afc7bdf6ed448d72b09', 'wrong fitting source')
    require('fit_curves = {oLogN, oN, oNLogN, oNSquared, oNCubed}' in text
            and 'current_fit.rms < best_fit.rms' in text, 'model menu/tie rule drift')
    origin = Path('/Users/random_person/Desktop/kkt-eighth-sampling/benchmark/results/current-complexity-2026-10-15/validation/build-attempt04/inner/build-record.json')
    original = record(origin, sources[str(origin)])
    require(original['validation'] == 'pass' and original['google_benchmark_commit'] == COMMIT, 'library origin')
    read(original['library'], original['library_sha256'])
    require(sources[original['library']] == original['library_sha256']
            and all(original['library'] in c for c in gb['commands'][1:])
            and len(gb['commands']) == 3, 'latest Google library linkage')
    for p in (ROOT/'benchmark/prefix_label_depth/google.py', ROOT/'benchmark/prefix_label_depth/analyze_google.py'):
        read(p, sources[str(p)])
    require(len(gc['captures']) == 24, 'latest Google curve count')
    actual_choices = [{'policy': x['policy'], **x['spec'], 'actual_library_choice': x['library_big_o']['big_o']}
                      for x in gc['captures']]

    a = record(ANALYSIS)
    capture = record(a['capture'], a['input_sha256'][a['capture']])
    require(a['validation'] == capture['validation'] == 'pass'
            and capture['revision'] == REVISION and capture['owned_groups_empty'] is True
            and capture['native_process_may_still_be_running'] is False, 'counter capture incomplete')
    calls = csv_rows(ANALYSIS.parent/'calls.csv', a['output_sha256']['calls.csv'])
    cases = csv_rows(ANALYSIS.parent/'cases.csv', a['output_sha256']['cases.csv'])
    require(len(calls) == 72 and len(cases) == len(capture['captures']) == 24, 'counter matrix counts')
    call_map = {(int(r['case_index']),int(r['repetition'])): r for r in calls}
    require(len(call_map) == 72, 'duplicate call')
    identity = ('family','n','m','graph_seed','sampling_seed','input_fingerprint','topology_fingerprint')
    raw_checked = 0
    for entry in capture['captures']:
        raw = [strict(s) for s in read(entry['stdout'], entry['stdout_sha256']).decode().splitlines()]
        require(len(raw) == 3, 'raw call count')
        for rep, row in enumerate(raw):
            c = call_map[entry['index'],rep]
            require(row['validation'] == 'pass' and row['rusage']['validation'] == 'pass'
                    and row['repetition'] == rep and row['warmup'] is (rep == 0)
                    and c['warmup'] == str(rep == 0), 'raw call status')
            require(all(str(row[k]) == c[k] for k in identity), 'raw input join')
            require(all(row[k] == v for k,v in entry['case'].items()), 'capture input join')
            for metric in METRICS:
                value = row[metric] if metric.endswith('_ns') else row['rusage']['after'][metric]-row['rusage']['before'][metric]
                require(value == int(c[metric]) and value > 0, 'raw metric differs: '+metric)
            require(int(c['N']) == row['n']+row['m'], 'N must equal n+m')
            raw_checked += 1
    indexed = {}
    points = []
    for r in cases:
        f,g,n = r['family'],int(r['graph_seed']),int(r['n'])
        key = f,g,n
        require(key not in indexed and int(r['sampling_seed']) == 3001, 'duplicate/incorrect case')
        indexed[key] = r
        i,N = int(r['case_index']),int(r['N'])
        require(N == n+int(r['m']) and int(r['m']) == (16 if f == 'gnm_random' else 32)*n, 'density/N')
        require(int(r['measured_calls']) == 2 and int(r['excluded_warmup_calls']) == 1, 'case repetitions')
        require(r['seed_size_order'] == ('ascending' if g == SEEDS[0] else 'descending'), 'order identity')
        require(all(all(call_map[i,rep][k] == r[k] for k in identity) for rep in (0,1,2)), 'case/call identity')
        for metric in METRICS:
            values = [int(call_map[i,rep][metric]) for rep in (1,2)]
            require(sum(values) == int(r['sum_'+metric]), 'case sum differs')
            for rep,value in enumerate(values,1):
                points.append(dict(family=f,graph_seed=g,size_order=r['seed_size_order'],n=n,m=int(r['m']),N=N,
                                   sampling_seed=3001,input_fingerprint=r['input_fingerprint'],topology_fingerprint=r['topology_fingerprint'],
                                   metric=metric,aggregation='measured_calls',repetition=rep,y_exact=str(value)))
            points.append(dict(points[-1],aggregation='size_mean',repetition='',y_exact=str(Q(sum(values),2))))
    require(set(indexed) == {(f,g,n) for f in FAMILIES for g in SEEDS for n in SIZES}, 'missing case')
    return points,indexed,actual_choices,raw_checked,source,original


def write_csv(path, rows):
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    points, cases, actual, raw_count, source, library = inputs()
    fits, choices, residuals, endpoints = [], [], [], []
    for f in FAMILIES:
        for g in SEEDS:
            for range_name,sizes in RANGES:
                low,high = cases[f,g,sizes[0]],cases[f,g,sizes[-1]]
                growth = {m: Q(int(high['sum_'+m])*int(low['N']),int(low['sum_'+m])*int(high['N'])) for m in METRICS}
                cpi = Q(int(high['sum_cycles'])*int(low['sum_instructions']),int(low['sum_cycles'])*int(high['sum_instructions']))
                require(growth['cycles'] == growth['instructions']*cpi, 'exact growth identity')
                endpoints.append(dict(family=f,graph_seed=g,interval=range_name,
                                      **{m+'_per_N_growth_exact':str(v) for m,v in growth.items()},
                                      **{m+'_per_N_growth':float(v) for m,v in growth.items()},cycles_per_instruction_growth_exact=str(cpi),cycles_per_instruction_growth=float(cpi)))
                for aggregation in AGGREGATIONS:
                    for metric in METRICS:
                        p = [r for r in points if r['family'] == f and r['graph_seed'] == g and r['n'] in sizes
                             and r['aggregation'] == aggregation and r['metric'] == metric]
                        # Preserve the observed ascending/descending order and the within-process call order.
                        p.sort(key=lambda r: ((r['n'] if g == SEEDS[0] else -r['n']),r['repetition']))
                        xy = [(r['N'],float(Q(r['y_exact']))) for r in p]
                        exact_xy = [(r['N'],Q(r['y_exact'])) for r in p]
                        group = dict(family=f,graph_seed=g,size_order=p[0]['size_order'],interval=range_name,
                                     aggregation=aggregation,metric=metric,distinct_sizes=len(sizes),observations=len(p))
                        candidates = []
                        for model in MODELS:
                            coefficient,sse,rms = fit(xy,model)
                            exact = exact_polynomial_check(exact_xy,model,coefficient,sse,rms)
                            row = dict(group,model=model,coefficient=coefficient,sse=sse,normalized_rms=rms,
                                       normalized_rms_percent=100*rms,coefficient_exact=exact[0],sse_exact=exact[1],normalized_rms_squared_exact=exact[2])
                            fits.append(row); candidates.append(row)
                            for observation in p:
                                y = float(Q(observation['y_exact'])); predicted = coefficient*basis(model,observation['N'])
                                residuals.append(dict(group,model=model,n=observation['n'],N=observation['N'],repetition=observation['repetition'],
                                                      observed_exact=observation['y_exact'],predicted=predicted,residual=y-predicted,squared_residual=(y-predicted)**2))
                        best = candidates[0]
                        for row in candidates[1:]:
                            if row['normalized_rms'] < best['normalized_rms']: best = row
                        scores = {r['model']:r['normalized_rms_percent'] for r in candidates}
                        choices.append(dict(group,best_model=best['model'],best_normalized_rms_percent=best['normalized_rms_percent'],
                                            **{m+'_rms_percent':scores[m] for m in MODELS}))
    require(len(fits)==576 and len(choices)==96 and len(points)==288 and len(endpoints)==12 and len(residuals)==3024, 'export counts')
    # Equal repeats per size imply SSE_calls=2*SSE_means+within-size SSE;
    # therefore both aggregations must select the same model (up to FP ties).
    lookup = {(r['family'],r['graph_seed'],r['interval'],r['aggregation'],r['metric'],r['model']):r for r in fits}
    for r in fits:
        if r['aggregation'] != 'measured_calls': continue
        mean = lookup[r['family'],r['graph_seed'],r['interval'],'size_mean',r['metric'],r['model']]
        sizes = dict(RANGES)[r['interval']]
        within = sum(float((Q(int(cases[r['family'],r['graph_seed'],n][r['metric']+'_repeat_1']))-Q(int(cases[r['family'],r['graph_seed'],n][r['metric']+'_repeat_2'])))**2/2) for n in sizes)
        require(math.isclose(r['coefficient'],mean['coefficient'],rel_tol=3e-14)
                and math.isclose(r['sse'],2*mean['sse']+within,rel_tol=2e-10,abs_tol=1e-10), 'aggregation decomposition')
    args.output.mkdir(exist_ok=False)
    tables={'points.csv':points,'fits.csv':fits,'choices.csv':choices,'residuals.csv':residuals,'endpoints.csv':endpoints,'prior_actual_google_choices.csv':actual}
    for name,rows in tables.items(): write_csv(args.output/name,rows)
    for p,h in BOUND.items(): require(digest(Path(p).read_bytes()) == h, 'final input drift: '+p)
    proof=dict(schema='kkt_prefix_retired_descriptive_fits_v1',validation='pass',native_execution=False,experiment_imports=False,
               selected_experimental_revision=REVISION,formula_google_commit=COMMIT,formula_source=str(source),
               original_library=library['library'],actual_google_execution=False,
               scope='Six original prefix counter curves; both fixed intervals, all four metrics and six models; no new experiment.',
               metrics=list(METRICS),models_in_tie_order=list(MODELS),intervals={k:list(v) for k,v in RANGES},aggregations=list(AGGREGATIONS),
               raw_calls_checked=raw_count,warmups_retained_but_not_fitted=24,measured_calls=48,rows_removed=0,
               weighting='One unit weight per observation within each declared aggregation; no relative residual weighting.',
               polynomial_exact_fraction_checks=384,aggregation_sse_decomposition_checks=288,
               float_scope='Python double/math log and pow implement the C++ formula; not bit-for-bit native libm certification.',
               input_sha256=BOUND,output_sha256={n:digest((args.output/n).read_bytes()) for n in tables},table_rows={n:len(v) for n,v in tables.items()})
    (args.output/'analysis.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({'validation':'pass','output':str(args.output.resolve()),'table_rows':proof['table_rows']}))


if __name__ == '__main__':
    main()
