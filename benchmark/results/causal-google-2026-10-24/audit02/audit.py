"""Independent closed raw Google arithmetic audit; standard library only."""
from pathlib import Path
from fractions import Fraction as F
import csv
import hashlib
import json
import math
import statistics

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[2]
SIZES = [2**k for k in range(10, 21)]
MODELS = ['(1)', 'lgN', 'N', 'NlgN', 'N^2', 'N^3']
CLOCKS = ['native_steady', 'native_process_cpu', 'library_manual', 'library_process_cpu']
BOUND = {}
CELLS = {}


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()


def bind(path, digest=None):
    path = Path(path).resolve()
    actual = sha(path)
    assert digest is None or actual == digest, str(path)
    assert str(path) not in BOUND or BOUND[str(path)] == actual
    BOUND[str(path)] = actual
    return path


def read(path):
    return json.loads(bind(path).read_text())


def rows(path):
    with bind(path).open(newline='') as stream:
        return list(csv.DictReader(stream))


def close(a, b):
    a, b = float(a), float(b)
    assert math.isfinite(a) and math.isfinite(b)
    assert math.isclose(a, b, rel_tol=2e-10, abs_tol=1e-8), (a, b)


def check(name, row, expected):
    for key, value in expected.items():
        assert key in row, (name, key)
        if isinstance(value, float):
            close(row[key], value)
        elif isinstance(value, F):
            assert F(row[key]) == value, (name, key, row[key], str(value))
        else:
            assert str(row[key]) == str(value), (name, key, row[key], value)
    CELLS[name] = CELLS.get(name, 0) + len(expected)


def g(model, N):
    if model == '(1)': return 1.0
    if model == 'N': return float(N)
    if model == 'lgN': return 1.44269504088896340736*math.log(float(N))
    if model == 'NlgN': return 1.44269504088896340736*N*math.log(float(N))
    return math.pow(N, 2 if model == 'N^2' else 3)


def fits(points):
    result = {}
    for model in MODELS:
        X = [g(model, N) for N, _ in points]
        Y = [y for _, y in points]
        a = sum(x*y for x, y in zip(X, Y))/sum(x*x for x in X)
        ss = sum(math.pow(y-a*x, 2) for x, y in zip(X, Y))
        rms = math.sqrt(ss/len(Y))/(sum(Y)/len(Y))
        result[model] = (a, ss, rms)
    # min retains the first menu item on equal RMS, matching strict <.
    return result, min(MODELS, key=lambda model: result[model][2])


def key_index(data, fields):
    result = {tuple(str(row[k]) for k in fields): row for row in data}
    assert len(result) == len(data)
    return result


def main():
    bind(__file__)
    capture = read(BASE/'capture02/capture.json')
    analysis = read(BASE/'analysis02/analysis.json')
    window = read(BASE/'window-sensitivity02/analysis.json')
    assert capture['validation'] == analysis['validation'] == window['validation'] == 'pass'
    assert capture['children'] == 12 and capture['rows'] == 1188
    assert capture['warmup_rows'] == 396 and capture['timed_rows'] == 792
    assert capture['certificates'] == 396 and capture['library_reports'] == 816
    assert capture['rows_removed'] == capture['rows_adjusted'] == 0
    assert capture['native_process_may_still_be_running'] is False
    bind(BASE/'capture02/capture.json', analysis['capture_sha256'])
    bind(BASE/'analysis02/analysis.json', window['analysis_sha256'])
    for document in (analysis, window):
        for path, digest in document['input_sha256'].items(): bind(path, digest)
    for directory, document in [('analysis02', analysis), ('window-sensitivity02', window)]:
        for name, digest in document['output_sha256'].items(): bind(BASE/directory/name, digest)
    campaign = read(BASE/'capture02/continuous-campaign.json')
    bind(BASE/'capture02/continuous-campaign.json', capture['clock_sha256'])
    assert campaign['validation'] == 'pass'
    for label, digest in capture['receipt_sha256'].items():
        receipt = read(BASE/'capture02'/(label+'.json'))
        bind(BASE/'capture02'/(label+'.json'), digest)
        assert receipt['validation'] == 'pass'
        for suffix in ('stdout', 'stderr'):
            bind(BASE/'capture02'/(label+'.'+suffix), receipt[suffix+'_sha256'])
    names = ['native_calls', 'observations', 'library_selection', 'size_times', 'adjacent',
             'model_fits', 'model_choices', 'residuals']
    tables = {name: rows(BASE/'analysis02'/(name+'.csv')) for name in names}
    assert {k:len(v) for k,v in tables.items()} == dict(native_calls=1188, observations=396,
        library_selection=12,size_times=528,adjacent=480,model_fits=288,model_choices=48,residuals=9504)
    idx = {
        'observations':key_index(tables['observations'], ['curve_index','n','invocation']),
        'library_selection':key_index(tables['library_selection'], ['curve_index']),
        'size_times':key_index(tables['size_times'], ['curve_index','clock','n']),
        'adjacent':key_index(tables['adjacent'], ['curve_index','clock','lower_n']),
        'model_fits':key_index(tables['model_fits'], ['curve_index','clock','model']),
        'model_choices':key_index(tables['model_choices'], ['curve_index','clock']),
        'residuals':key_index(tables['residuals'], ['curve_index','clock','model','n','invocation'])}
    window_fits = rows(BASE/'window-sensitivity02/model_fits.csv')
    window_choices = rows(BASE/'window-sensitivity02/window_choices.csv')
    assert len(window_fits) == 2016 and len(window_choices) == 336
    wf = key_index(window_fits, ['curve_index','window_index','model'])
    wc = key_index(window_choices, ['curve_index','window_index'])
    windows = [(lo, hi) for lo in range(7) for hi in range(lo+4,11)]
    summaries, scope = [], []
    for i, curve in enumerate(capture['curves']):
        assert curve['index'] == i and not curve['clock_flags']
        identity = dict(curve_index=i, **curve['spec'])
        native = rows(curve['raw_csv']); bind(curve['raw_csv'], curve['raw_sha256'])
        library = read(curve['benchmark_json']); bind(curve['benchmark_json'], curve['benchmark_sha256'])
        reports = library['benchmarks']
        assert len(native) == 99 and len(reports) == 68
        for position, raw in enumerate(native):
            assert raw['validation'] == 'pass'
            check('native_calls', tables['native_calls'][99*i+position], dict(curve_index=i, **raw))
        iterations = [r for r in reports if r['run_type'] == 'iteration']
        assert len(iterations) == 33
        order = SIZES if identity['size_order'] == 'ascending' else SIZES[::-1]
        assert [(int(r['vertices']), r['repetition_index']) for r in iterations] == [(n,j) for n in order for j in range(3)]
        observations = []
        for record in iterations:
            assert record['time_unit'] == 'ms' and record['iterations'] == 2
            n, m, invocation = int(record['vertices']), int(record['edges']), record['repetition_index']
            N = n+m
            assert m == n*(16 if identity['family'] == 'gnm_random' else 32)
            subset = [r for r in native if int(r['n']) == n and int(r['invocation']) == invocation and r['phase'] == 'timed']
            assert len(subset) == 2 and [int(r['iteration']) for r in subset] == [0,1]
            ns = {'native_steady':F(sum(int(r['elapsed_ns']) for r in subset), 2),
                  'native_process_cpu':F(sum(int(r['process_cpu_elapsed_ns']) for r in subset), 2),
                  'library_manual':record['real_time']*1e6, 'library_process_cpu':record['cpu_time']*1e6}
            seconds = {clock:float(ns[clock])/1e9 for clock in CLOCKS[:2]}
            seconds.update(library_manual=record['real_time']*0.001,library_process_cpu=record['cpu_time']*0.001)
            close(ns['library_manual'], float(ns['native_steady']))
            expected = dict(identity,n=n,m=m,N=N,invocation=invocation,native_timed_calls=2,
                input_fingerprint=subset[0]['input_fingerprint'],topology_fingerprint=subset[0]['topology_fingerprint'],
                utc_start_ns=subset[0]['utc_start_ns'],utc_end_ns=subset[-1]['utc_end_ns'])
            for clock in CLOCKS:
                exact = ns[clock] if isinstance(ns[clock],F) else None
                expected.update({clock+'_ns':float(ns[clock]),clock+'_seconds':seconds[clock],
                    clock+'_ns_exact':exact if exact is not None else '',clock+'_ns_per_N':float(ns[clock]/N),
                    clock+'_ns_per_N_exact':exact/N if exact is not None else ''})
            check('observations', idx['observations'][str(i),str(n),str(invocation)], expected)
            observations.append(dict(n=n,m=m,N=N,invocation=invocation,ns=ns,seconds=seconds,subset=subset))
        cpu_options, cpu_best = fits([(o['N'],o['seconds']['library_process_cpu']) for o in observations])
        manual_options, _ = fits([(o['N'],o['seconds']['library_manual']) for o in observations])
        big = next(r for r in reports if r.get('aggregate_name') == 'BigO')
        rms = next(r for r in reports if r.get('aggregate_name') == 'RMS')
        assert big['big_o'] == cpu_best and big['time_unit'] == 'ns'
        close(big['cpu_coefficient'],cpu_options[cpu_best][0]*1e9)
        close(big['real_coefficient'],manual_options[cpu_best][0]*1e9)
        close(rms['rms'],cpu_options[cpu_best][2])
        check('library_selection',idx['library_selection'][str(i),],dict(identity,
            selected_model=cpu_best,selected_by='actual_library_process_cpu',observations=33,distinct_sizes=11,
            exported_cpu_coefficient_ns=big['cpu_coefficient'],exported_manual_coefficient_ns=big['real_coefficient'],
            exported_cpu_normalized_rms=rms['rms'],exported_cpu_rms_percent=100*rms['rms'],
            reconstructed_cpu_coefficient_ns=cpu_options[cpu_best][0]*1e9,
            reconstructed_manual_coefficient_ns=manual_options[cpu_best][0]*1e9,
            reconstructed_cpu_normalized_rms=cpu_options[cpu_best][2],
            reconstructed_manual_normalized_rms=manual_options[cpu_best][2],manual_rms_exported=False,
            manual_model='same_as_actual_library_cpu_selection'))
        summaries.append(dict(identity,selected_model=cpu_best,cpu_coefficient_ns=big['cpu_coefficient'],
                              cpu_normalized_rms=rms['rms'],N_normalized_rms=cpu_options['N'][2],
                              NlgN_normalized_rms=cpu_options['NlgN'][2]))
        for clock in CLOCKS:
            options, best = fits([(o['N'],o['seconds'][clock]) for o in observations])
            choice = dict(identity,clock=clock,interval='full11',observations=33,distinct_sizes=11,
                best_model=best,best_normalized_rms=options[best][2],actual_google_selection=(clock=='library_process_cpu'))
            for model in MODELS:
                a,ss,r = options[model];choice[model+'_normalized_rms']=r
                check('model_fits',idx['model_fits'][str(i),clock,model],dict(identity,clock=clock,
                    interval='full11',model=model,observations=33,distinct_sizes=11,coefficient_ns=a*1e9,
                    squared_residual_sum_ns2=ss*1e18,normalized_rms=r,normalized_rms_percent=100*r,
                    best_for_this_clock=(model==best),actual_google_selected=(clock=='library_process_cpu' and model==cpu_best)))
                for o in observations:
                    pred=a*g(model,o['N'])*1e9
                    check('residuals',idx['residuals'][str(i),clock,model,str(o['n']),str(o['invocation'])],
                        dict(identity,clock=clock,model=model,n=o['n'],N=o['N'],invocation=o['invocation'],
                             observed_ns=float(o['ns'][clock]),predicted_ns=pred,residual_ns=float(o['ns'][clock])-pred))
            check('model_choices',idx['model_choices'][str(i),clock],choice)
            previous=None
            for n in SIZES:
                subset=[o for o in observations if o['n']==n];assert len(subset)==3
                vals=[o['ns'][clock] for o in subset]
                mean=sum(vals)/3;exact=mean if isinstance(mean,F) else None;N=subset[0]['N']
                expected=dict(identity,clock=clock,n=n,m=subset[0]['m'],N=N,
                    input_fingerprint=subset[0]['subset'][0]['input_fingerprint'],
                    topology_fingerprint=subset[0]['subset'][0]['topology_fingerprint'],observations=3,
                    native_calls_per_observation=2,mean_ns=float(mean),mean_ns_exact=exact if exact is not None else '',
                    mean_ns_per_N=float(mean/N),mean_ns_per_N_exact=exact/N if exact is not None else '',
                    median_callback_ns=float(statistics.median(vals)),minimum_callback_ns=float(min(vals)),maximum_callback_ns=float(max(vals)),
                    first_timed_utc_ns=min(int(o['subset'][0]['utc_start_ns']) for o in subset),
                    last_timed_utc_ns=max(int(o['subset'][-1]['utc_end_ns']) for o in subset))
                check('size_times',idx['size_times'][str(i),clock,str(n)],expected)
                if previous:
                    lower_n,lower_N,lower_mean=previous;ratio=mean/lower_mean;ratio_exact=ratio if isinstance(ratio,F) else None
                    check('adjacent',idx['adjacent'][str(i),clock,str(lower_n)],dict(identity,clock=clock,
                        lower_n=lower_n,upper_n=n,lower_N=lower_N,upper_N=N,lower_mean_ns=float(lower_mean),upper_mean_ns=float(mean),
                        time_growth=float(ratio),time_growth_exact=ratio_exact if ratio_exact is not None else '',
                        mean_time_per_N_growth=float(ratio/2),mean_time_per_N_growth_exact=ratio_exact/2 if ratio_exact is not None else '',
                        local_log_log_slope=math.log(float(ratio))/math.log(2)))
                previous=(n,N,mean)
        for w,(lo,hi) in enumerate(windows):
            subset=[o for o in observations if SIZES[lo]<=o['n']<=SIZES[hi]]
            points=[(o['N'],o['seconds']['library_process_cpu']) for o in subset]
            options,best=fits(points)
            density=16 if identity['family']=='gnm_random' else 32;largest=(density+1)*SIZES[hi]
            denominator=sum(N*N for N,_ in points)
            weights=F(3*largest**2,denominator);top_two=F(3*(largest**2+(largest//2)**2),denominator)
            weighted=sum((N*N/denominator)*(time/N) for N,time in points)
            close(weighted,options['N'][0])
            base=dict(identity,clock='library_process_cpu',window_index=w,lower_size_index=lo,upper_size_index=hi,
                lower_n=SIZES[lo],upper_n=SIZES[hi],lower_N=(density+1)*SIZES[lo],upper_N=largest,
                distinct_sizes=hi-lo+1,observations=len(points),actual_full11_selected_model=cpu_best,full11_window=(lo==0 and hi==10))
            choice=dict(base,window_best_model=best,best_normalized_rms=options[best][2],
                linear_coefficient_ns_per_N=options['N'][0]*1e9,weighted_mean_time_per_N_ns=weighted*1e9,
                largest_size_linear_weight=float(weights),largest_size_linear_weight_exact=weights,
                two_largest_sizes_linear_weight=float(top_two),two_largest_sizes_linear_weight_exact=top_two)
            for model in MODELS:
                a,ss,r=options[model];choice[model+'_normalized_rms']=r
                check('window_fits',wf[str(i),str(w),model],dict(base,model=model,coefficient_ns=a*1e9,
                    squared_residual_sum_ns2=ss*1e18,normalized_rms=r,normalized_rms_percent=100*r,best_in_this_window=(model==best)))
            check('window_choices',wc[str(i),str(w)],choice)
            scope.append(dict(curve_index=i,window_index=w,lower_n=SIZES[lo],upper_n=SIZES[hi],best_model=best))
    assert len(summaries)==12 and len(scope)==336
    assert read(BASE/'analysis02/clock-flags.json')==[] and analysis['clock_flag_count']==0
    for path,digest in BOUND.items():assert sha(path)==digest,path
    result=dict(schema='causal_google_independent_arithmetic_audit_v1',validation='pass',
        capture_sha256=sha(BASE/'capture02/capture.json'),analysis_sha256=sha(BASE/'analysis02/analysis.json'),
        window_analysis_sha256=sha(BASE/'window-sensitivity02/analysis.json'),input_sha256=BOUND,
        checked_cells_by_table=CELLS,checked_cells=sum(CELLS.values()),raw_curves=12,raw_reports=816,
        raw_native_calls=1188,raw_library_observations=396,raw_native_warmups=396,raw_native_timed=792,
        actual_selections=summaries,window_choices=scope,clock_flags=0,
        methodology='Standalone stdlib reconstruction from each raw library iteration and native CSV; no analyzer/runner/formula module imports. Source-matched double formula with exact native Fraction sums. Relative tolerance2e-10 and absolute1e-8 for floats, exact integer/string/Fraction joins.',
        limitations=['This is arithmetic/provenance review, not re-execution of the native or ownership validator.',
                     'No asymptotic or cache-causality inference; windows overlap, curves share process/host context, no pooling.',
                     'CPU chooses the actual full11 model; manual coefficient uses that same model. Window choices remain descriptive.'],
        native_execution=False,experiment_imports=False)
    (HERE/'AUDIT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'validation':'pass','checked_cells':sum(CELLS.values()),'audit_sha256':sha(HERE/'AUDIT.json'),
        'cpu_rms_percent_range':[100*min(r['cpu_normalized_rms'] for r in summaries),100*max(r['cpu_normalized_rms'] for r in summaries)],
        'window_choice_counts':{model:sum(r['best_model']==model for r in scope) for model in MODELS}}))


if __name__=='__main__':main()
