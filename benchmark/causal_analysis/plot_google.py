#!/usr/bin/env python3
"""Plot COMPLETE actual Google exports; no workload, experiment import or fit.

Usage (root renders only after complete validated analysis):
  /usr/local/opt/python@3.14/bin/python3.14 benchmark/causal_analysis/plot_google.py \
    --analysis /absolute/completed/analysis.json \
    --windows /absolute/completed-window-analysis/analysis.json \
    --output /absolute/fresh/figures

Omit --windows for the three-family CPU/N figure alone. Writes PNG/SVG/PDF,
132 normalized size rows, optional 336 window rows, and a final render.json.
Means/ranges and model labels come from exports. Only unit normalization and
the ratio of two exported RMS scores are calculated here; no models are fitted.
Callback ranges are not CIs. Overlapping windows are descriptive, not votes or
certificates; every window's winning label among all six models is retained.
The frozen plot.py and all source/measurement files remain untouched.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANALYZER_SHA = '7d04a48193f554576af58f90a8259807f54417cda07e481e4b7a338618f59918'
WINDOW_SHA = '6a2ef08350e4e1a356cb28cab7f2a156b758f3301f69e10d0ffa9995f8b1b4fb'
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
TITLES = ('Hierarchy', 'Shuffled weights', 'Random')
SEEDS = (19000013, 19000043)
ORDERS = ('ascending', 'descending')
SIZES = tuple(1 << e for e in range(10, 21))
CLOCKS = ('native_steady', 'native_process_cpu', 'library_manual', 'library_process_cpu')
MODELS = ('(1)', 'lgN', 'N', 'NlgN', 'N^2', 'N^3')
MODEL_TEXT = {'(1)': '1', 'lgN': 'lg N', 'N': 'N', 'NlgN': 'N log N', 'N^2': 'N²', 'N^3': 'N³'}
CELL_TEXT = dict(MODEL_TEXT, NlgN='N·lg', lgN='lg')
SPEC = ('curve_index', 'family', 'algorithm', 'graph_seed', 'sampling_seed', 'size_order')
EXPECTED = dict(native_calls=1188, observations=396, library_selection=12,
                size_times=528, adjacent=480, model_fits=288, model_choices=48, residuals=9504)
COLORS = ('#2166a5', '#d4652c')
PAPER = '#fcfbf8'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, 'duplicate JSON key')
            result[key] = value
        return result
    return json.loads(path.read_text(), object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def rows(path):
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        need(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames), 'CSV header')
        result = list(reader)
    need(all(None not in row and None not in row.values() for row in result), 'CSV row width')
    return result


def number(row, field, positive=False):
    value = float(row[field])
    need(math.isfinite(value) and (value > 0 if positive else value >= 0), 'invalid '+field)
    return value


def close(a, b, label):
    need(math.isclose(a, b, rel_tol=2e-10, abs_tol=1e-12), label)


def identity(row):
    return tuple(row[key] for key in SPEC)


def table(path, key):
    result = {}
    for row in rows(path):
        k = key(row)
        need(k not in result, 'duplicate row in '+path.name)
        result[k] = row
    return result


def size_label(n):
    return '1M' if n == 1048576 else str(n//1024)+'K'


def windows():
    return [(lo, hi) for lo in range(7) for hi in range(lo+4, 11)]


def load(analysis, window_analysis, bind):
    bind(analysis)
    info = read_json(analysis)
    need(info['schema'] == 'kkt_causal_google_analysis_v1' and info['validation'] == 'pass', 'complete analysis')
    need(info['table_rows'] == EXPECTED and info['warmup_rows'] == 396 and info['timed_native_rows'] == 792,
         'complete full11 matrix')
    need(info['campaigns_pooled'] is False and info['native_rows_removed'] == 0 and info['rows_adjusted'] == 0,
         'unpooled, unmodified observations required')
    analyzer = (HERE/'analyze_google.py').resolve()
    bind(analyzer, ANALYZER_SHA)
    need(info['input_sha256'].get(str(analyzer)) == ANALYZER_SHA, 'analyzer source join')
    expected_files = {name+'.csv' for name in EXPECTED} | {'library-contexts.json', 'clock-flags.json'}
    need(set(info['output_sha256']) == expected_files, 'analysis export inventory')
    for name, digest in info['output_sha256'].items():
        bind(analysis.parent/name, digest)
    selections = table(analysis.parent/'library_selection.csv', lambda r: int(r['curve_index']))
    need(set(selections) == set(range(12)), 'twelve selections')
    curves = {(r['family'], int(r['graph_seed']), r['size_order']): i for i, r in selections.items()}
    need(set(curves) == {(f, s, o) for f in FAMILIES for s in SEEDS for o in ORDERS}, 'curve identities')
    for row in selections.values():
        need(row['algorithm'] == 'kkt' and row['sampling_seed'] == '3001' and
             row['selected_by'] == 'actual_library_process_cpu' and row['selected_model'] in MODELS and
             int(row['observations']) == 33 and int(row['distinct_sizes']) == 11, 'actual selection scope')
        number(row, 'exported_cpu_normalized_rms')
    times = table(analysis.parent/'size_times.csv', lambda r: (int(r['curve_index']), r['clock'], int(r['n'])))
    fits = table(analysis.parent/'model_fits.csv', lambda r: (int(r['curve_index']), r['clock'], r['model']))
    need(set(times) == {(i, c, n) for i in selections for c in CLOCKS for n in SIZES}, 'size matrix')
    need(set(fits) == {(i, c, m) for i in selections for c in CLOCKS for m in MODELS}, 'six-model matrix')
    plotted = []
    for (i, clock, n), row in times.items():
        need(identity(row) == identity(selections[i]), 'size identity')
        m, N = int(row['m']), int(row['N'])
        need(m == (16 if row['family'] == 'gnm_random' else 32)*n and N == n+m, 'N domain')
        need(int(row['observations']) == 3 and int(row['native_calls_per_observation']) == 2, 'callback counts')
        mean, low, high = [number(row, k, True) for k in ('mean_ns', 'minimum_callback_ns', 'maximum_callback_ns')]
        need(low <= mean+1e-8 and mean <= high+1e-8, 'mean within callback range')
        close(number(row, 'mean_ns_per_N', True), mean/N, 'normalized mean')
        if clock == 'library_process_cpu':
            plotted.append({k: row[k] for k in SPEC} | dict(n=n, N=N, mean_ns_per_N=mean/N,
                minimum_callback_ns_per_N=low/N, maximum_callback_ns_per_N=high/N,
                actual_full11_model=selections[i]['selected_model'],
                actual_full11_normalized_rms=number(selections[i], 'exported_cpu_normalized_rms')))
    for (i, clock, model), row in fits.items():
        need(identity(row) == identity(selections[i]) and row['interval'] == 'full11' and
             int(row['observations']) == 33 and int(row['distinct_sizes']) == 11, 'full fit identity')
        number(row, 'normalized_rms')
        if clock == 'library_process_cpu':
            expected = model == selections[i]['selected_model']
            need(row['actual_google_selected'] == str(expected) and row['best_for_this_clock'] == str(expected),
                 'actual full11 label differs from CPU reconstruction')
            if expected:
                close(number(row, 'normalized_rms'), number(selections[i], 'exported_cpu_normalized_rms'),
                      'actual full11 RMS join')
    need(len(plotted) == 132, '132 CPU size points')
    window_rows = []
    if window_analysis is not None:
        bind(window_analysis)
        win = read_json(window_analysis)
        bind(HERE/'fit_window_sensitivity.py', WINDOW_SHA)
        need(win['schema'] == 'kkt_google_window_sensitivity_v1' and win['validation'] == 'pass' and
             win['analysis_sha256'] == sha(analysis) and Path(win['analysis']).resolve() == analysis,
             'window analysis source join')
        need(win['input_sha256'].get(str((HERE/'fit_window_sensitivity.py').resolve())) == WINDOW_SHA,
             'window source join')
        need((win['curves'], win['windows_per_curve'], win['model_rows'], win['choice_rows']) == (12, 28, 2016, 336)
             and win['actual_full11_label_changed'] is False and win['campaigns_pooled'] is False, 'window matrix')
        need(win['windows'] == [dict(index=i, lower_n=SIZES[lo], upper_n=SIZES[hi], sizes=hi-lo+1)
                               for i, (lo, hi) in enumerate(windows())], 'declared windows')
        need(set(win['output_sha256']) == {'model_fits.csv', 'window_choices.csv'}, 'window export inventory')
        for name, digest in win['output_sha256'].items():
            bind(window_analysis.parent/name, digest)
        wf = table(window_analysis.parent/'model_fits.csv',
                   lambda r: (int(r['curve_index']), int(r['window_index']), r['model']))
        choices = table(window_analysis.parent/'window_choices.csv',
                        lambda r: (int(r['curve_index']), int(r['window_index'])))
        need(set(choices) == {(i, w) for i in selections for w in range(28)} and
             set(wf) == {(i, w, m) for i in selections for w in range(28) for m in MODELS}, 'all windows/models')
        for (i, w), choice in sorted(choices.items()):
            lo, hi = windows()[w]
            need(identity(choice) == identity(selections[i]) and choice['clock'] == 'library_process_cpu' and
                 (int(choice['lower_n']), int(choice['upper_n']), int(choice['distinct_sizes']), int(choice['observations']))
                 == (SIZES[lo], SIZES[hi], hi-lo+1, 3*(hi-lo+1)), 'window endpoints/counts')
            best = choice['window_best_model']
            need(best in MODELS and choice['actual_full11_selected_model'] == selections[i]['selected_model'] and
                 choice['full11_window'] == str((lo, hi) == (0, 10)), 'window label provenance')
            scores = {}
            for model in MODELS:
                fit = wf[(i, w, model)]
                need(identity(fit) == identity(choice) and fit['clock'] == choice['clock'] and
                     fit['lower_n'] == choice['lower_n'] and fit['upper_n'] == choice['upper_n'] and
                     fit['best_in_this_window'] == str(model == best), 'window fit join')
                scores[model] = number(fit, 'normalized_rms')
                close(scores[model], number(choice, model+'_normalized_rms'), 'window RMS join')
            close(scores[best], number(choice, 'best_normalized_rms'), 'winner RMS')
            if (lo, hi) == (0, 10):
                need(best == selections[i]['selected_model'], 'full11 actual label changed')
                for model in MODELS:
                    close(scores[model], number(fits[(i, 'library_process_cpu', model)], 'normalized_rms'), 'full11 fits')
            ratio = scores['N']/scores['NlgN'] if scores['NlgN'] else ('infinity' if scores['N'] else 'undefined')
            window_rows.append({k: choice[k] for k in SPEC} | dict(window_index=w,
                lower_size_index=lo, upper_size_index=hi, lower_n=SIZES[lo], upper_n=SIZES[hi],
                winning_model=best, actual_full11_model=selections[i]['selected_model'],
                N_over_NlgN_relative_rms=ratio, **{m+'_normalized_rms': scores[m] for m in MODELS}))
    return selections, curves, sorted(plotted, key=lambda r: (int(r['curve_index']), r['n'])), window_rows


def write_csv(path, data):
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(data)


def render(output, selections, curves, points, window_rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.titleweight': 'bold',
        'figure.facecolor': PAPER, 'axes.facecolor': PAPER, 'savefig.facecolor': PAPER,
        'svg.fonttype': 'none', 'pdf.fonttype': 42})
    products = []
    def save(fig, name):
        for extension in ('png', 'svg', 'pdf'):
            path = output/(name+'.'+extension)
            fig.savefig(path, dpi=200, facecolor=PAPER)
            products.append(path.name)
        plt.close(fig)
    fig = plt.figure(figsize=(17, 7.6))
    grid = fig.add_gridspec(2, 3, height_ratios=(4.2, 1), left=.065, right=.985,
                           top=.80, bottom=.145, hspace=.46, wspace=.14)
    ymax = max(r['maximum_callback_ns_per_N'] for r in points)*1.08
    for column, (family, title) in enumerate(zip(FAMILIES, TITLES)):
        ax = fig.add_subplot(grid[0, column]); detail = fig.add_subplot(grid[1, column]); detail.axis('off')
        for si, seed in enumerate(SEEDS):
            for oi, order in enumerate(ORDERS):
                curve = curves[(family, seed, order)]
                data = [r for r in points if int(r['curve_index']) == curve]
                xs = [r['n'] for r in data]; means = [r['mean_ns_per_N'] for r in data]
                low = [r['minimum_callback_ns_per_N'] for r in data]
                high = [r['maximum_callback_ns_per_N'] for r in data]
                ax.fill_between(xs, low, high, color=COLORS[si], alpha=.075, linewidth=0)
                ax.vlines(xs, low, high, color=COLORS[si], alpha=.35, linewidth=.8)
                ax.plot(xs, means, color=COLORS[si], ls='-' if oi == 0 else '--',
                        marker='o' if oi == 0 else '^', ms=3.5, lw=1.65, alpha=.95)
                actual = selections[curve]
                detail.text(0, .83-.25*(2*si+oi),
                    f'G{si+1} {"↑" if oi == 0 else "↓"}   {MODEL_TEXT[actual["selected_model"]]}'
                    f'   ·   RMS {100*float(actual["exported_cpu_normalized_rms"]):.2f}%',
                    color=COLORS[si], fontsize=9.5, transform=detail.transAxes)
        ax.set(xscale='log', ylim=(0, ymax), title=title, xlabel='Vertices n')
        ax.set_xticks(SIZES, [size_label(n) for n in SIZES], rotation=45, ha='right', fontsize=8)
        ax.grid(axis='y', color='#c7c6c1', alpha=.55, linewidth=.6); ax.set_axisbelow(True)
        if column == 0:
            ax.set_ylabel('Library process CPU time / N  (ns per input item)')
        detail.set_title('Actual full-11-size CPU selection', loc='left', fontsize=9, color='#555555', pad=7)
    handles = [Line2D([], [], color=COLORS[si], ls='-' if oi == 0 else '--',
        marker='o' if oi == 0 else '^', ms=4, label=f'G{si+1} · {order}')
        for si in range(2) for oi, order in enumerate(ORDERS)]
    fig.suptitle('KKT CPU time per input item across 11 sizes', x=.065, y=.965, ha='left', fontsize=21)
    fig.text(.065, .915, 'Actual Google Benchmark v1.5.2  ·  selected prefix configuration  ·  N = n + m', color='#444444')
    fig.legend(handles=handles, ncol=4, loc='upper left', bbox_to_anchor=(.060, .895), frameon=False, fontsize=9)
    fig.text(.065, .085, 'Points: means of three callback observations; bands/whiskers: observed min–max, not confidence intervals. Each callback averages two solver calls.\n'
             'G1 = 19000013; G2 = 19000043. ↑ / ↓ denote execution order, not trend. Shared linear y scale; all 12 curves and all 132 size points retained.\n'
             'Model labels use the library CPU selection over all 11 sizes. A selected finite-range model is not an asymptotic certificate.',
             fontsize=9, color='#444444', va='top', linespacing=1.5)
    save(fig, 'google-cpu-per-N')
    if window_rows:
        finite_logs = [math.log2(r['N_over_NlgN_relative_rms']) for r in window_rows
                       if isinstance(r['N_over_NlgN_relative_rms'], (int, float)) and r['N_over_NlgN_relative_rms'] > 0]
        limit = max(1., math.ceil(max((abs(v) for v in finite_logs), default=0)*2)/2)
        norm = TwoSlopeNorm(vmin=-limit, vcenter=0., vmax=limit)
        cmap = plt.get_cmap('RdBu').copy(); cmap.set_bad('#e9e7e1')
        fig, axes = plt.subplots(3, 4, figsize=(17, 13.8))
        fig.subplots_adjust(left=.065, right=.89, bottom=.16, top=.865, hspace=.55, wspace=.28)
        for fi, family in enumerate(FAMILIES):
            for si, seed in enumerate(SEEDS):
                for oi, order in enumerate(ORDERS):
                    ax = axes[fi, 2*si+oi]; curve = curves[(family, seed, order)]
                    data = [r for r in window_rows if int(r['curve_index']) == curve]
                    matrix = [[math.nan]*7 for _ in range(7)]
                    for row in data:
                        ratio = row['N_over_NlgN_relative_rms']
                        value = math.nan if ratio == 'undefined' else (limit if ratio == 'infinity' else
                                -limit if ratio == 0 else math.log2(ratio))
                        y, x = row['lower_size_index'], row['upper_size_index']-4; matrix[y][x] = value
                    image = ax.imshow(matrix, cmap=cmap, norm=norm, origin='upper', aspect='auto', interpolation='none')
                    for row in data:
                        y, x = row['lower_size_index'], row['upper_size_index']-4; value = matrix[y][x]
                        suffix = '\n0/0' if row['N_over_NlgN_relative_rms'] == 'undefined' else ('\n∞' if row['N_over_NlgN_relative_rms'] == 'infinity' else '\n0' if row['N_over_NlgN_relative_rms'] == 0 else '')
                        ax.text(x, y, CELL_TEXT[row['winning_model']]+suffix, ha='center', va='center', fontsize=8,
                                color='white' if math.isfinite(value) and abs(value) > .56*limit else '#222222')
                    ax.add_patch(Rectangle((5.5, -.5), 1, 1, fill=False, edgecolor='#d1a218', linewidth=2.2))
                    ax.set_xticks(range(7), [size_label(n) for n in SIZES[4:]], rotation=45, ha='right', fontsize=8)
                    ax.set_yticks(range(7), [size_label(n) for n in SIZES[:7]], fontsize=8)
                    ax.set_xlabel('Window upper n', fontsize=8)
                    if si == 0 and oi == 0:
                        ax.set_ylabel('Window lower n', fontsize=9)
                    ax.set_title(f'{TITLES[fi]} · G{si+1} {"↑" if oi == 0 else "↓"}\n'
                                 f'Actual full11: {MODEL_TEXT[selections[curve]["selected_model"]]}', fontsize=10, loc='left')
                    for spine in ax.spines.values(): spine.set_visible(False)
        color_ax = fig.add_axes((.92, .34, .014, .35))
        bar = fig.colorbar(image, cax=color_ax, ticks=[-limit, -limit/2, 0, limit/2, limit])
        bar.ax.set_yticklabels([f'{2**v:.3g}×' for v in [-limit, -limit/2, 0, limit/2, limit]])
        bar.set_label('Relative RMS: N / N log N  (log color scale)', fontsize=10, labelpad=12)
        fig.suptitle('How the fit depends on the size window', x=.065, y=.965, ha='left', fontsize=22)
        fig.text(.065, .918, 'All 28 contiguous windows with at least five sizes, separately for every curve.\n'
                 'Blue: N log N has lower RMS than N. Red: N has lower RMS. Cell text names the winner among all six exported models.',
                 fontsize=11, color='#444444', linespacing=1.5)
        fig.text(.065, .073, 'Cell labels: 1, lg, N, N·lg, N², N³. Gold outline: the full 1K–1M window; its label matches the actual library CPU selection.\n'
                 'Color compares only N and N log N; another model can win. All 2,016 model scores remain in the bound window exports.\n'
                 'Overlapping windows reuse observations: they are descriptive sensitivity views, not independent votes or complexity certificates. No new fit is computed here.\n'
                 'If a score is exactly zero, 0 / ∞ cells use the color-scale edge; 0/0 is undefined and gray. Ordinary finite ratios are never clipped.',
                 fontsize=9, color='#444444', va='top', linespacing=1.5)
        save(fig, 'google-fit-window-sensitivity')
    return products, matplotlib.__version__


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, required=True)
    parser.add_argument('--windows', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    analysis = args.analysis.resolve(); window_analysis = args.windows.resolve() if args.windows else None
    output = args.output.resolve()
    need(analysis.name == 'analysis.json' and analysis.is_file(), 'published complete analysis required')
    need(not output.exists(), 'fresh output directory required')
    bound = {}
    def bind(path, expected=None):
        path = Path(path).resolve(); digest = sha(path)
        need(expected is None or digest == expected, 'input hash drift: '+str(path))
        need(str(path) not in bound or bound[str(path)] == digest, 'inconsistent input: '+str(path))
        bound[str(path)] = digest
    bind(__file__)
    selections, curves, points, window_rows = load(analysis, window_analysis, bind)
    for path, digest in bound.items(): need(sha(path) == digest, 'input changed before render')
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output/'size_plot_data.csv', points)
    if window_rows: write_csv(output/'window_plot_data.csv', window_rows)
    products, version = render(output, selections, curves, points, window_rows)
    products += ['size_plot_data.csv']+(['window_plot_data.csv'] if window_rows else [])
    for path, digest in bound.items(): need(sha(path) == digest, 'input changed during render')
    result = dict(schema='kkt_causal_google_plots_v1', validation='pass',
        analysis=str(analysis), window_analysis=str(window_analysis) if window_analysis else None,
        input_sha256=bound, output_sha256={name:sha(output/name) for name in products},
        matplotlib_version=version, curves=12, size_points=len(points), window_cells=len(window_rows),
        actual_full11_labels={str(i):r['selected_model'] for i,r in selections.items()},
        new_fits_computed=False, native_execution=False, rendered_images_visually_reviewed=False,
        scope='Library process CPU only; ranges are observed callback min/max, not CIs. All six-model window labels retained; no selection of a favorable window.')
    with (output/'render.json').open('x') as stream:
        json.dump(result, stream, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({'validation':'pass', 'size_points':len(points), 'window_cells':len(window_rows)}))


if __name__ == '__main__':
    main()
