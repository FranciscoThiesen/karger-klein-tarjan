#!/usr/bin/env python3
"""Plot every paired counter case from a completed, validated analysis."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
import json
from pathlib import Path

FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (1024, 16384, 262144, 1048576)
METRICS = ('instructions_per_N', 'cycles_per_instruction', 'cycles_per_N')
COLORS = ('#0072B2', '#D55E00', '#009E73')
LABELS = ('Hierarchy', 'Shuffled weights', 'Random G(n,m)')
ANALYSIS_SHA = '91f948284bac47237a07a239a11a2a16b6da67b9f172ef6d70a2fd867eb5f997'  # Bind only completed strict analysis after independent audit.


def sha(data):
    return hashlib.sha256(data).hexdigest()


def need(value, reason):
    if not value:
        raise ValueError(reason)


def load(path, policy):
    bound = {}

    def read(p, expected=None):
        p = Path(p).resolve()
        data = p.read_bytes()
        digest = sha(data)
        need(expected is None or expected == digest, 'input hash differs: '+str(p))
        need(str(p) not in bound or bound[str(p)] == digest, 'input changed')
        bound[str(p)] = digest
        return data

    read(__file__)
    for p,h in {'/private/tmp/kkt-fused-boruvka-sleep-evidence01/PROVENANCE.json': '60fd228d1ec39a20263c68913f1122de1d4fcf868ea5873007727a2f24c59ece', '/private/tmp/kkt-fused-boruvka-sleep-evidence01/pmset-sleep-events.txt': '462248775ab72848cf04e42590fc0ab2c4fd478ca2162c9d755011f77c81a3ff', '/private/tmp/kkt-fused-boruvka-sleep-evidence01/pmset.stderr': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}.items():read(p,h)
    need(type(ANALYSIS_SHA) is str and len(ANALYSIS_SHA) == 64, 'pending completed analysis binding')
    info = json.loads(read(path, ANALYSIS_SHA))
    need(policy == 'fused', 'fused policy required')
    prefix = 'fused_boruvka'
    need(info['schema'] == 'kkt_'+prefix+'_rusage_arithmetic_v1'
         and info['validation'] == 'pass' and 'error' not in info
         and info['table_rows'] == dict(calls=144, cases=48, pairs=24, adjacent=36, endpoints=24)
         and info['warmup_rows'] == 48 and info['measured_rows'] == 96
         and info['rows_removed'] == info['rows_adjusted'] == 0
         and info['reference_policy'] == 'fresh_composed_prefix031'
         and info['candidate_policy'] == 'fused', 'complete selected-prefix/fused paired analysis required')
    reader = csv.DictReader(io.StringIO(read(path.parent/'cases.csv', info['output_sha256']['cases.csv']).decode()))
    need(len(reader.fieldnames) == len(set(reader.fieldnames)), 'duplicate header')
    cases = list(reader)
    need(len(cases) == 48 and all(None not in r for r in cases), 'complete case CSV required')
    lookup = {}
    for r in cases:
        key = (r['policy'], r['family'], int(r['graph_seed']), int(r['n']))
        need(key not in lookup, 'duplicate case')
        N = int(r['N'])
        need(N == int(r['n'])+int(r['m']) and r['sampling_seed'] == '3001'
             and r['measured_calls'] == '2' and r['excluded_warmup_calls'] == '1', 'normalization or calls')
        I, C = int(r['sum_instructions']), int(r['sum_cycles'])
        need(I > 0 and C > 0 and I == int(r['instructions_repeat_1'])+int(r['instructions_repeat_2'])
             and C == int(r['cycles_repeat_1'])+int(r['cycles_repeat_2']), 'raw totals')
        metrics = dict(instructions_per_N=Q(I, 2*N), cycles_per_instruction=Q(C, I), cycles_per_N=Q(C, 2*N))
        need(all(Q(r['coherent_'+k+'_exact']) == v for k,v in metrics.items()), 'coherent arithmetic differs')
        lookup[key] = (r, metrics)
    need(set(lookup) == {(p,f,g,n) for p in ('reference',policy) for f in FAMILIES
                         for g in SEEDS for n in SIZES}, 'complete matrix required')
    output = []
    for f in FAMILIES:
        for g in SEEDS:
            for n in SIZES:
                a, am = lookup['reference', f, g, n]
                b, bm = lookup[policy, f, g, n]
                need(all(a[k] == b[k] for k in ('N', 'm', 'input_fingerprint', 'topology_fingerprint',
                                               'case_index', 'order', 'seed_size_order')), 'pair identity differs')
                ratios = {k: bm[k]/am[k] for k in METRICS}
                need(ratios['cycles_per_N'] == ratios['instructions_per_N']*ratios['cycles_per_instruction'],
                     'paired product differs')
                for k in METRICS:
                    output.append(dict(policy=policy, reference_policy='fresh_composed_prefix031', family=f, graph_seed=g, n=n, N=a['N'], metric=k,
                                       reference_exact=str(am[k]), candidate_exact=str(bm[k]),
                                       ratio_exact=str(ratios[k]), ratio_decimal=float(ratios[k])))
    return output, bound


def render(rows, out, policy):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10, 'svg.fonttype':'none', 'pdf.fonttype':42})
    fig, axes = plt.subplots(1, 3, figsize=(14.4, 7.0), sharey=True)
    fig.subplots_adjust(left=.065, right=.985, bottom=.32, top=.75, wspace=.12)
    title = 'Fusion capture02 — instruction/cycle diagnostic'
    fig.text(.065,.95,title,fontsize=20,weight='bold')
    fig.text(.065,.903,'Selected experimental KKT · fresh selected-prefix baseline · assertions on · Apple M3 Max',fontsize=11,color='#444444')
    fig.text(.065,.865,'HOST QUIETNESS UNVERIFIED · sparse host snapshots are not continuous monitoring · diagnostic only',fontsize=10,color='#9B3A18')
    handles = [Line2D([],[],color=c,lw=2,label=l) for c,l in zip(COLORS,LABELS)]
    handles += [Line2D([],[],color='#444444',lw=1.8,linestyle=s,marker=m,label=l)
                for s,m,l in (('-','o','G1 · ascending sizes'),('--','s','G2 · descending sizes'))]
    fig.legend(handles=handles,loc='center left',bbox_to_anchor=(.058,.832),ncol=5,frameon=False,
               fontsize=9.5,handlelength=2.4,columnspacing=1.7)
    values = [float(Q(r['ratio_exact'])) for r in rows]+[1.]
    lo, hi = min(values), max(values)
    span = max(hi-lo,.08)
    limits = (max(0.,lo-.1*span),hi+.12*span)
    for ax,metric,label in zip(axes,METRICS,('Instructions / N','Cycles / instruction','Cycles / N')):
        ax.axhline(1,color='#757D86',lw=1,linestyle=':',zorder=1)
        for f,color in zip(FAMILIES,COLORS):
            for g,style,marker in zip(SEEDS,('-','--'),('o','s')):
                selected = [r for r in rows if r['family']==f and r['graph_seed']==g and r['metric']==metric]
                need([r['n'] for r in selected]==list(SIZES),'plot loses a case')
                ax.plot(SIZES,[float(Q(r['ratio_exact'])) for r in selected],color=color,linestyle=style,
                        marker=marker,markersize=5,lw=1.9,markerfacecolor='white' if g==SEEDS[1] else color)
        ax.set_title(label,fontsize=13,weight='bold',pad=12)
        ax.set_xscale('log',base=2)
        ax.set_xticks(SIZES,('1K','16K','256K','1M'))
        ax.set_xlim(SIZES[0]/1.28,SIZES[-1]*1.28)
        ax.set_ylim(*limits)
        ax.set_xlabel('Vertices n',labelpad=9)
        ax.set_axisbelow(True)
        ax.grid(axis='y',color='#DDE2E6',lw=.65)
        for side in ('top','right'): ax.spines[side].set_visible(False)
        for side in ('left','bottom'): ax.spines[side].set_color('#A8AFB7')
    axes[0].set_ylabel('Fused / selected prefix (= 1)',labelpad=10)
    fig.text(.065,.205,'All 24 input pairs retained. N = n + m; coherent totals from two calls per policy, after one warmup.',fontsize=9.5,color='#444444')
    fig.text(.065,.163,'First/third panels: below 1 means fewer instructions/cycles per N. Lower CPI alone is not a win.',fontsize=9.5,color='#444444')
    fig.text(.065,.121,'Runtime evidence REJECTED: confirmed thermal sleep. All raw data retained; no speed or fit claim.',fontsize=9.5,color='#444444')
    fig.text(.065,.079,'Twelve AB and twelve BA pairs. Seed and size order remain confounded; calls in one process are not independent sessions.',fontsize=9.5,color='#444444')
    fig.text(.065,.037,'First quotient omitted; added map loads, assertions and frame costs remain. Four work fields change.',fontsize=9.5,color='#444444')
    for suffix in ('png','svg','pdf'): fig.savefig(out/('paired-counter-cost.'+suffix),dpi=220,facecolor='white')
    plt.close(fig)
    return dict(matplotlib_version=matplotlib.__version__,shared_y_limits=limits)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--analysis',type=Path,required=True)
    p.add_argument('--policy',choices=('fused',),required=True)
    p.add_argument('--output',type=Path,required=True)
    args = p.parse_args()
    rows,bound = load(args.analysis.resolve(),args.policy)
    args.output.mkdir(parents=True,exist_ok=False)
    with (args.output/'plot-data.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    result = render(rows,args.output,args.policy)
    for path,digest in bound.items(): need(sha(Path(path).read_bytes())==digest,'input changed during render')
    result.update(validation='rendered_pending_visual_review',policy=args.policy,cases=24,plotted_values=72,
                  input_sha256=bound,output_sha256={p.name:sha(p.read_bytes()) for p in args.output.iterdir() if p.is_file()},
                  classification='timing-quality rejected: confirmed thermal sleep',host_quietness='unverified',rows_removed=0,
                  reference_policy='fresh_composed_prefix031',comparison_scope='fresh selected031 composed/prefix versus fused retained-parallel rounds; full solver; four work fields change')
    (args.output/'render.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__': main()
