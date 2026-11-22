"""Plot the two measured costs per item, preserving each seed and campaign order."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / 'benchmark/results/hardware-refresh-2026-11-09/analysis01/metrics.csv'
COSTS = {'cpu_ns_per_item': ('#a14c34', 'CPU time'),
         'instructions_per_item': ('#08766f', 'Instructions')}
SIZES = [16384, 65536, 262144, 1048576]
EXAMPLE = ('leaf_hierarchy4', '19000013', 'reverse')


def main():
    curves = defaultdict(dict)
    with DATA.open() as source:
        for row in csv.DictReader(source):
            metric = row['metric']
            if row['mode'] == 'observed' and metric in COSTS:
                key = (metric, (row['family'], row['graph_seed'], row['order']))
                n = int(row['n'])
                assert n not in curves[key]
                curves[key][n] = int(row['numerator']) / int(row['denominator'])
    assert len(curves) == 24
    plt.rcParams.update({'font.family': 'sans-serif', 'svg.fonttype': 'none',
                         'svg.hashsalt': 'kkt-cpu-per-item'})
    fig, ax = plt.subplots(figsize=(4.5, 2.65))
    fig.subplots_adjust(left=.115, right=.725, top=.86, bottom=.22)
    fig.patch.set_facecolor('#f7f7f1')
    ax.set_facecolor('#f7f7f1')
    for (metric, fixture), values in sorted(curves.items(), key=lambda item: item[0][1] == EXAMPLE):
        assert sorted(values) == SIZES
        ys = [100 * (values[n] / values[SIZES[0]] - 1) for n in SIZES]
        color, label = COSTS[metric]
        if fixture == EXAMPLE:
            ax.plot(range(4), ys, lw=2.2, color=color, marker='o', ms=4)
            ax.annotate(label, (3, ys[-1]), xytext=(5, 0), textcoords='offset points',
                        va='center', color=color, fontsize=10.5)
        else:
            ax.plot(range(4), ys, lw=1, alpha=.30, color=color)
    ax.set(ylim=(-3, 67), xlim=(-.03, 3.03), xticks=range(4),
           xticklabels=['16K', '64K', '256K', '1M'], yticks=[0, 20, 40, 60],
           yticklabels=['0%', '20%', '40%', '60%'], xlabel='Vertices (32 edges per vertex)')
    ax.set_title('Increase per input item', loc='left', fontsize=12, color='#263d37')
    ax.tick_params(axis='both', length=0, labelsize=10, pad=4)
    ax.grid(axis='y', color='#ccd4cf', lw=.7)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)
    output = HERE / 'time-and-instructions.svg'
    fig.savefig(output, metadata={'Date': None})
    output.write_text('\n'.join(line.rstrip() for line in output.read_text().splitlines()) + '\n')


if __name__ == '__main__':
    main()
