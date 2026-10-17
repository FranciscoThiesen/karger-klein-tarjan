#!/usr/bin/env python3
"""One three-panel figure from complete independent V6 counter arithmetic."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
import json
from pathlib import Path

ANALYZER_SHA = '85e844084119074000792a703fca0afc796bc0450fc070d750b1f4fbee56d639'
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (1024, 16384, 262144, 1048576)
METRICS = ('instructions_per_N', 'cycles_per_instruction', 'cycles_per_N')
COLORS = ('#0072B2', '#D55E00', '#009E73')
LABELS = ('Hierarchy', 'Shuffled weights', 'Random G(n,m)')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def strict(text):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'duplicate JSON key')
            out[key] = value
        return out
    def invalid(value):
        raise ValueError('nonfinite JSON: ' + value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)


def load(path):
    bound = {}
    def read(p, expected=None):
        p = Path(p).resolve()
        data = p.read_bytes()
        h = digest(data)
        need(expected is None or h == expected, 'hash mismatch: ' + str(p))
        need(str(p) not in bound or bound[str(p)] == h, 'input changed while reading')
        bound[str(p)] = h
        return data
    for name in ('plot.py', 'README.md'):
        read(Path(__file__).resolve().parent/name)
    path = path.resolve()
    info = strict(read(path))
    need(info['schema'] == 'kkt_prefix_rusage_arithmetic_v1' and info['validation'] == 'pass'
         and 'error' not in info and info['table_rows'] == dict(calls=72, cases=24, adjacent=18, endpoints=12)
         and info['warmup_rows'] == 24 and info['measured_rows'] == 48 and info['rows_removed'] == 0,
         'complete arithmetic required')
    sources = [p for p, h in info['input_sha256'].items()
               if Path(p).name == 'analyze.py' and h == ANALYZER_SHA]
    need(len(sources) == 1, 'reviewed independent analyzer binding')
    read(sources[0], ANALYZER_SHA)
    data = read(path.parent/'cases.csv', info['output_sha256']['cases.csv'])
    reader = csv.DictReader(io.StringIO(data.decode()))
    need(reader.fieldnames and len(reader.fieldnames) == len(set(reader.fieldnames)), 'duplicate CSV header')
    cases = list(reader)
    need(len(cases) == 24 and all(None not in row for row in cases), 'case CSV shape')
    values, identities = {}, {}
    for row in cases:
        f, g, n = row['family'], int(row['graph_seed']), int(row['n'])
        key = (f, g, n)
        need(key not in values and f in FAMILIES and g in SEEDS and n in SIZES, 'duplicate/unknown case')
        m, N = int(row['m']), int(row['N'])
        need(m > 0 and N == n+m and row['sampling_seed'] == '3001'
             and row['measured_calls'] == '2' and row['excluded_warmup_calls'] == '1'
             and row['seed_size_order'] == ('ascending' if g == SEEDS[0] else 'descending'), 'case identity/units')
        i, c = int(row['sum_instructions']), int(row['sum_cycles'])
        need(i > 0 and c > 0 and i == int(row['instructions_repeat_1'])+int(row['instructions_repeat_2'])
             and c == int(row['cycles_repeat_1'])+int(row['cycles_repeat_2']), 'two-call raw totals')
        exact = dict(instructions_per_N=Q(i, 2*N), cycles_per_instruction=Q(c, i), cycles_per_N=Q(c, 2*N))
        need(all(Q(row['coherent_'+k+'_exact']) == v for k,v in exact.items()), 'coherent arithmetic differs')
        need(exact['cycles_per_N'] == exact['instructions_per_N']*exact['cycles_per_instruction'], 'factor identity')
        values[key] = exact
        identities[key] = dict(m=m, N=N, input_fingerprint=row['input_fingerprint'],
                               topology_fingerprint=row['topology_fingerprint'])
    need(set(values) == {(f,g,n) for f in FAMILIES for g in SEEDS for n in SIZES}, 'complete six-curve matrix')
    rows = []
    for f in FAMILIES:
        for g in SEEDS:
            for n in SIZES:
                key, base = (f,g,n), values[f,g,16384]
                normalized = {metric: values[key][metric]/base[metric] for metric in METRICS}
                need(normalized['cycles_per_N'] == normalized['instructions_per_N']*
                     normalized['cycles_per_instruction'], 'normalized factor identity')
                for metric in METRICS:
                    v, b, r = values[key][metric], base[metric], normalized[metric]
                    rows.append(dict(family=f, graph_seed=g, seed_size_order='ascending' if g == SEEDS[0] else 'descending',
                                     n=n, **identities[key], metric=metric, baseline_n=16384,
                                     value_exact=str(v), baseline_value_exact=str(b),
                                     normalized_exact=str(r), normalized_decimal=float(r),
                                     measured_calls=2, warmups_excluded=1))
    need(len(rows) == 72, 'all 72 plotted values required')
    return rows, bound, info


def render(rows, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import ScalarFormatter
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10,
                         'svg.fonttype':'none', 'pdf.fonttype':42})
    fig, axes = plt.subplots(1, 3, figsize=(14.4, 7.0), sharey=True)
    fig.subplots_adjust(left=.065, right=.985, bottom=.32, top=.75, wspace=.12)
    fig.text(.065, .95, 'Retired work and cycle cost across input sizes', fontsize=20, weight='bold')
    fig.text(.065, .903, 'Selected experimental KKT · prefix labels · assertions on · Apple M3 Max',
             fontsize=11, color='#444444')
    handles = [Line2D([], [], color=c, lw=2, label=label) for c,label in zip(COLORS,LABELS)]
    handles += [Line2D([], [], color='#444444', lw=1.8, linestyle=style, marker=marker,
                      markersize=5, label=label)
                for style,marker,label in (('-', 'o', 'G1 · ascending sizes'), ('--', 's', 'G2 · descending sizes'))]
    fig.legend(handles=handles, loc='center left', bbox_to_anchor=(.058,.832), ncol=5,
               frameon=False, fontsize=9.5, handlelength=2.4, columnspacing=1.7)
    titles = ('Instructions / N', 'Cycles / instruction', 'Cycles / N')
    all_y = [float(Q(row['normalized_exact'])) for row in rows]
    lo, hi = min(all_y+[1.]), max(all_y+[1.])
    span = max(hi-lo, .2)
    limits = (max(0., lo-.10*span), hi+.12*span)
    for ax, metric, title in zip(axes, METRICS, titles):
        ax.axhline(1, color='#757D86', linewidth=1, linestyle=':', zorder=1)
        for family,color in zip(FAMILIES,COLORS):
            for seed,style,marker in zip(SEEDS,('-', '--'),('o','s')):
                selected = [r for r in rows if r['family'] == family and r['graph_seed'] == seed and r['metric'] == metric]
                need([r['n'] for r in selected] == list(SIZES), 'plot selection loses a point')
                ax.plot(SIZES, [float(Q(r['normalized_exact'])) for r in selected], color=color,
                        linestyle=style, marker=marker, markersize=5, linewidth=1.9,
                        markerfacecolor='white' if seed == SEEDS[1] else color, zorder=3)
        ax.set_title(title, fontsize=13, weight='bold', pad=12)
        ax.set_xscale('log', base=2)
        ax.set_xticks(SIZES, ('1K', '16K', '256K', '1M'))
        ax.set_xlim(SIZES[0]/1.28, SIZES[-1]*1.28)
        ax.set_ylim(*limits)
        ax.set_xlabel('Vertices n', labelpad=9)
        ax.set_axisbelow(True)
        ax.grid(axis='y', color='#DDE2E6', linewidth=.65)
        ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
        for side in ('top','right'):
            ax.spines[side].set_visible(False)
        for side in ('left','bottom'):
            ax.spines[side].set_color('#A8AFB7')
        ax.tick_params(axis='both', length=3, color='#A8AFB7')
    axes[0].set_ylabel('Relative to the same curve at 16K (= 1)', labelpad=10)
    fig.text(.065,.205,'N = n + m. Two measured calls: sum(I)/(2N), sum(C)/sum(I), sum(C)/(2N); warmup excluded.',
             fontsize=9.5, color='#444444')
    fig.text(.065,.163,'All 24 cases and six curves retained. The normalized third panel is the exact product of the first two.',
             fontsize=9.5, color='#444444')
    fig.text(.065,.121,'Host quietness unverified · diagnostic counters include task user/kernel work and boundary overhead; no subtraction.',
             fontsize=9.5, color='#444444')
    fig.text(.065,.079,'G1 = 19000013; G2 = 19000043. Seed and order are confounded. No CI, complexity fit, cache or frequency inference.',
             fontsize=9.5, color='#444444')
    for suffix in ('png','svg','pdf'):
        fig.savefig(output/('retired-work-and-cycle-cost.'+suffix), dpi=220, facecolor='white')
    plt.close(fig)
    return dict(matplotlib_version=matplotlib.__version__, shared_y_limits=limits,
                xscale='base-2 log', yscale='linear, shared across all three panels')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--analysis', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    rows, bound, analysis = load(args.analysis)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='kkt_prefix_rusage_figure_v1', validation='running', input_sha256=bound,
                  upstream_input_sha256=analysis['input_sha256'],
                  upstream_scope='Trace only; native proof graph was checked separately before arithmetic.',
                  cases=24, curves=6, panels=3, plotted_rows=72, rows_removed=0, baseline_n=16384,
                  host_quietness='unverified', classification='diagnostic', warmup_rows_plotted=0,
                  confidence_intervals=False, ranges_plotted=False, native_execution=False)
    try:
        with (output/'plot-data.csv').open('x', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        result.update(render(rows, output))
        for path, expected in bound.items():
            need(digest(Path(path).read_bytes()) == expected, 'input changed during rendering: '+path)
        result['output_sha256'] = {p.name:digest(p.read_bytes()) for p in output.iterdir() if p.is_file()}
        result['validation'] = 'rendered_pending_visual_review'
    except BaseException as error:
        result.update(validation='failed', error=repr(error))
        raise
    finally:
        with (output/'render.json').open('x') as f:
            json.dump(result, f, indent=2)
            f.write('\n')


if __name__ == '__main__':
    main()
