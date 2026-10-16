#!/usr/bin/env python3
"""Static scientific figures from completed packed-minimum evidence only."""
import argparse
from collections import defaultdict
import csv
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
GRAPHS = (19000013, 19000043)
LABELS = ('Ordered hierarchy + leaves', 'Shuffled weights + leaves', 'Connected random graph')
COLORS = {'reference': '#5f6672', 'packed': '#007e87'}
SEED_COLORS = ('#007e87', '#b35d23')
CLOCKS = ('wall_ns', 'cpu_ns')


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path, bound, expected=None):
    path = Path(path).resolve()
    digest = sha(path)
    require(expected is None or digest == expected, 'artifact hash mismatch: ' + str(path))
    require(str(path) not in bound or bound[str(path)] == digest, 'conflicting input binding')
    value = path.read_text()
    require(sha(path) == digest, 'artifact changed while reading')
    bound[str(path)] = digest
    return value


def parse(value):
    def pairs(items):
        result = {}
        for key, item in items:
            require(key not in result, 'duplicate JSON field')
            result[key] = item
        return result
    return json.loads(value, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def table(path, bound, expected):
    return list(csv.DictReader(io.StringIO(read(path, bound, expected))))


def load_native(folder, bound):
    info = parse(read(folder / 'analysis.json', bound))
    require(info['schema'] == 'kkt_packed_analysis_v1' and info['validation'] == 'pass', 'incomplete native analysis')
    require(info['rows_removed'] == info['rows_adjusted'] == 0 and info['native_execution'] is False, 'adjusted analysis')
    capture = parse(read(info['capture'], bound, info['input_sha256'][info['capture']]))
    require(capture['validation'] == 'pass', 'incomplete native capture')
    rows = parse(read(folder / 'all_raw_rows.json', bound, info['output_sha256']['all_raw_rows.json']))
    spec = importlib.util.spec_from_file_location('packed_plot_arithmetic', HERE / 'analyze.py')
    arithmetic = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(arithmetic)
    read(HERE / 'analyze.py', bound, info['input_sha256'][str(HERE / 'analyze.py')])
    canonical = arithmetic.timing(rows, capture['declaration'])
    for name, values in canonical.items():
        stored = table(folder / (name + '.csv'), bound, info['output_sha256'][name + '.csv'])
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(values[0]))
        writer.writeheader()
        writer.writerows(values)
        require(stored == list(csv.DictReader(io.StringIO(stream.getvalue()))), 'plot CSV disagrees with raw arithmetic')
    return canonical['times'], canonical['cases']


def load_phase(folder, bound):
    info = parse(read(folder / 'analysis.json', bound))
    require(info['schema'] == 'kkt_packed_analysis_v1' and info['validation'] == 'pass', 'incomplete phase analysis')
    name = 'minimum_scan_per_edge.csv'
    require(name in info['output_sha256'], 'phase analysis needs matched --work capture')
    return table(folder / name, bound, info['output_sha256'][name])


def google_tables(path, bound):
    spec = importlib.util.spec_from_file_location('packed_google_plot_validator', HERE / 'google.py')
    google = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(google)
    info, rows, proof = google.load(path)
    for name, digest in proof.items():
        require(name not in bound or bound[name] == digest, 'conflicting Google proof')
        bound[name] = digest
    times, cases, library, choices = [], [], [], []
    native = defaultdict(dict)
    for row in rows:
        if row['phase'] == 'timed':
            k = (row['family'], row['n'], row['graph_seed'], row['sampling_seed'], row['size_order'])
            native[k].setdefault(row['policy'], {})[(row['invocation'], row['iteration'])] = row
    for (family, n, graph, seed, order), policies in native.items():
        require(set(policies) == {'reference', 'packed'}, 'missing Google policy')
        require(set(policies['reference']) == set(policies['packed']) and len(policies['reference']) == 6, 'missing Google calls')
        example = next(iter(policies['reference'].values()))
        common = dict(family=family, n=n, m=example['m'], N=example['N'], graph_seed=graph,
                      sampling_seed=seed, size_order=order)
        for clock, raw_clock in (('wall_ns', 'elapsed_ns'), ('cpu_ns', 'process_cpu_elapsed_ns')):
            medians = {}
            for policy, calls in policies.items():
                values = [r[raw_clock] for r in calls.values()]
                medians[policy] = statistics.median(values)
                times.append(dict(common, policy=policy, clock=clock, minimum_ns=min(values),
                                  median_ns=medians[policy], maximum_ns=max(values)))
            ratios = [policies['packed'][k][raw_clock] / policies['reference'][k][raw_clock]
                      for k in sorted(policies['reference'])]
            cases.append(dict(common, clock=clock, numerator_policy='packed', denominator_policy='reference',
                              minimum=min(ratios), maximum=max(ratios), median_paired_ratio=statistics.median(ratios),
                              ratio_of_separate_medians=medians['packed'] / medians['reference']))
    for curve in info['captures']:
        identity = dict(curve['spec'], policy=curve['policy'])
        big, rms = curve['library_big_o'], curve['library_rms']
        choices.append(dict(identity, selected_model=big['big_o'], cpu_coefficient_ns=big['cpu_coefficient'],
                            manual_coefficient_ns=big['real_coefficient'], cpu_normalized_rms=rms['rms']))
        path = Path(curve['benchmark_json'])
        doc = parse(read(path, bound, proof[str(path)]))
        by = defaultdict(list)
        for report in doc['benchmarks']:
            if report['run_type'] == 'iteration':
                require(report['time_unit'] == 'ms', 'unexpected library observation unit')
                by[int(report['vertices'])].append(report)
        require(len(by) == 11 and all(len(v) == 3 for v in by.values()), 'incomplete library points')
        for n, reports in by.items():
            m = int(reports[0]['edges'])
            for clock, field, coefficient in (('wall_ns', 'real_time', 'real_coefficient'),
                                               ('cpu_ns', 'cpu_time', 'cpu_coefficient')):
                values = [r[field] * 1e6 for r in reports]
                library.append(dict(identity, n=n, m=m, N=n + m, clock=clock, minimum_ns=min(values),
                                    median_ns=statistics.median(values), maximum_ns=max(values),
                                    selected_model=big['big_o'], coefficient_ns=big[coefficient]))
    return times, cases, library, choices


def write_csv(path, rows):
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def render(native, phase, google, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.titlesize': 12,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'figure.facecolor': '#fcfbf8', 'axes.facecolor': '#fcfbf8',
                         'savefig.facecolor': '#fcfbf8', 'text.color': '#24303a',
                         'axes.labelcolor': '#24303a', 'svg.hashsalt': 'kkt-packed-minimum'})
    def save(fig, name):
        for suffix in ('png', 'svg'):
            fig.savefig(output / (name + '.' + suffix), dpi=180)
        plt.close(fig)
    def xaxis(ax, sizes):
        ax.set_xscale('log', base=2)
        ticks = [n for n in (1024,4096,16384,65536,262144,1048576) if min(sizes) <= n <= max(sizes)]
        labels = {1024:'1K',4096:'4K',16384:'16K',65536:'64K',262144:'256K',1048576:'1M'}
        ax.set_xticks(ticks, [labels[n] for n in ticks])
        ax.set_xlim(min(sizes) / 1.12, max(sizes) * 1.12)
        ax.set_xlabel('Vertices n')
        ax.grid(alpha=.16, linewidth=.7)
    def layout(title, subtitle):
        fig, axes = plt.subplots(2, 3, figsize=(14, 8.5))
        fig.suptitle(title, fontsize=19, x=.07, y=.955, ha='left', va='top', weight='semibold')
        fig.text(.07, .901, subtitle, fontsize=10, color='#58636b', va='top')
        fig.subplots_adjust(left=.07, right=.98, top=.815, bottom=.195, hspace=.43, wspace=.27)
        return fig, axes
    handles = [Line2D([0],[0], color=COLORS[p], lw=2.1, marker='o', label=p.capitalize()) for p in ('reference','packed')]
    handles += [Line2D([0],[0], color='#24303a', ls=s, lw=1.5, label='Graph seed '+str(g))
                for g,s in zip(GRAPHS, ('-', '--'))]
    def time_figure(times, prefix, library=False):
        for order in sorted({r.get('size_order', '') for r in times}):
            selected = [r for r in times if r.get('size_order', '') == order]
            order_label = order.capitalize() + ' size order' if order else 'Screen: G1 ascending, G2 descending'
            fig, axes = layout('Does the cost per input stay flat?',
                               ('Actual Google observations · ' if library else 'Native solver observations · ') + order_label)
            for ci, clock in enumerate(CLOCKS):
                for fi, family in enumerate(FAMILIES):
                    ax = axes[ci, fi]
                    for graph, style in zip(GRAPHS, ('-', '--')):
                        for policy in ('reference', 'packed'):
                            rows = sorted((r for r in selected if r['family'] == family and r['clock'] == clock
                                           and int(r['graph_seed']) == graph and r['policy'] == policy), key=lambda r:int(r['n']))
                            require(rows, 'missing plot curve')
                            x = [int(r['n']) for r in rows]
                            y = [float(r['median_ns']) / int(r['N']) for r in rows]
                            ax.plot(x,y,color=COLORS[policy],ls=style,marker='o',ms=3.4,lw=1.8,zorder=3)
                            ax.fill_between(x,[float(r['minimum_ns'])/int(r['N']) for r in rows],
                                            [float(r['maximum_ns'])/int(r['N']) for r in rows],color=COLORS[policy],alpha=.10)
                            if library:
                                def basis(N,model):
                                    return {'(1)':lambda:1, 'lgN':lambda:math.log2(N), 'N':lambda:N,
                                            'NlgN':lambda:N*math.log2(N), 'N^2':lambda:N*N, 'N^3':lambda:N*N*N}[model]()
                                predicted = [float(r['coefficient_ns'])*basis(int(r['N']),r['selected_model'])/int(r['N']) for r in rows]
                                ax.plot(x,predicted,color=COLORS[policy],ls=':',lw=1.2,alpha=.75)
                    ax.set_title(LABELS[fi] if ci == 0 else '', loc='left')
                    clock_label = ('Library manual' if ci==0 else 'Library process CPU') if library else ('Elapsed' if ci==0 else 'Process CPU')
                    ax.set_ylabel(clock_label+' ns / (n + m)')
                    xaxis(ax,x)
                    ax.set_ylim(bottom=0)
            fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.099),ncol=4,frameon=False)
            note = ('Points: medians of 3 callback means; shading: their full range. Dotted curves: actual library-selected fits.\n'
                    'CPU chooses the model; manual uses the same choice. All 24 model labels and coefficients accompany the figure.' if library else
                    'Points: separate timing medians; shading: every retained timed call’s min–max range. No observations removed.\n'
                    'A horizontal time/N curve would mean a constant measured rate. Rising time/N alone is not an asymptotic proof.')
            fig.text(.5,.035,note,ha='center',va='bottom',fontsize=9.4,linespacing=1.5)
            save(fig,prefix+'-time-per-N-'+(order or 'screen'))
    def ratio_figure(cases,prefix):
        for order in sorted({r.get('size_order','') for r in cases}):
            selected = [r for r in cases if r.get('size_order','') == order and
                        r['numerator_policy']=='packed' and r['denominator_policy']=='reference']
            fig,axes=layout('Where does packed minimum help?',
                            'Packed / reference · below 1 is faster · '+(order.capitalize()+' size order' if order else 'all screen inputs'))
            for ci,clock in enumerate(CLOCKS):
                for fi,family in enumerate(FAMILIES):
                    ax=axes[ci,fi]
                    for graph,color in zip(GRAPHS,SEED_COLORS):
                        rows=sorted((r for r in selected if r['family']==family and r['clock']==clock and int(r['graph_seed'])==graph),key=lambda r:int(r['n']))
                        require(rows,'missing ratio curve')
                        x=[int(r['n']) for r in rows]
                        y=[float(r['ratio_of_separate_medians']) for r in rows]
                        ax.plot(x,y,color=color,marker='o',ms=4,lw=1.8,zorder=3)
                        ax.scatter(x,[float(r['median_paired_ratio']) for r in rows],color=color,marker='x',s=26,zorder=4)
                        ax.fill_between(x,[float(r['minimum']) for r in rows],[float(r['maximum']) for r in rows],color=color,alpha=.10)
                    ax.axhline(1,color='#4e535a',lw=1,ls='--',zorder=2)
                    lo,hi=ax.get_ylim()
                    ax.set_ylim(min(lo,.98),max(hi,1.02))
                    ax.set_title(LABELS[fi] if ci==0 else '',loc='left')
                    ax.set_ylabel(('Elapsed' if ci==0 else 'Process CPU')+' ratio')
                    xaxis(ax,x)
            legend=[Line2D([0],[0],color=c,lw=2,label='Graph seed '+str(g)) for g,c in zip(GRAPHS,SEED_COLORS)]
            legend += [Line2D([0],[0],color='#24303a',marker='o',ls='',label='Ratio of separate medians'),
                       Line2D([0],[0],color='#24303a',marker='x',ls='',label='Median of paired ratios')]
            fig.legend(handles=legend,loc='lower center',bbox_to_anchor=(.5,.099),ncol=4,frameon=False)
            fig.text(.5,.035,'Shading spans every same-label repetition ratio; both median definitions are displayed separately.\n'
                     'Policies ran in different processes. All sizes, losses and graph seeds remain visible; no values are clipped.',
                     ha='center',va='bottom',fontsize=9.4,linespacing=1.5)
            save(fig,prefix+'-ratios-'+(order or 'screen'))
    if native:
        time_figure(native[0],'native')
        ratio_figure(native[1],'native')
    if google:
        time_figure(google[0],'google-native')
        ratio_figure(google[1],'google-native')
        time_figure(google[2],'google-library',library=True)
    if phase:
        fig,axes=plt.subplots(1,3,figsize=(14,5.4))
        fig.suptitle('The targeted scan: time per edge visited',x=.07,y=.96,ha='left',fontsize=19,weight='semibold')
        for ax,family,label in zip(axes,FAMILIES,LABELS):
            for graph,style in zip(GRAPHS,('-','--')):
                for policy in ('reference','packed'):
                    rows=sorted((r for r in phase if r['family']==family and int(r['graph_seed'])==graph and r['policy']==policy),key=lambda r:int(r['n']))
                    require(rows,'missing phase curve')
                    x=[int(r['n']) for r in rows]
                    ax.plot(x,[float(r['median_ns_per_edge']) for r in rows],color=COLORS[policy],ls=style,marker='o',ms=4,lw=1.8)
                    ax.fill_between(x,[float(r['minimum_ns_per_edge']) for r in rows],[float(r['maximum_ns_per_edge']) for r in rows],color=COLORS[policy],alpha=.10)
            ax.set_title(label,loc='left')
            ax.set_ylabel('Minimum scan: elapsed ns / edge')
            xaxis(ax,x)
            ax.set_ylim(bottom=0)
        fig.subplots_adjust(left=.07,right=.98,top=.79,bottom=.32,wspace=.27)
        fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.16),ncol=4,frameon=False)
        fig.text(.5,.055,'Matched work counters give the actual minimum-loop iterations (contraction_edges).\n'
                 'Diagnostic phase clocks; medians + complete three-call ranges. These are not a CPU profile or measured cache misses.',
                 ha='center',fontsize=9.4,linespacing=1.5)
        save(fig,'minimum-scan-per-edge')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,help='Completed analyze.py timing output directory')
    parser.add_argument('--phase',type=Path,help='Completed analyze.py phase output with --work')
    parser.add_argument('--google',type=Path,help='Completed actual Google capture.json')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    require(args.native or args.phase or args.google,'provide completed evidence')
    bound={str(Path(__file__).resolve()):sha(__file__)}
    native=load_native(args.native.resolve(),bound) if args.native else None
    phase=load_phase(args.phase.resolve(),bound) if args.phase else None
    google=google_tables(args.google.resolve(),bound) if args.google else None
    output=args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='kkt_packed_figures_v1',validation='running',input_sha256=bound,
                rows_removed=0,rows_adjusted=0,native_execution=False,visual_review='pending')
    try:
        if native:
            write_csv(output/'native-time-points.csv',native[0]);write_csv(output/'native-ratio-points.csv',native[1])
        if phase:write_csv(output/'minimum-scan-points.csv',phase)
        if google:
            for name,rows in zip(('google-native-time-points','google-native-ratio-points','google-library-points','actual-google-fit-choices'),google):
                write_csv(output/(name+'.csv'),rows)
        render(native,phase,google,output)
        for path,digest in bound.items():require(sha(path)==digest,'final input drift')
        result['validation']='pass'
    except BaseException as error:
        result.update(validation='failed',error=repr(error));raise
    finally:
        result['output_sha256']={p.name:sha(p) for p in output.iterdir() if p.is_file()}
        (output/'figures.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':main()
