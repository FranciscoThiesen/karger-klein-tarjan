#!/usr/bin/env python3
"""Plot complete, validated size-extension tables; never launch a solver."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil

FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
NAMES = ('Hierarchy', 'Shuffled hierarchy', 'Random')
SEEDS = (19000013, 19000043)
ORDERS = ('ascending', 'descending')
CLOCKS = ('wall_ns', 'cpu_ns')
SIZES = (2**20, 2**21, 2**22)
COUNTERS = ('contraction_edge_visits', 'verifier_edge_visits', 'lca_queries',
            'initialized_slots', 'path_binary_search_steps', 'path_query_visits')
COLORS = ('#246BCE', '#B95026')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def read_rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))

def load(folder):
    manifest = folder / 'analysis.json'
    info = json.loads(manifest.read_text())
    require(info['schema'] == 'larger_prefix_analysis_v1' and info['validation'] == 'pass',
            'completed validated analysis required')
    require(info['rows'] == 216 and info['plain_timed'] == 108 and info['plain_warmups'] == 36,
            'complete fixed study required')
    required_tables = {'cases.csv', 'plain_raw.csv', 'adjacent_growth.csv',
                       'endpoint_growth.csv', 'work_counters.csv'}
    require(required_tables <= set(info['output_sha256']), 'consumed tables missing from analysis hashes')
    bound = {str(manifest): sha(manifest), str(Path(__file__).resolve()): sha(Path(__file__))}
    for name, digest in info['output_sha256'].items():
        path = folder / name
        require(path.is_file() and sha(path) == digest, 'changed analysis output: ' + name)
        bound[str(path)] = digest
    cases = read_rows(folder / 'cases.csv')
    work = read_rows(folder / 'work_counters.csv')
    require(len(cases) == 72 and len(work) == 1170, 'complete timing/work tables required')
    timings = {}
    identities = {}
    for row in cases:
        key = (row['family'], int(row['graph_seed']), row['order'], row['clock'], int(row['n']))
        require(key not in timings and int(row['sampling_seed']) == 3001 and int(row['observations']) == 3,
                'duplicate timing key or changed repetition/seed')
        require(int(row['N']) == int(row['n']) + int(row['m']), 'wrong normalization')
        identity_key = (row['family'], int(row['graph_seed']), int(row['n']))
        identity = tuple(row[k] for k in ('m', 'N', 'input_fingerprint', 'topology_fingerprint'))
        require(identity_key not in identities or identities[identity_key] == identity,
                'timing input differs across clocks or orders')
        identities[identity_key] = identity
        require(0 < float(row['minimum_ns']) <= float(row['median_ns']) <= float(row['maximum_ns']),
                'invalid trial range')
        timings[key] = row
    expected = {(f, s, o, c, n) for f in FAMILIES for s in SEEDS for o in ORDERS for c in CLOCKS for n in SIZES}
    require(set(timings) == expected, 'missing family/seed/order/clock/size')
    counts = {}
    for row in work:
        key = (row['family'], int(row['graph_seed']), row['counter'], int(row['n']))
        require(key not in counts and int(row['sampling_seed']) == 3001, 'duplicate work key')
        require(int(row['N']) == int(row['n']) + int(row['m']) and int(row['value']) >= 0, 'invalid work row')
        identity_key = (row['family'], int(row['graph_seed']), int(row['n']))
        require(identity_key in identities and (row['m'], row['N']) == identities[identity_key][:2],
                'work input size does not join timing')
        counts[key] = row
    fields = {r['counter'] for r in work}
    require(len(fields) == 65 and set(COUNTERS) <= fields, 'missing logical counters')
    require(set(counts) == {(f, s, c, n) for f in FAMILIES for s in SEEDS for c in fields for n in SIZES},
            'incomplete counter matrix')
    return info, timings, counts, bound

def ratio(a, b, field):
    denominator = float(a[field]) / int(a['N'])
    return None if denominator == 0 else (float(b[field]) / int(b['N'])) / denominator

def render(folder, output):
    info, timing, work, bound = load(folder)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.titlesize': 12, 'axes.labelsize': 10,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.edgecolor': '#9DA7B1', 'grid.color': '#DCE2E7',
                         'text.color': '#142536', 'axes.labelcolor': '#142536',
                         'svg.fonttype': 'none', 'figure.facecolor': 'white'})
    output.mkdir(parents=True, exist_ok=False)
    record = dict(validation='running', native_execution=False, analysis=str(folder / 'analysis.json'),
                  input_sha256=bound, warmups_plotted=False, source='selected experimental prefix implementation',
                  note='Host quietness was not verified. Finite interval; no Google fit, competitor crossover, asymptotic proof or cache attribution.')
    def save(fig, name):
        for suffix in ('png', 'svg', 'pdf'):
            fig.savefig(output / (name + '.' + suffix), dpi=170, facecolor='white')
        plt.close(fig)
    def axes_grid(title, subtitle):
        fig, axes = plt.subplots(2, 3, figsize=(13.6, 8.1))
        fig.subplots_adjust(left=.075, right=.98, bottom=.17, top=.80, wspace=.27, hspace=.37)
        fig.text(.075, .952, title, fontsize=21, weight='bold')
        fig.text(.075, .91, subtitle, fontsize=10.5)
        for i, clock in enumerate(CLOCKS):
            for j, name in enumerate(NAMES):
                ax = axes[i, j]
                ax.set_title(name + ' · ' + ('wall time' if clock == 'wall_ns' else 'CPU time'), loc='left')
                ax.grid(axis='y', alpha=.7)
                ax.set_axisbelow(True)
        return fig, axes
    legend = [Line2D([0], [0], color=COLORS[i], linestyle=('-' if o == 'ascending' else '--'),
                     marker=('o' if o == 'ascending' else 's'), label=f'G{i+1} · {o}')
              for i in range(2) for o in ORDERS]
    footer = ('N = vertices + edges. Same selected experimental implementation; three timed calls per process, one excluded warmup.\n'
              'Both orders for each seed; executions share serial machine history. Error bars show observed trial ranges, not confidence intervals.\nHost quietness was not verified.')
    try:
        fig, axes = axes_grid('Does time per input item settle?',
                              'One to four million vertices · fixed graph density · all seeds, orders and clocks')
        for i, clock in enumerate(CLOCKS):
            for j, family in enumerate(FAMILIES):
                ax = axes[i, j]
                for s, seed in enumerate(SEEDS):
                    for order in ORDERS:
                        rows = [timing[family, seed, order, clock, n] for n in SIZES]
                        ys = [float(r['median_ns']) / int(r['N']) for r in rows]
                        errors = [[y - float(r['minimum_ns']) / int(r['N']) for y, r in zip(ys, rows)],
                                  [float(r['maximum_ns']) / int(r['N']) - y for y, r in zip(ys, rows)]]
                        ax.errorbar([1, 2, 4], ys, yerr=errors, color=COLORS[s],
                                    linestyle='-' if order == 'ascending' else '--',
                                    marker='o' if order == 'ascending' else 's', capsize=3, linewidth=1.6, alpha=.9)
                ax.set_xscale('log', base=2)
                ax.set_xticks([1, 2, 4], ['1,048,576', '2,097,152', '4,194,304'])
                ax.tick_params(axis='x', labelsize=8)
                ax.set_xlabel('Vertices')
                ax.set_ylabel('Nanoseconds / N')
        fig.legend(handles=legend, loc='upper left', bbox_to_anchor=(.07, .88), ncol=4, frameon=False)
        fig.text(.075, .045, footer, fontsize=9, linespacing=1.5)
        save(fig, 'time-per-input')

        fig, axes = axes_grid('The cost of each doubling',
                              'Ratio of time per N at the larger and smaller size · 1.00 means proportional growth')
        for i, clock in enumerate(CLOCKS):
            for j, family in enumerate(FAMILIES):
                ax = axes[i, j]
                for s, seed in enumerate(SEEDS):
                    for order in ORDERS:
                        rows = [timing[family, seed, order, clock, n] for n in SIZES]
                        ys = [ratio(a, b, 'median_ns') for a, b in zip(rows, rows[1:])]
                        ax.plot([0, 1], ys, color=COLORS[s], linestyle='-' if order == 'ascending' else '--',
                                marker='o' if order == 'ascending' else 's', linewidth=1.6)
                rows = [timing[family, SEEDS[0], ORDERS[0], clock, n] for n in SIZES]
                theory = [math.log(int(b['N'])) / math.log(int(a['N'])) for a, b in zip(rows, rows[1:])]
                ax.plot([0, 1], theory, color='#68717A', linestyle=':', linewidth=1.4)
                ax.axhline(1, color='#34485B', linewidth=1)
                ax.set_xticks([0, 1], ['1M → 2M', '2M → 4M'])
                ax.set_xlim(-.18, 1.18)
                ax.set_ylabel('Growth in time / N')
                ax.ticklabel_format(axis='y', style='plain', useOffset=False)
        extra = [Line2D([0], [0], color='#34485B', label='Ideal N'),
                 Line2D([0], [0], color='#68717A', linestyle=':', label='Ideal N log N')]
        fig.legend(handles=legend + extra, loc='upper left', bbox_to_anchor=(.07, .88), ncol=6, frameon=False, fontsize=9)
        fig.text(.075, .045, 'Reference curves are algebraic ratios, not fitted models or predicted machine behavior.\n'
                 'All 24 clock/seed/order curves are retained across the two doubling intervals. Host quietness was not verified.', fontsize=9, linespacing=1.5)
        save(fig, 'doubling-growth')

        fig, axes = plt.subplots(2, 3, figsize=(14.8, 10))
        fig.subplots_adjust(left=.15, right=.98, bottom=.13, top=.84, wspace=.62, hspace=.30)
        fig.text(.075, .95, 'Logical work versus elapsed cost', fontsize=21, weight='bold')
        fig.text(.075, .91, 'Four-million / one-million endpoint ratios after normalization by N; one panel per family and seed', fontsize=10.5)
        labels = ['Contraction edge visits', 'Verifier edge visits', 'LCA queries', 'Initialized slots',
                  'Path search steps', 'Path query visits', 'Wall · ascending', 'Wall · descending',
                  'CPU · ascending', 'CPU · descending']
        for s, seed in enumerate(SEEDS):
            for j, family in enumerate(FAMILIES):
                ax = axes[s, j]
                vals = [ratio(work[family, seed, c, SIZES[0]], work[family, seed, c, SIZES[-1]], 'value') for c in COUNTERS]
                vals += [ratio(timing[family, seed, order, clock, SIZES[0]],
                               timing[family, seed, order, clock, SIZES[-1]], 'median_ns') for clock in CLOCKS for order in ORDERS]
                for y, value in enumerate(vals):
                    if value is None:
                        ax.text(1, y, 'undefined: zero baseline', fontsize=7)
                    else:
                        color = '#68717A' if y < 6 else COLORS[s]
                        ax.plot([1, value], [y, y], color=color, linewidth=1)
                        ax.scatter([value], [y], color=color, s=28, zorder=3)
                ax.axvline(1, color='#A6AFB8', linewidth=1)
                ax.axhline(5.5, color='#DCE2E7', linewidth=1)
                ax.set_yticks(range(10), labels, fontsize=8)
                ax.invert_yaxis()
                ax.set_title(NAMES[j] + f' · G{s+1}', loc='left')
                ax.set_xlabel('Normalized endpoint ratio')
                ax.grid(axis='x', alpha=.5)
                ax.set_axisbelow(True)
                ax.ticklabel_format(axis='x', style='plain', useOffset=False)
        fig.text(.075, .035, 'Six mechanism-related counters chosen before results; all 65 counters remain in the exported table.\n'
                 'Counters overlap and are not machine instructions, physical bytes or an asymptotic proof. Work-instrumented clocks are excluded.\nHost quietness was not verified.',
                 fontsize=9, linespacing=1.5)
        save(fig, 'work-versus-time')
        for name in ('cases.csv', 'plain_raw.csv', 'adjacent_growth.csv', 'endpoint_growth.csv', 'work_counters.csv'):
            shutil.copy2(folder / name, output / name)
        for path, digest in bound.items():
            require(sha(Path(path)) == digest, 'input changed during render: ' + path)
        record['validation'] = 'pass'
    except BaseException as error:
        record.update(validation='failed', error=repr(error))
        raise
    finally:
        record['output_sha256'] = {p.name: sha(p) for p in output.iterdir() if p.is_file()}
        (output / 'render.json').write_text(json.dumps(record, indent=2) + '\n')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(args.analysis.is_absolute() and args.output.is_absolute(), 'absolute paths required')
    render(args.analysis, args.output)
