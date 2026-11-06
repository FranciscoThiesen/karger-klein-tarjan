#!/usr/bin/env python3
"""Plot completed hot-set captures and exact output-container work counts."""
from pathlib import Path
import csv
import hashlib
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / 'benchmark/results/contraction-hotset-2026-11-05'
OUT = HERE / 'figures'
SIZES = [2 ** k for k in range(14, 21)]
TICKS = ['16K', '32K', '64K', '128K', '256K', '512K', '1M']
SEEDS = [19000013, 19000043]
COLORS = {'original': '#395a72', 'packed': '#c4662d'}
YLIMITS = {}


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def save(fig, stem):
    for suffix in ('svg', 'png'):
        fig.savefig(OUT / f'{stem}.{suffix}', dpi=180, facecolor='#fbfaf7')
    plt.close(fig)


def panel(ax, data, kernel, title):
    for seed, style in zip(SEEDS, ('-', '--')):
        for mode in ('original', 'packed'):
            selected = sorted((r for r in data if int(r['graph_seed']) == seed
                               and r['kernel'] == kernel and r['mode'] == mode),
                              key=lambda r: int(r['n']))
            assert [int(r['n']) for r in selected] == SIZES
            y = [float(r['cpu_ns_per_edge']) for r in selected]
            lo = [float(r['cpu_ns_per_edge_min']) for r in selected]
            hi = [float(r['cpu_ns_per_edge_max']) for r in selected]
            ax.fill_between(SIZES, lo, hi, color=COLORS[mode], alpha=.09)
            ax.plot(SIZES, y, style, color=COLORS[mode], marker='o',
                    markersize=4, linewidth=1.8, alpha=.95)
    ax.set_xscale('log', base=2)
    ax.set_xticks(SIZES, TICKS)
    ax.set_ylim(0, YLIMITS[kernel])
    ax.set_title(title, loc='left', fontsize=12, fontweight='bold', pad=12)
    ax.set_xlabel('Vertices (32 edges per vertex)')
    ax.set_ylabel('CPU nanoseconds / edge')
    ax.grid(axis='y', alpha=.2)
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_facecolor('#fbfaf7')


def main():
    OUT.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.labelcolor': '#243846', 'text.color': '#243846',
                         'xtick.color': '#40505c', 'ytick.color': '#40505c',
                         'svg.hashsalt': 'kkt-complexity-proof-2026-11-05'})
    sources = {}
    data = {}
    for order in ('forward', 'reverse'):
        path = STUDY / f'analysis-{order}01/aggregates.csv'
        data[order] = rows(path)
        sources[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    for kernel in ('map_only', 'stream'):
        high = max(float(r['cpu_ns_per_edge_max']) for records in data.values()
                   for r in records if r['kernel'] == kernel)
        YLIMITS[kernel] = high * 1.08
    handles = [Line2D([], [], color=COLORS[m], linewidth=2, label=label)
               for m, label in [('original', 'Original labels'), ('packed', 'Hot entries packed')]]
    handles += [Line2D([], [], color='#66727b', linestyle=style, label=f'Seed {seed}')
                for seed, style in zip(SEEDS, ('-', '--'))]
    for mobile in (False, True):
        fig, axes = plt.subplots(4 if mobile else 2, 1 if mobile else 2,
                                 figsize=(5, 12.8) if mobile else (10, 7.7))
        if mobile:
            for index, order in enumerate(('forward', 'reverse')):
                panel(axes[2*index], data[order], 'map_only', f'{order.title()} order · indexed map reads')
                panel(axes[2*index+1], data[order], 'stream', f'{order.title()} order · no-map control')
            fig.subplots_adjust(top=.87, bottom=.09, left=.16, right=.96, hspace=.55)
            fig.suptitle('Move the data, move the bend', fontsize=17, fontweight='bold', y=.975)
            fig.legend(handles=handles, ncol=2, loc='upper center', bbox_to_anchor=(.5,.95), frameon=False, fontsize=9)
        else:
            for column, order in enumerate(('forward', 'reverse')):
                panel(axes[0,column], data[order], 'map_only', f'{order.title()} order · indexed map reads')
                panel(axes[1,column], data[order], 'stream', f'{order.title()} order · no-map control')
            fig.subplots_adjust(top=.82, bottom=.17, left=.09, right=.98, hspace=.52, wspace=.27)
            fig.suptitle('Move the data, move the bend', fontsize=20, fontweight='bold', y=.975)
            fig.legend(handles=handles, ncol=4, loc='upper center', bbox_to_anchor=(.5,.935), frameon=False)
        note = ('Same graph, map allocation and kernel within each pair.\n'
                'Bands span four calls; setup is excluded. Controls use a different y scale.\n'
                'This is a locality diagnostic, not an end-to-end optimization.')
        fig.text(.5, .018, note, ha='center', va='bottom', fontsize=8.5, color='#53626d')
        save(fig, 'hotset-transition-mobile' if mobile else 'hotset-transition')

    witness = ROOT / 'benchmark/complexity_witness/results/hash-collision-attempt02/RESULTS.json'
    records = json.loads(witness.read_text())['records']
    sources[str(witness.relative_to(ROOT))] = hashlib.sha256(witness.read_bytes()).hexdigest()
    selected = [r for r in records if r['configuration'] == 'default' and r['id_layout'] == 'bucket_multiples']
    x = [r['edges'] for r in selected]
    y = [r['unique_insert_node_visits'] for r in selected]
    assert all(v == n*(n-1)//2 for n,v in zip(x,y))
    fig, ax = plt.subplots(figsize=(7,4.8))
    ax.loglog(x,y,'o-',color=COLORS['packed'],label='Public set: bucket-node visits',base=2)
    ax.loglog(x,x,'s-',color=COLORS['original'],label='Contraction: edge visits',base=2)
    ax.set_xticks(x,[f'{n:,}' for n in x]);ax.set_xlabel('Edges in the same star-shaped tree')
    ax.set_ylabel('Counted operations (log scale)');ax.grid(alpha=.18)
    ax.spines[['top','right']].set_visible(False);ax.set_facecolor('#fbfaf7')
    ax.set_title('Linear MST work; quadratic output construction',loc='left',pad=18,fontweight='bold')
    ax.legend(frameon=False,loc='upper left',fontsize=9)
    fig.subplots_adjust(bottom=.23,left=.13,top=.87,right=.97)
    fig.text(.13,.055,'Exact library-loop counts, not timings. Dense-ID twins have zero bucket-node visits.\nBoth builds return the exact MST; only the edge IDs change.',fontsize=9,color='#53626d')
    save(fig,'hash-output-work')
    (OUT/'SOURCES.json').write_text(json.dumps({'sources_sha256':sources,
        'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'scope':'Completed unpooled captures and exact operation counts; no new benchmark runs.'},indent=2)+'\n')


if __name__ == '__main__':
    main()
