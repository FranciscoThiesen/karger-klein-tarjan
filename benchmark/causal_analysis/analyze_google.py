#!/usr/bin/env python3
"""Read one COMPLETE actual Google capture; never launch a native command.

Keep all twelve curves separate. Actual Google CPU selection is distinct from
offline fits of the other clocks. Dyadic slopes describe adjacent finite sizes.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT/'benchmark/causal_google/run.py'
RUNNER_SHA = 'ddb76dec145b9fc6de57c3cf712f2727e5c03c2c585c66c0abc4b5741fd57e3b'
LIBRARY = Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/current_complexity/analyze_complexity.py')
LIBRARY_SHA = '4ccd57d906c3fea7191f6819a6bf57e3aecdfa966b7eb0a11737752cdfc19c3f'
FORMULA = Path('/Users/random_person/Desktop/kkt-benchmark-dependencies/google-benchmark-v1.5.2-attempt04/src/complexity.cc')
FORMULA_SHA = '4ed74169a0db8eed8948448e9f70ce0d60cfa832db4f0afc7bdf6ed448d72b09'
COMMIT = '73d4d5e8d6d449fc8663765a42aa8aeeee844489'
CLOCKS = ('native_steady', 'native_process_cpu', 'library_manual', 'library_process_cpu')
SIZES = tuple(1 << e for e in range(10, 21))
MODELS = ('(1)', 'lgN', 'N', 'NlgN', 'N^2', 'N^3')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    def unique(items):
        out = {}
        for key, value in items:
            need(key not in out, 'duplicate JSON key')
            out[key] = value
        return out
    return json.loads(Path(path).read_text(), object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def write_csv(path, rows):
    need(rows and all(list(r) == list(rows[0]) for r in rows), 'CSV shape drift')
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def aggregate(info, all_rows, library, bind):
    calls, observations, selections, contexts, flags = [], [], [], [], []
    sizes, adjacent, fits, choices, residuals = [], [], [], [], []
    need(len(info['curves']) == 12 and len(all_rows) == 1188, 'complete matrix')
    for index, curve in enumerate(info['curves']):
        need(curve['index'] == index, 'curve index')
        spec = dict(curve['spec'])
        identity = dict(curve_index=index, **spec)
        native = all_rows[99*index:99*(index+1)]
        need(all(all(r[k] == v for k, v in spec.items()) for r in native), 'native curve join')
        bind(curve['raw_csv'], curve['raw_sha256'])
        bind(curve['benchmark_json'], curve['benchmark_sha256'])
        document = read(curve['benchmark_json'])
        parsed = library.validate_curve_library(document, spec, native)
        need(parsed['selection'] == curve['library_selection'], 'selection readback drift')
        contexts.append(dict(identity, context=parsed['context']))
        flags.extend(dict(curve_index=index, **f) for f in curve['clock_flags'])
        calls.extend(dict(curve_index=index, **r) for r in native)
        big = next(r for r in parsed['reports'] if r.get('aggregate_name') == 'BigO')
        rms = next(r for r in parsed['reports'] if r.get('aggregate_name') == 'RMS')
        selection = parsed['selection']
        selections.append(dict(identity, selected_model=selection['selected_model'],
            selected_by='actual_library_process_cpu', observations=33, distinct_sizes=11,
            exported_cpu_coefficient_ns=big['cpu_coefficient'],
            exported_manual_coefficient_ns=big['real_coefficient'],
            exported_cpu_normalized_rms=rms['rms'], exported_cpu_rms_percent=100*rms['rms'],
            reconstructed_cpu_coefficient_ns=selection['cpu_coefficient_ns'],
            reconstructed_manual_coefficient_ns=selection['manual_coefficient_ns'],
            reconstructed_cpu_normalized_rms=selection['cpu_normalized_rms'],
            reconstructed_manual_normalized_rms=selection['manual_reconstructed_normalized_rms'],
            manual_rms_exported=False, manual_model='same_as_actual_library_cpu_selection'))
        current = []
        for item in parsed['means']:
            subset = [r for r in native if r['n'] == item['n'] and r['invocation'] == item['invocation'] and r['phase'] == 'timed']
            need(len(subset) == 2, 'two timed native calls per callback')
            first = subset[0]
            row = dict(identity, n=item['n'], m=first['m'], N=item['N'],
                       input_fingerprint=first['input_fingerprint'], topology_fingerprint=first['topology_fingerprint'],
                       invocation=item['invocation'], native_timed_calls=2,
                       utc_start_ns=subset[0]['utc_start_ns'], utc_end_ns=subset[-1]['utc_end_ns'])
            for clock in CLOCKS:
                if clock.startswith('native_'):
                    field = 'elapsed_ns' if clock == 'native_steady' else 'process_cpu_elapsed_ns'
                    exact = Fraction(sum(r[field] for r in subset), 2)
                    value = float(exact)
                    seconds = value / 1e9
                else:
                    exact = None
                    value = item[clock]
                    seconds = item['manual_seconds' if clock == 'library_manual' else 'cpu_seconds']
                row[clock+'_ns'] = value
                row[clock+'_ns_exact'] = str(exact) if exact is not None else ''
                row[clock+'_seconds'] = seconds
                row[clock+'_ns_per_N'] = float(exact/item['N']) if exact is not None else value/item['N']
                row[clock+'_ns_per_N_exact'] = str(exact/item['N']) if exact is not None else ''
            observations.append(row)
            current.append(row)
        need(len(current) == 33, 'library callback coverage')
        for clock in CLOCKS:
            # Preserve actual library report order and seconds for source-matched fitting.
            points = [(r['N'], r[clock+'_seconds']) for r in current]
            options = [library.fit_model(points, model) for model in MODELS]
            best = library.choose_best(options)
            if clock == 'library_process_cpu':
                need(best['model'] == selection['selected_model'], 'actual model mismatch')
            choice = dict(identity, clock=clock, interval='full11', observations=33, distinct_sizes=11,
                          best_model=best['model'], best_normalized_rms=best['normalized_rms'],
                          actual_google_selection=(clock == 'library_process_cpu'))
            for option in options:
                model = option['model']
                coefficient = option['coefficient_ns']  # helper field is in the supplied seconds unit
                sse = sum(math.pow(y-coefficient*library.model_value(model, N), 2) for N, y in points)
                fits.append(dict(identity, clock=clock, interval='full11', model=model,
                    observations=33, distinct_sizes=11, coefficient_ns=coefficient*1e9,
                    squared_residual_sum_ns2=sse*1e18, normalized_rms=option['normalized_rms'],
                    normalized_rms_percent=100*option['normalized_rms'],
                    best_for_this_clock=(model == best['model']),
                    actual_google_selected=(clock == 'library_process_cpu' and model == selection['selected_model'])))
                choice[model+'_normalized_rms'] = option['normalized_rms']
                for r in current:
                    predicted = coefficient*library.model_value(model, r['N'])*1e9
                    residuals.append(dict(identity, clock=clock, model=model, n=r['n'], N=r['N'],
                        invocation=r['invocation'], observed_ns=r[clock+'_ns'], predicted_ns=predicted,
                        residual_ns=r[clock+'_ns']-predicted))
            choices.append(choice)
            previous = None
            for n in SIZES:
                subset = [r for r in current if r['n'] == n]
                need(len(subset) == 3, 'three callback observations per size')
                values = [r[clock+'_ns'] for r in subset]
                if clock.startswith('native_'):
                    exact = sum(Fraction(r[clock+'_ns_exact']) for r in subset)/3
                    mean = float(exact)
                else:
                    exact = None
                    mean = sum(values)/3
                N = subset[0]['N']
                row = dict(identity, clock=clock, n=n, m=subset[0]['m'], N=N,
                    input_fingerprint=subset[0]['input_fingerprint'], topology_fingerprint=subset[0]['topology_fingerprint'],
                    observations=3, native_calls_per_observation=2,
                    mean_ns=mean, mean_ns_exact=str(exact) if exact is not None else '',
                    mean_ns_per_N=float(exact/N) if exact is not None else mean/N,
                    mean_ns_per_N_exact=str(exact/N) if exact is not None else '',
                    median_callback_ns=statistics.median(values), minimum_callback_ns=min(values), maximum_callback_ns=max(values),
                    first_timed_utc_ns=min(r['utc_start_ns'] for r in subset), last_timed_utc_ns=max(r['utc_end_ns'] for r in subset))
                sizes.append(row)
                if previous is not None:
                    need(n == 2*previous['n'] and N == 2*previous['N'], 'not a dyadic edge')
                    exact_ratio = exact/Fraction(previous['mean_ns_exact']) if exact is not None else None
                    ratio = float(exact_ratio) if exact_ratio is not None else mean/previous['mean_ns']
                    adjacent.append(dict(identity, clock=clock, lower_n=previous['n'], upper_n=n,
                        lower_N=previous['N'], upper_N=N, lower_mean_ns=previous['mean_ns'], upper_mean_ns=mean,
                        time_growth=ratio, time_growth_exact=str(exact_ratio) if exact_ratio is not None else '',
                        mean_time_per_N_growth=ratio/2,
                        mean_time_per_N_growth_exact=str(exact_ratio/2) if exact_ratio is not None else '',
                        local_log_log_slope=math.log(ratio)/math.log(2),
                        scope='Adjacent finite-size arithmetic means, not an asymptotic exponent or independent estimate.'))
                previous = row
    tables = dict(native_calls=calls, observations=observations, library_selection=selections,
                  size_times=sizes, adjacent=adjacent, model_fits=fits, model_choices=choices, residuals=residuals)
    expected = dict(native_calls=1188, observations=396, library_selection=12, size_times=528,
                    adjacent=480, model_fits=288, model_choices=48, residuals=9504)
    need({k:len(v) for k,v in tables.items()} == expected, 'export matrix')
    need(sum(r['phase'] == 'warmup' for r in calls) == 396, 'warmup retention')
    return tables, contexts, flags


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--capture', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    capture, output = args.capture.resolve(), args.output.resolve()
    need(capture.name == 'capture.json' and capture.is_file(), 'published complete capture.json required')
    need(not output.exists(), 'fresh output required')
    bound = {}
    def bind(path, expected=None):
        p = str(Path(path).resolve())
        h = sha(p)
        need(expected is None or h == expected, 'input hash drift: '+p)
        need(p not in bound or bound[p] == h, 'inconsistent binding: '+p)
        bound[p] = h
    bind(__file__); bind(capture); bind(RUNNER, RUNNER_SHA)
    bind(LIBRARY, LIBRARY_SHA); bind(FORMULA, FORMULA_SHA)
    sys.dont_write_bytecode = True
    runner = module(RUNNER, 'causal_google_readonly_runner')
    info, native = runner.check(capture)  # complete read-only validation; never call capture()
    for path, digest in info['bound_sha256'].items():
        bind(path, digest)
    for path, digest in info['source_sha256'].items():
        bind(path, digest)
    bind(capture.parent/'continuous-campaign.json', info['clock_sha256'])
    for command in info['commands']:
        label = command['label']
        receipt = capture.parent/(label+'.json')
        bind(receipt, info['receipt_sha256'][label])
        record = read(receipt)
        for suffix in ('stdout', 'stderr'):
            bind(capture.parent/(label+'.'+suffix), record[suffix+'_sha256'])
    library = module(LIBRARY, 'causal_google_pure_library_schema')
    need(tuple(library.MODELS) == MODELS and tuple(library.SIZES) == SIZES, 'formula domain drift')
    tables, contexts, flags = aggregate(info, native, library, bind)
    for path, digest in bound.items():
        need(sha(path) == digest, 'final input drift: '+path)
    output.mkdir(parents=True, exist_ok=False)
    for name, rows in tables.items():
        write_csv(output/(name+'.csv'), rows)
    for name, value in (('library-contexts.json', contexts), ('clock-flags.json', flags)):
        with (output/name).open('x') as stream:
            json.dump(value, stream, indent=2); stream.write('\n')
    files = [name+'.csv' for name in tables]+['library-contexts.json', 'clock-flags.json']
    result = dict(schema='kkt_causal_google_analysis_v1', validation='pass',
        capture=str(capture), capture_sha256=bound[str(capture)], input_sha256=bound,
        output_sha256={name:sha(output/name) for name in files}, table_rows={name:len(rows) for name,rows in tables.items()},
        warmup_rows=396, timed_native_rows=792, library_two_call_observations=396,
        native_rows_removed=0, rows_adjusted=0, campaigns_pooled=False, native_execution=False,
        google_benchmark_commit=COMMIT, formula_source_sha256=FORMULA_SHA,
        actual_library_selection='Library process CPU selects the full11 model; the exported manual coefficient uses that same model. Only CPU RMS is exported.',
        size_summary='Arithmetic mean of three two-call observations; native means exactly equal six-call totals/6. Library ordinary aggregate rows are retained in bound raw JSON, not used as fit inputs.',
        offline_fit='All six pinned models, no intercept, equal weight per callback observation, absolute residuals normalized by mean duration. N/NlgN residuals included; other-clock selections are descriptive, not additional actual Google choices.',
        adjacent_scope='Ascending n pairs despite retained execution order; log(T2/T1)/log(2) from size means, with T/N growth. Finite differences, not asymptotic exponents.',
        limitations=['Three callbacks share a process; curves and opposite orders are not independent hardware samples.',
                     'No confidence interval, frequency, hardware-miss, cache mechanism or asymptotic proof.',
                     'Counter passes are separate experiments; this unchanged Google binary has no V6 counters.',
                     'Guard validation is not host quietness; inter-campaign gaps unmonitored.',
                     'Python reconstruction follows the pinned formula with checked tolerance, not bitwise native equivalence.'],
        clock_flag_count=len(flags))
    for path, digest in bound.items():
        need(sha(path) == digest, 'publication input drift: '+path)
    with (output/'analysis.json').open('x') as stream:
        json.dump(result, stream, indent=2); stream.write('\n')
    print(json.dumps({'validation':'pass', 'table_rows':result['table_rows']}))


if __name__ == '__main__':
    main()
