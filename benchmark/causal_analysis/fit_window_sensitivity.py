#!/usr/bin/env python3
"""All predeclared >=5-size windows of a COMPLETE actual Google analysis.

Read-only arithmetic: no runner import, native command, capture or fit-window
selection. The actual library's full11 label remains a separate input field.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
ANALYZER = ROOT/'benchmark/causal_analysis/analyze_google.py'
ANALYZER_SHA = '7d04a48193f554576af58f90a8259807f54417cda07e481e4b7a338618f59918'
LIBRARY = Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/current_complexity/analyze_complexity.py')
LIBRARY_SHA = '4ccd57d906c3fea7191f6819a6bf57e3aecdfa966b7eb0a11737752cdfc19c3f'
FORMULA = Path('/Users/random_person/Desktop/kkt-benchmark-dependencies/google-benchmark-v1.5.2-attempt04/src/complexity.cc')
FORMULA_SHA = '4ed74169a0db8eed8948448e9f70ce0d60cfa832db4f0afc7bdf6ed448d72b09'
SIZES = tuple(1 << exponent for exponent in range(10, 21))
MODELS = ('(1)', 'lgN', 'N', 'NlgN', 'N^2', 'N^3')
SPEC = ('curve_index', 'family', 'algorithm', 'graph_seed', 'sampling_seed', 'size_order')
EXPECTED = dict(native_calls=1188, observations=396, library_selection=12,
                size_times=528, adjacent=480, model_fits=288, model_choices=48,
                residuals=9504)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    def unique(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    return json.loads(path.read_text(), object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def read_csv(path):
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        need(reader.fieldnames and len(reader.fieldnames) == len(set(reader.fieldnames)),
             'CSV header shape')
        result = list(reader)
    need(all(None not in row and None not in row.values() for row in result), 'CSV row shape')
    return result


def write_csv(path, rows):
    need(rows and all(list(row) == list(rows[0]) for row in rows), 'output CSV shape')
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def windows():
    # Fixed before any result is read: every contiguous interval of >=5 sizes.
    result = [(lo, hi) for lo in range(7) for hi in range(lo + 4, 11)]
    need(len(result) == 28 and len(set(result)) == 28, 'window declaration')
    return result


def calculate(observations, selections, library):
    need(len(observations) == 396 and len(selections) == 12, 'complete curve matrix')
    need([int(row['curve_index']) for row in selections] == list(range(12)), 'curve order')
    need({int(row['curve_index']) for row in observations} == set(range(12)), 'observation curve set')
    expected_identities = {(family, seed, order) for family in
        ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random') for seed in
        ('19000013', '19000043') for order in ('ascending', 'descending')}
    need({(row['family'], row['graph_seed'], row['size_order']) for row in selections}
         == expected_identities, 'all twelve separate identities')
    fits, choices = [], []
    for selection in selections:
        identity = {key: selection[key] for key in SPEC}
        curve = [row for row in observations if row['curve_index'] == identity['curve_index']]
        need(len(curve) == 33 and all(all(row[key] == value for key, value in identity.items())
             for row in curve), 'observation identity')
        need(identity['algorithm'] == 'kkt' and identity['sampling_seed'] == '3001', 'policy scope')
        order = SIZES if identity['size_order'] == 'ascending' else SIZES[::-1]
        need([(int(row['n']), int(row['invocation'])) for row in curve]
             == [(n, repetition) for n in order for repetition in range(3)], 'callback order')
        density = 16 if identity['family'] == 'gnm_random' else 32
        for row in curve:
            n, m, N = (int(row[key]) for key in ('n', 'm', 'N'))
            need(m == density*n and N == n+m, 'N=n+m')
            duration = float(row['library_process_cpu_seconds'])
            need(math.isfinite(duration) and duration > 0, 'positive finite CPU observation')
            need(int(row['native_timed_calls']) == 2, 'callback averaging scope')
        need(selection['selected_by'] == 'actual_library_process_cpu' and
             int(selection['observations']) == 33 and int(selection['distinct_sizes']) == 11,
             'actual selection scope')
        for window_index, (lo, hi) in enumerate(windows()):
            # Filter without sorting: retain actual library callback order.
            subset = [row for row in curve if SIZES[lo] <= int(row['n']) <= SIZES[hi]]
            count = hi-lo+1
            need(len(subset) == 3*count, 'window observations')
            points = [(int(row['N']), float(row['library_process_cpu_seconds'])) for row in subset]
            options = [library.fit_model(points, model) for model in MODELS]
            best = library.choose_best(options)
            is_full = (lo == 0 and hi == 10)
            if is_full:
                need(best['model'] == selection['selected_model'], 'full11 actual label changed')
                library.close(best['coefficient_ns']*1e9, float(selection['exported_cpu_coefficient_ns']),
                              'full11 actual coefficient')
                library.close(best['normalized_rms'], float(selection['exported_cpu_normalized_rms']),
                              'full11 actual RMS', absolute=1e-12)
            weight_denominator = sum(N*N for N, _ in points)
            largest = (density+1)*SIZES[hi]
            largest_share = Fraction(3*largest*largest, weight_denominator)
            top_two_share = Fraction(3*(largest*largest+(largest//2)**2), weight_denominator)
            linear = next(option for option in options if option['model'] == 'N')
            # a = sum(N*T)/sum(N^2) = sum(w*(T/N)), w=N^2/sum(N^2).
            weighted_linear = sum((N*N/weight_denominator)*(time/N) for N, time in points)
            library.close(weighted_linear, linear['coefficient_ns'], 'linear weighted-mean identity')
            base = dict(identity, clock='library_process_cpu', window_index=window_index,
                lower_size_index=lo, upper_size_index=hi, lower_n=SIZES[lo], upper_n=SIZES[hi],
                lower_N=(density+1)*SIZES[lo], upper_N=largest,
                distinct_sizes=count, observations=len(points),
                actual_full11_selected_model=selection['selected_model'], full11_window=is_full,
                scope='Offline window reconstruction; actual full11 label is never replaced.')
            choice = dict(base, window_best_model=best['model'],
                best_normalized_rms=best['normalized_rms'],
                linear_coefficient_ns_per_N=linear['coefficient_ns']*1e9,
                weighted_mean_time_per_N_ns=weighted_linear*1e9,
                largest_size_linear_weight=float(largest_share), largest_size_linear_weight_exact=str(largest_share),
                two_largest_sizes_linear_weight=float(top_two_share), two_largest_sizes_linear_weight_exact=str(top_two_share))
            for option in options:
                coefficient = option['coefficient_ns']  # The supplied fit unit is seconds.
                sse = sum(math.pow(time-coefficient*library.model_value(option['model'], N), 2)
                          for N, time in points)
                fits.append(dict(base, model=option['model'], coefficient_ns=coefficient*1e9,
                    squared_residual_sum_ns2=sse*1e18, normalized_rms=option['normalized_rms'],
                    normalized_rms_percent=100*option['normalized_rms'],
                    best_in_this_window=(option['model'] == best['model'])))
                choice[option['model']+'_normalized_rms'] = option['normalized_rms']
            choices.append(choice)
    need((len(fits), len(choices)) == (2016, 336), 'complete output matrix')
    return fits, choices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, required=True, help='Completed analyze_google analysis.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    analysis, output = args.analysis.resolve(), args.output.resolve()
    need(analysis.name == 'analysis.json' and analysis.is_file(), 'complete published analysis required')
    need(not output.exists(), 'fresh output required')
    bound = {}
    def bind(path, expected=None):
        path = Path(path).resolve(); digest = sha(path)
        need(expected is None or digest == expected, 'input hash drift: '+str(path))
        need(str(path) not in bound or bound[str(path)] == digest, 'inconsistent input binding')
        bound[str(path)] = digest
    bind(__file__); bind(analysis); bind(ANALYZER, ANALYZER_SHA)
    bind(LIBRARY, LIBRARY_SHA); bind(FORMULA, FORMULA_SHA)
    info = read_json(analysis)
    need(info['schema'] == 'kkt_causal_google_analysis_v1' and info['validation'] == 'pass', 'analysis status')
    need(info['table_rows'] == EXPECTED and info['warmup_rows'] == 396 and info['timed_native_rows'] == 792,
         'complete analysis counts')
    need(info['campaigns_pooled'] is False and info['rows_adjusted'] == 0 and info['native_rows_removed'] == 0,
         'unpooled unmodified analysis')
    for path, digest in ((ANALYZER, ANALYZER_SHA), (LIBRARY, LIBRARY_SHA), (FORMULA, FORMULA_SHA)):
        need(info['input_sha256'].get(str(path.resolve())) == digest, 'analysis source join')
    capture = Path(info['capture']).resolve()
    need(capture.name == 'capture.json', 'published capture join')
    bind(capture, info['capture_sha256'])
    expected_files = {name+'.csv' for name in EXPECTED} | {'library-contexts.json', 'clock-flags.json'}
    need(set(info['output_sha256']) == expected_files, 'complete analysis export inventory')
    for name, digest in info['output_sha256'].items():
        bind(analysis.parent/name, digest)
    observations = read_csv(analysis.parent/'observations.csv')
    selections = read_csv(analysis.parent/'library_selection.csv')
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('pinned_google_pure_window_formula', LIBRARY)
    library = importlib.util.module_from_spec(spec); spec.loader.exec_module(library)
    need(tuple(library.MODELS) == MODELS and tuple(library.SIZES) == SIZES, 'formula domain')
    fits, choices = calculate(observations, selections, library)
    for path, digest in bound.items():
        need(sha(path) == digest, 'input changed before publication')
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output/'model_fits.csv', fits)
    write_csv(output/'window_choices.csv', choices)
    full_weight = Fraction(4**10, sum(4**i for i in range(11)))
    full_top_two = Fraction(4**10+4**9, sum(4**i for i in range(11)))
    result = dict(schema='kkt_google_window_sensitivity_v1', validation='pass',
        analysis=str(analysis), analysis_sha256=bound[str(analysis)], input_sha256=bound,
        output_sha256={name:sha(output/name) for name in ('model_fits.csv', 'window_choices.csv')},
        curves=12, windows_per_curve=28, model_rows=len(fits), choice_rows=len(choices),
        windows=[dict(index=i, lower_n=SIZES[lo], upper_n=SIZES[hi], sizes=hi-lo+1)
                 for i, (lo, hi) in enumerate(windows())],
        formula='Pinned Google Benchmark v1.5.2, all six models, no intercept, equal absolute-error weight per callback, RMS divided by mean duration; strict < tie order.',
        linear_identity='a=sum(N*T)/sum(N^2)=sum(w*(T/N)), w=N^2/sum(N^2). Three callbacks per size; the common factor three cancels in per-size weights.',
        full11_largest_weight_exact=str(full_weight), full11_largest_weight=float(full_weight),
        full11_two_largest_weight_exact=str(full_top_two), full11_two_largest_weight=float(full_top_two),
        actual_full11_label_changed=False, campaigns_pooled=False, native_execution=False,
        limitations=['Every contiguous window with at least five sizes is retained; none is selected as the answer.',
                     'Window results are offline descriptive reconstructions, not new actual Google executions or asymptotic proofs.',
                     'Overlapping windows reuse observations and are strongly dependent; counts of chosen models are not independent votes.',
                     'Three callbacks share each curve process; no confidence interval, p-value or effective sample-size claim.',
                     'Only actual library CPU observations are fitted; no metric switching to choose a favorable result.',
                     'This stage verifies the completed analysis artifacts and source/capture joins; it does not rerun the original capture validator.'])
    for path, digest in bound.items():
        need(sha(path) == digest, 'input changed at publication')
    with (output/'analysis.json').open('x') as stream:
        json.dump(result, stream, indent=2); stream.write('\n')
    print(json.dumps({'validation':'pass', 'model_rows':len(fits), 'choice_rows':len(choices)}))


if __name__ == '__main__':
    main()
