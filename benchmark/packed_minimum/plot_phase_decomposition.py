#!/usr/bin/env python3
"""Render the completed descriptive phase decomposition after timing ends.

Only small, hashed CSV inputs are read. Matplotlib is imported inside render;
there are no experiment-runner imports, native launches, fits or bootstrap.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import platform

FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
GRAPHS = (19000013, 19000043)
POLICIES = ('packed', 'reference')
PHASES = ('minimum_scan', 'contraction', 'query_gather', 'mark_scatter')
IDENTITY = ('family', 'graph_seed', 'sampling_seed', 'policy', 'first_n', 'last_n',
            'first_m', 'last_m', 'first_N', 'last_N', 'first_input_fingerprint',
            'last_input_fingerprint', 'first_topology_fingerprint', 'last_topology_fingerprint')
TERMS = ('four_phase_work_ns_per_N', 'four_phase_rate_ns_per_N', 'remaining_ns_per_N')
COLORS = ('#56B4E9', '#D55E00', '#9B9B9B')
LABELS = ('Four-phase event-volume term', 'Four-phase rate term', 'All other phases')
LIMITATION = (
    'Exact symmetric descriptive identity, not causal attribution or a complexity proof. '
    'Rates include changing operation mix and uncounted work. Contraction edges are only '
    'a scale for the mixed contraction phase. All plotted times are instrumented elapsed '
    'means, not native CPU or uninstrumented timing. No confidence interval is inferred.'
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fraction(row, field):
    exact = Fraction(row[field+'_exact'])
    require(str(exact) == row[field+'_exact'] and math.isfinite(float(row[field]))
            and math.isclose(float(row[field]), float(exact), rel_tol=2e-15, abs_tol=1e-12),
            'decimal/exact plot value mismatch: '+field)
    return exact


def key(row):
    for name in IDENTITY:
        require(name in row, 'missing plot input identity')
        if name not in ('family', 'policy'):
            require(row[name].isascii() and row[name].isdigit(), 'noninteger plot input identity')
    n0, n1 = int(row['first_n']), int(row['last_n'])
    require(row['family'] in FAMILIES and row['policy'] in POLICIES
            and int(row['graph_seed']) in GRAPHS and int(row['sampling_seed']) == 3001
            and n0 in (1024, 16384) and n1 == 1048576, 'undeclared plot input')
    density = 16 if row['family'] == 'gnm_random' else 32
    require(int(row['first_m']) == density*n0 and int(row['last_m']) == density*n1
            and int(row['first_N']) == n0+int(row['first_m'])
            and int(row['last_N']) == n1+int(row['last_m']), 'plot dimensions mismatch')
    return row['family'], int(row['graph_seed']), row['policy'], n0


def load(folder):
    folder = folder.resolve(); metadata_path = folder/'analysis.json'
    metadata = json.loads(metadata_path.read_text())
    require(metadata['schema'] == 'kkt_packed_phase_growth_decomposition_v1'
            and metadata['validation'] == 'pass' and 'error' not in metadata,
            'incomplete phase decomposition')
    bound = {str(metadata_path):sha(metadata_path), str(Path(__file__).resolve()):sha(Path(__file__))}
    tables = {}
    for name in ('totals', 'decomposition'):
        path = folder/(name+'.csv'); digest = sha(path)
        require(metadata['output_sha256'][path.name] == digest, 'changed phase plot input: '+name)
        bound[str(path)] = digest
        with path.open(newline='') as stream: tables[name] = list(csv.DictReader(stream))
    expected = {(f,g,p,n) for f in FAMILIES for g in GRAPHS for p in POLICIES for n in (1024,16384)}
    totals = {}
    for row in tables['totals']:
        ident = key(row)
        require(ident not in totals, 'duplicate plot total')
        delta = fraction(row, 'total_delta_ns_per_N')
        require(delta == fraction(row, 'last_total_ns_per_N')-fraction(row, 'first_total_ns_per_N')
                == sum((fraction(row, name) for name in TERMS), Fraction(0)),
                'plot total additivity failed')
        totals[ident] = row
    require(set(totals) == expected, 'incomplete plot totals matrix')
    pieces = {}
    for row in tables['decomposition']:
        ident = key(row); phase = row['phase']
        require(ident in totals and phase in PHASES and (ident,phase) not in pieces,
                'duplicate/undeclared four-phase plot component')
        require(all(row[name] == totals[ident][name] for name in IDENTITY), 'plot fingerprint join mismatch')
        work, rate = fraction(row, 'work_change_ns_per_N'), fraction(row, 'rate_change_ns_per_N')
        require(work+rate == fraction(row, 'delta_ns_per_N')
                == fraction(row, 'last_mean_ns_per_N')-fraction(row, 'first_mean_ns_per_N'),
                'four-phase plot component additivity failed')
        pieces[(ident,phase)] = work,rate
    require(set(pieces) == {(ident,phase) for ident in expected for phase in PHASES},
            'incomplete four-phase plot matrix')
    for ident,row in totals.items():
        for index,name in enumerate(TERMS[:2]):
            require(sum((pieces[(ident,p)][index] for p in PHASES),Fraction(0)) == fraction(row,name),
                    'four-phase plot aggregate differs from individual components')
    plotted = []
    for policy in POLICIES:
        for family in FAMILIES:
            for graph in GRAPHS:
                row = dict(totals[(family,graph,policy,16384)])
                delta = fraction(row,'total_delta_ns_per_N')
                row['plot_label'] = {'leaf_hierarchy4':'Hierarchy','leaf_shuffled4':'Shuffled','gnm_random':'Random'}[family]+' / G'+str(GRAPHS.index(graph)+1)
                row['timed_calls_per_endpoint'] = 3
                for name in TERMS:
                    row[name+'_signed_share_exact'] = str(fraction(row,name)/delta) if delta else 'undefined'
                plotted.append(row)
    return plotted,bound


def render(rows, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10, 'axes.titlesize':13,
                         'axes.labelsize':11, 'svg.fonttype':'none', 'svg.hashsalt':'packed-phase-decomposition-v1'})
    fig,axes = plt.subplots(1,2,figsize=(14,7.6),sharey=True)
    fig.subplots_adjust(left=.07,right=.985,bottom=.29,top=.76,wspace=.10)
    positives = [sum(max(float(fraction(row,t)),0) for t in TERMS) for row in rows]
    negatives = [sum(min(float(fraction(row,t)),0) for t in TERMS) for row in rows]
    low, high = min(0,min(negatives)), max(0,max(positives))
    span = high-low or 1
    positions = (0,.85,2.15,3,4.3,5.15)
    for axis,policy in zip(axes,POLICIES):
        selected = [row for row in rows if row['policy'] == policy]
        for x,row in zip(positions,selected):
            positive = negative = 0.
            for term,color in zip(TERMS,COLORS):
                value = float(fraction(row,term))
                baseline = positive if value >= 0 else negative
                axis.bar(x,value,bottom=baseline,width=.62,color=color,edgecolor='white',linewidth=.5,zorder=3)
                if value >= 0: positive += value
                else: negative += value
            total = float(fraction(row,'total_delta_ns_per_N'))
            axis.plot(x,total,marker='D',markersize=5,color='#202124',markerfacecolor='white',zorder=5)
            axis.annotate(f'{total:.1f}',(x,total),xytext=(0,8),textcoords='offset points',
                          ha='center',va='bottom',fontsize=9,color='#202124',zorder=6,
                          bbox=dict(facecolor='white',edgecolor='none',alpha=.9,pad=1))
        axis.set_title('KKT with packed minima' if policy == 'packed' else 'KKT reference',loc='left',pad=15,fontweight='bold')
        axis.set_xticks(positions,[row['plot_label'].replace(' / ','\n') for row in selected])
        axis.set_ylim(low-.08*span,high+.18*span)
        axis.set_xlim(-.55,5.70)
        axis.axhline(0,color='#4A4A4A',linewidth=.9,zorder=4)
        axis.grid(axis='y',color='#E6E6E6',linewidth=.7,zorder=0)
        axis.set_axisbelow(True)
        axis.tick_params(axis='both',length=0,pad=7)
        for side in ('top','right','bottom'): axis.spines[side].set_visible(False)
        axis.spines['left'].set_color('#B0B0B0')
    axes[0].set_ylabel('Change in mean elapsed time / (n + m)  [ns]')
    fig.text(.07,.955,'Growth in mean time per graph element',fontsize=21,fontweight='bold',ha='left')
    fig.text(.07,.91,'16,384 → 1,048,576 vertices  ·  N = n + m  ·  3 instrumented solver calls per endpoint',fontsize=11,color='#4A4A4A')
    handles = [Patch(facecolor=c,label=label) for c,label in zip(COLORS,LABELS)]
    handles.append(Line2D([0],[0],color='#202124',marker='D',markerfacecolor='white',linestyle='none',label='Net change'))
    fig.legend(handles=handles,loc='upper left',bbox_to_anchor=(.065,.87),ncol=4,frameon=False,fontsize=10,columnspacing=1.8)
    notes = (
        'Exact symmetric split: Δ(wr) = Δw × (r₀ + r₁)/2 + Δr × (w₀ + w₁)/2. Signed terms are not clipped.',
        'Four phases: minimum scan + other contraction (contraction edges); query gather + mark scatter (verifier queries).',
        'w = events/N; r = phase ns/event. Rates include operation mix and uncounted work; mixed contraction uses edges only as a scale.',
        'All other phases include the timer residual. Descriptive measurements, without causal attribution or an asymptotic conclusion.',
        'G1 = 19000013; G2 = 19000043; sampling seed = 3001. Diamonds and labels show the net change, in ns/N.'
    )
    for index,note in enumerate(notes): fig.text(.07,.205-index*.032,note,fontsize=8.5,color='#4A4A4A',ha='left')
    for suffix in ('png','svg'):
        metadata = {'Title':'Descriptive growth in instrumented KKT time per graph element'}
        if suffix == 'svg': metadata['Date'] = None
        fig.savefig(output/('phase-decomposition.'+suffix),dpi=180,bbox_inches='tight',facecolor='white',metadata=metadata)
    plt.close(fig)
    return matplotlib.__version__


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    rows,bound=load(args.input)
    args.output.mkdir(parents=True,exist_ok=False)
    with (args.output/'plot-values.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    version=render(rows,args.output)
    manifest=dict(schema='kkt_packed_phase_decomposition_plot_v1',validation='rendered',
                  visual_review='Not performed by renderer; inspect both panels before publication.',
                  input_sha256=bound,output_sha256={name:sha(args.output/name) for name in
                  ('plot-values.csv','phase-decomposition.png','phase-decomposition.svg')},
                  matplotlib=version,python=platform.python_version(),policies=list(POLICIES),
                  plotted_curves=12,first_n=16384,last_n=1048576,normalization='N=n+m',
                  selected_inputs='Hashed totals/decomposition CSV and exact joins; no full native-artifact recheck.',
                  limitation=LIMITATION)
    (args.output/'plot.json').write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n')
    print('Rendered two policies × six curves; inspect PNG/SVG before publication.')


if __name__ == '__main__':
    main()
