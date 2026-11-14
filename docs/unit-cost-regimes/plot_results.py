#!/usr/bin/env python3
"""Show all predeclared locality controls, without fitting or choosing a range."""
from pathlib import Path
import hashlib
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=ROOT/'benchmark/results/unit-cost-regimes-2026-11-13/analysis01/analysis.json'
OUT=HERE/'figures'
BG,INK='#fbfaf7','#243846'
GROUPS=[('Row-major grid','local_grid','permuted_grid'),
        ('256-vertex dense tiles','tiled_forest256','permuted_tiled_forest256')]
METRICS=[('instructions_per_item','Instructions / item'),
         ('cycles_per_instruction','Cycles / instruction'),('cpu_ns_per_item','CPU time / item')]


def series(data,family,seed,order):
    campaign=next(s for s in data['campaigns'] if s['order']==order)
    return sorted([c for c in campaign['cases'] if c['key']['family']==family and
                   c['key']['graph_seed']==seed],key=lambda c:c['key']['n'])


def call_values(case,metric):
    ranges=case['modes']['observed']['ranges']
    if metric=='cycles_per_instruction':
        return [c/i for c,i in zip(ranges['cycles']['values'],ranges['instructions']['values'])]
    raw='instructions' if metric=='instructions_per_item' else 'cpu_ns'
    return [value/case['key']['N'] for value in ranges[raw]['values']]


def render(data,mobile):
    fig,axes=plt.subplots(6 if mobile else 2,1 if mobile else 3,
                         figsize=(5.1,16.2) if mobile else (12.5,8.1))
    axes=list(axes.flat);limits=[[],[],[]]
    for row,(title,local,permuted) in enumerate(GROUPS):
        for column,(metric,label) in enumerate(METRICS):
            ax=axes[row*3+column]
            for family,color in [(local,'#1d877b'),(permuted,'#b54d39')]:
                for order,linestyle in [('forward','-'),('reverse','--')]:
                    for seed,marker in [(19000013,'o'),(19000043,'s')]:
                        cases=series(data,family,seed,order)
                        baseline=cases[0]['modes']['observed']['metrics'][metric]['value']
                        xs=[c['key']['n'] for c in cases]
                        ys=[c['modes']['observed']['metrics'][metric]['value']/baseline for c in cases]
                        lows=[min(call_values(c,metric))/baseline for c in cases]
                        highs=[max(call_values(c,metric))/baseline for c in cases]
                        limits[column].extend(lows+highs)
                        ax.fill_between(xs,lows,highs,color=color,alpha=.045)
                        ax.plot(xs,ys,color=color,linestyle=linestyle,marker=marker,
                                markersize=3.5,lw=1.4,alpha=.9)
            ax.set_facecolor(BG);ax.spines[['top','right']].set_visible(False)
            ax.grid(alpha=.15);ax.axhline(1,color=INK,lw=.8)
            ax.set_xscale('log',base=4)
            ax.set_xticks([16384,65536,262144,1048576],['16K','64K','256K','1M'])
            ax.set_xlabel('Vertices');ax.set_ylabel('Relative to its 16K value')
            ax.set_title(title+'\n'+label,loc='left',fontweight='bold',fontsize=10.5,pad=10)
    for row in range(2):
        for column in range(3):
            lo,hi=min(limits[column]+[1]),max(limits[column]+[1]);span=max(.08,hi-lo)
            axes[row*3+column].set_ylim(lo-.06*span,hi+.06*span)
    fig.suptitle('Keep the graph. Change the labels.',fontsize=17 if mobile else 22,
                 fontweight='bold',y=.99 if mobile else .98)
    handles=[Line2D([],[],color='#1d877b',label='Local labels'),
             Line2D([],[],color='#b54d39',label='Permuted labels'),
             Line2D([],[],color=INK,linestyle='--',label='Reverse campaign'),
             Line2D([],[],color=INK,marker='s',linestyle='',label='Second graph seed')]
    fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.5,.97 if mobile else .92),
               ncol=2 if mobile else 4,frameon=False,fontsize=8.5)
    fig.subplots_adjust(top=.91 if mobile else .79,bottom=.075 if mobile else .17,
                        left=.16 if mobile else .07,right=.97,wspace=.35,hspace=.65)
    fig.text(.5,.016,'One full KKT call; original selected solver and vector contract.\n'
             'Same weighted edges, IDs and edge order within each label pair.\n'
             'Lines: six-call coherent ratios. Bands: all six calls. No exclusions.\n'
             'Every curve uses its own 16K baseline; columns use different scales.',
             ha='center',fontsize=8,color='#53626d')
    for suffix in ('svg','png'):
        fig.savefig(OUT/('unit-cost-regimes'+('-mobile' if mobile else '')+'.'+suffix),
                    dpi=180,facecolor=BG)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'text.color':INK,
        'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,
        'svg.hashsalt':'kkt-unit-cost-regimes-2026-11-13'})
    data=json.loads(SOURCE.read_text());assert data['status']=='pass'
    render(data,False);render(data,True)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'SOURCES.json').write_text(json.dumps(dict(source=str(SOURCE.relative_to(ROOT)),
        source_sha256=sha(SOURCE),script_sha256=sha(Path(__file__)),
        figures={p.name:sha(p) for p in sorted(OUT.iterdir()) if p.suffix in ('.png','.svg')}),indent=2)+'\n')


if __name__=='__main__':main()
