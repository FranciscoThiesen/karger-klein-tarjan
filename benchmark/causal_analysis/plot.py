"""Render the completed, validated experiments; never run workloads."""
import argparse
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

COLORS = ['#2463a5', '#df7542', '#318577', '#8059a2']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.titleweight': 'bold', 'figure.facecolor': '#fcfbf8',
                     'axes.facecolor': '#fcfbf8', 'savefig.facecolor': '#fcfbf8'})


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def save(fig, out, name):
    fig.savefig(out/(name+'.png'), dpi=180, bbox_inches='tight')
    fig.savefig(out/(name+'.svg'), bbox_inches='tight')
    plt.close(fig)


def memory(source, out):
    data = rows(source/'aggregates.csv')
    assert len(data) == 120
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
    metrics = [('instructions_per_load', 'Retired instructions / target load'),
               ('cycles_per_load', 'Counted cycles / target load'),
               ('cpu_ns_per_load', 'CPU nanoseconds / target load')]
    for ax, (metric, title) in zip(axes, metrics):
        for k, color in zip(['chase1', 'chase8', 'indexed8', 'scan8'], COLORS):
            for seed, style in [(19000013, '-'), (19000043, '--')]:
                r = sorted((x for x in data if x['kernel'] == k and int(x['seed']) == seed),
                           key=lambda x: int(x['bytes']))
                x = [int(v['bytes'])/1024 for v in r]
                y = [float(v[metric]) for v in r]
                ax.plot(x, y, style, color=color, marker='o', ms=3,
                        label=k if seed == 19000013 else None)
                ax.fill_between(x, [float(v[metric+'_min']) for v in r],
                                [float(v[metric+'_max']) for v in r], color=color, alpha=.08)
        ax.set(xscale='log', yscale='log', title=title, xlabel='Target array size')
        ax.set_xticks([4, 128, 1024, 16384, 65536], ['4 KiB', '128 KiB', '1 MiB', '16 MiB', '64 MiB'])
        ax.grid(axis='y', alpha=.18)
        for x in (128, 16384):
            ax.axvline(x, color='#777777', lw=.8, ls=':', zorder=0)
    axes[0].legend(frameon=False, loc='upper left')
    axes[1].text(.03, .98, 'Dotted: reported P-core L1D / shared L2 capacity',
                 transform=axes[1].transAxes, va='top', fontsize=8)
    fig.suptitle('Identical load count. Very different cost.', fontsize=19, x=.06, ha='left')
    fig.text(.06, -.015,
             '16,777,216 target loads per call • two seeds (solid / dashed), four measured calls per seed • bands show observed ranges\n'
             'indexed8 reads an additional equal-sized index array. Different kernels change instructions and dependency width. No cache-hit counters measured.',
             fontsize=9, color='#444444')
    fig.tight_layout(rect=(0, .07, 1, .91))
    save(fig, out, 'memory-cost')


def solver(source, out, name):
    data = rows(source/'cases.csv')
    assert len(data) == 48
    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    families = ['leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random']
    metrics = [('instructions_per_N', 'Instructions / input item'),
               ('cycles_per_instruction', 'Cycles / instruction'),
               ('cycles_per_N', 'Cycles / input item'),
               ('cpu_ns_per_N', 'CPU ns / input item')]
    for ax, (metric, title) in zip(axes.flat, metrics):
        for family, color in zip(families, COLORS):
            for seed, style in [(19000013, '-'), (19000043, '--')]:
                r = sorted((x for x in data if x['policy'] == 'reference' and x['family'] == family
                            and int(x['graph_seed']) == seed), key=lambda x: int(x['n']))
                base = float(next(v for v in r if int(v['n']) == 16384)[metric])
                ax.plot([int(v['n']) for v in r], [float(v[metric])/base for v in r],
                        style, color=color, marker='o', ms=4,
                        label=family.replace('leaf_', '').replace('gnm_', '') if seed == 19000013 else None)
        ax.axhline(1, color='#777777', lw=.8, ls=':')
        ax.set(xscale='log', title=title, xlabel='Vertices', ylabel='Relative to 16K vertices')
        ax.set_xticks([1024, 16384, 262144, 1048576], ['1K', '16K', '256K', '1M'])
        ax.grid(axis='y', alpha=.18)
    axes[0, 0].legend(frameon=False, ncol=3, fontsize=8)
    fig.suptitle('Where KKT’s scaling changes — '+name, fontsize=18, x=.08, ha='left')
    fig.text(.08, .005,
             'Selected prefix implementation; assertions enabled. N = n + m. Two seeds: solid / dashed.\n'
             'Coherent totals of two measured calls; all four sizes retained. A baseline-specific normalization, not a complexity proof.', fontsize=9)
    fig.tight_layout(rect=(0, .06, 1, .94))
    save(fig, out, 'solver-'+name)


def pages(source, out):
    data = rows(source/'aggregates.csv')
    assert len(data) == 16
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, metric, title in zip(axes, ['instructions_per_load', 'cpu_ns_per_load'],
                                 ['Instructions / target load', 'CPU ns / target load']):
        for mode, color in zip(['dense', 'sparse'], COLORS):
            for seed, style in [(19000013, '-'), (19000043, '--')]:
                r = sorted((x for x in data if x['mode'] == mode and int(x['seed']) == seed),
                           key=lambda x: int(x['active_lines']))
                x = [int(v['active_lines'])*128/1024 for v in r]
                ax.plot(x, [float(v[metric]) for v in r], style, color=color, marker='o',
                        label=mode if seed == 19000013 else None)
                ax.fill_between(x, [float(v[metric+'_min']) for v in r],
                                [float(v[metric+'_max']) for v in r], color=color, alpha=.08)
        ax.set(xscale='log', title=title, xlabel='Active cache-line bytes')
        ax.set_xticks([16, 64, 256, 1024], ['16 KiB', '64 KiB', '256 KiB', '1 MiB'])
        ax.grid(axis='y', alpha=.18)
    axes[0].set_ylim(3.9, max(float(v['instructions_per_load_max']) for v in data)*1.02)
    axes[0].legend(frameon=False)
    axes[1].set_yscale('log')
    fig.suptitle('Same active cache lines. More pages. Higher cost.', fontsize=18, x=.07, ha='left')
    fig.text(.07, -.025,
             'Same emitted chase1 function, logical cycle, load count and 128 MiB backing. Two seeds: solid / dashed. Bands: observed four-call ranges.\n'
             'Dense uses 1 / 4 / 16 / 64 pages; sparse uses 128 / 512 / 2,048 / 8,192 pages. This changes placement as well as translation locality.',
             fontsize=9)
    fig.tight_layout(rect=(0, .08, 1, .91))
    save(fig, out, 'page-span')


def contraction(source, out):
    data = rows(source/'aggregates.csv')
    assert len(data) == 36
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.8), sharey=True)
    for ax, family, title in zip(axes,
            ['leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random'],
            ['Hierarchy', 'Shuffled hierarchy', 'Random']):
        for mode, color in zip(['dense', 'padded'], COLORS):
            for seed, style in [(19000013, '-'), (19000043, '--')]:
                r = sorted((x for x in data if x['family'] == family and x['mode'] == mode
                            and int(x['graph_seed']) == seed), key=lambda x: int(x['n']))
                assert len(r) == 3
                x = [int(v['n']) for v in r]
                ax.plot(x, [float(v['cpu_ns_per_edge']) for v in r], style,
                        color=color, marker='o', ms=4,
                        label=mode if seed == 19000013 else None)
                ax.fill_between(x, [float(v['cpu_ns_per_edge_min']) for v in r],
                                [float(v['cpu_ns_per_edge_max']) for v in r], color=color, alpha=.08)
        ax.set(xscale='log', title=title, xlabel='Original vertices')
        ax.set_xticks([16384, 262144, 1048576], ['16K', '256K', '1M'])
        ax.grid(axis='y', alpha=.18)
    axes[0].set_ylabel('CPU nanoseconds / original edge')
    axes[0].legend(frameon=False)
    fig.suptitle('A real KKT pass: same work, different addresses.',
                 fontsize=19, x=.065, ha='left')
    fig.text(.065, -.015,
             'First-contraction degree loop; identical emitted kernel, edge order, component IDs and degree updates. Map spacing: 4 vs 64 bytes.\n'
             'Two seeds: solid / dashed. Four-call observed ranges. Exact ordered quotient and degree-vector checks; setup excluded. Not a full-solver comparison.',
             fontsize=9, color='#444444')
    fig.tight_layout(rect=(0, .07, 1, .91))
    save(fig, out, 'contraction-address')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--memory', type=Path)
    p.add_argument('--solver', type=Path)
    p.add_argument('--pages', type=Path)
    p.add_argument('--contraction', type=Path)
    p.add_argument('--name', default='pass01')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    if a.memory: memory(a.memory, a.output)
    if a.solver: solver(a.solver, a.output, a.name)
    if a.pages: pages(a.pages, a.output)
    if a.contraction: contraction(a.contraction, a.output)


if __name__ == '__main__': main()
