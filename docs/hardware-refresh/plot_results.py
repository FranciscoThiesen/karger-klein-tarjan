#!/usr/bin/env python3
"""Render the frozen current-vector accounting study without fitting a curve."""
from pathlib import Path
import hashlib
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT/'benchmark/results/hardware-refresh-2026-11-09/analysis01/analysis.json'
OUT = HERE/'figures'
BG, INK = '#fbfaf7', '#243846'
FAMILIES = [('leaf_hierarchy4','Hierarchical leaf/core'),
            ('leaf_shuffled4','Shuffled-weight leaf/core'),
            ('random_32','Random, 32 edges/vertex')]
COLORS = {'forward':'#b54d39','reverse':'#395a72'}
SEEDS = (19000013,19000043)


def style(ax):
    ax.set_facecolor(BG)
    ax.spines[['top','right']].set_visible(False)
    ax.grid(alpha=.15)
    ax.axhline(1,color=INK,lw=.8)
    ax.set_xscale('log',base=4)
    ax.set_xticks([16384,65536,262144,1048576],['16K','64K','256K','1M'])
    ax.set_xlabel('Vertices')


def save(fig,name):
    for suffix in ('svg','png'):
        fig.savefig(OUT/(name+'.'+suffix),dpi=180,facecolor=BG)
    plt.close(fig)


def group(data,family,seed,order):
    study = next(s for s in data['campaigns'] if s['order']==order)
    return sorted((c for c in study['cases'] if c['key']['family']==family and
                   c['key']['graph_seed']==seed),key=lambda c:c['key']['n'])


def accounting(data,mobile):
    # Every line is one seed/order. Bands are individual calls normalized by that
    # line's coherent 16K mean, not confidence intervals or baseline-ratio bounds.
    fig,axes=plt.subplots(6 if mobile else 3,1 if mobile else 2,
                         figsize=(5.1,16.0) if mobile else (10.2,9.0))
    axes=list(axes.flat)
    columns=[('instructions_per_item','instructions','Instructions per item'),
             ('cpu_ns_per_item','cpu_ns','CPU time per item')]
    limits=[[],[]]
    for row,(family,title) in enumerate(FAMILIES):
        for column,(metric,raw,label) in enumerate(columns):
            ax=axes[row*2+column]
            endpoints=[]
            for order,color in COLORS.items():
                for seed,linestyle in zip(SEEDS,('-','--')):
                    cases=group(data,family,seed,order)
                    base=cases[0]['modes']['observed']['metrics'][metric]['value']
                    xs=[c['key']['n'] for c in cases]
                    values=[c['modes']['observed']['metrics'][metric]['value']/base for c in cases]
                    endpoints.append(100*(values[-1]-1))
                    lows=[c['modes']['observed']['ranges'][raw]['min']/c['key']['N']/base for c in cases]
                    highs=[c['modes']['observed']['ranges'][raw]['max']/c['key']['N']/base for c in cases]
                    limits[column].extend(lows+highs)
                    ax.fill_between(xs,lows,highs,color=color,alpha=.075)
                    ax.plot(xs,values,color=color,linestyle=linestyle,lw=1.65,
                            marker='o' if seed==SEEDS[0] else 's',markersize=3.4)
            style(ax)
            ax.set_title(title+'\n'+label if mobile else title+' · '+label,
                         loc='left',fontweight='bold',fontsize=10.5,pad=9)
            ax.set_ylabel('Relative to its 16K value')
            ax.text(.035,.84,f'1M: +{min(endpoints):.1f}–{max(endpoints):.1f}%',
                    transform=ax.transAxes,fontsize=10,color=INK)
    # Same vertical scale makes a two-percent instruction change visibly small
    # next to a sixty-percent time change. The supplemental factor plot zooms.
    lo,hi=min(limits[0]+limits[1]+[1]),max(limits[0]+limits[1]+[1])
    span=max(.10,hi-lo)
    for ax in axes:
        ax.set_ylim(lo-.08*span,hi+.08*span)
    handles=[Line2D([],[],color=c,label=o.title()+' campaign') for o,c in COLORS.items()]
    handles += [Line2D([],[],color=INK,linestyle='--',marker='s',markersize=3,label='Second graph seed')]
    fig.suptitle('Count the work. Then price it.',fontweight='bold',
                 fontsize=18 if mobile else 21,y=.988 if mobile else .982)
    fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.5,.968 if mobile else .944),
               ncol=1 if mobile else 3,frameon=False,fontsize=8.5)
    fig.subplots_adjust(top=.90 if mobile else .85,bottom=.07 if mobile else .13,
                        left=.16 if mobile else .09,right=.97,wspace=.30,hspace=.62 if mobile else .55)
    fig.text(.5,.015,'Current vector KKT · m = 32n · item = vertex or edge\n'
             'Lines: six-call coherent means / own 16K mean. Bands: all six calls.\n'
             'Same vertical scale; separate seeds/orders; busy host, no exclusions.',
             ha='center',va='bottom',fontsize=8,color='#53626d')
    save(fig,'hardware-accounting-mobile' if mobile else 'hardware-accounting')


def factors(data):
    metrics=[('instructions_per_item','Instructions / item'),
             ('cycles_per_instruction','Cycles / instruction'),
             ('cycles_per_cpu_ns','Counted cycles / CPU ns'),
             ('cpu_ns_per_item','CPU ns / item')]
    fig,axes=plt.subplots(3,4,figsize=(13,9.2))
    for row,(family,title) in enumerate(FAMILIES):
        for col,(metric,label) in enumerate(metrics):
            ax=axes[row,col]
            for order,color in COLORS.items():
                for seed,linestyle in zip(SEEDS,('-','--')):
                    cases=group(data,family,seed,order)
                    base=cases[0]['modes']['observed']['metrics'][metric]['value']
                    ax.plot([c['key']['n'] for c in cases],
                            [c['modes']['observed']['metrics'][metric]['value']/base for c in cases],
                            color=color,linestyle=linestyle,marker='o',markersize=3,lw=1.5)
            style(ax);ax.set_title(label,loc='left',fontsize=10,fontweight='bold')
            ax.set_ylabel(title+'\nRelative to own 16K' if col==0 else 'Relative to own 16K')
    fig.suptitle('One observation set, four accounting factors',fontsize=20,fontweight='bold',y=.98)
    fig.subplots_adjust(top=.9,bottom=.14,left=.07,right=.98,wspace=.45,hspace=.6)
    fig.text(.5,.025,'CPU/item = (instructions/item) × (cycles/instruction) ÷ (cycles/CPU ns).\n'
             'The identity uses the same six-call sums. Counted cycle rate is not measured physical frequency.\n'
             'Terracotta: forward. Blue: reverse. Dashed: second seed. No curve fit or sample exclusions.',
             ha='center',fontsize=9,color='#53626d')
    save(fig,'hardware-factors')


def controls(data):
    fig,axes=plt.subplots(3,2,figsize=(10.2,9))
    for row,(family,title) in enumerate(FAMILIES):
        for col,(metric,label) in enumerate([('cpu_ns','CPU time'),('wall_ns','Wall time')]):
            ax=axes[row,col]
            for order,color in COLORS.items():
                for seed,linestyle in zip(SEEDS,('-','--')):
                    cases=group(data,family,seed,order)
                    ax.plot([c['key']['n'] for c in cases],
                            [c['observer_ratios'][metric]['value'] for c in cases],
                            color=color,linestyle=linestyle,marker='o',markersize=3,lw=1.5)
            style(ax);ax.set_title(title+' · '+label,loc='left',fontsize=10,fontweight='bold')
            ax.set_ylabel('Observed / plain')
    fig.suptitle('Does observing the solver move its timing?',fontsize=20,fontweight='bold',y=.98)
    fig.subplots_adjust(top=.9,bottom=.13,left=.09,right=.97,wspace=.3,hspace=.55)
    fig.text(.5,.02,'Same native solver, six measured calls per mode; sums, not medians.\n'
             'Terracotta: forward. Blue: reverse. Dashed: second graph seed.\n'
             'Background load and order effects remain; no no-op subtraction.',ha='center',fontsize=9,color='#53626d')
    save(fig,'hardware-observer-control')


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'text.color':INK,
        'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,
        'svg.hashsalt':'kkt-hardware-refresh-2026-11-09'})
    data=json.loads(SOURCE.read_text())
    assert data['status']=='pass'
    accounting(data,False);accounting(data,True);factors(data);controls(data)
    record=dict(source=str(SOURCE.relative_to(ROOT)),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                figures={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.iterdir())
                         if p.suffix in ('.svg','.png')})
    (OUT/'SOURCES.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    main()
