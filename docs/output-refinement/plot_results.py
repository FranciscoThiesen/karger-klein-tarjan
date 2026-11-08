#!/usr/bin/env python3
"""Render retained API, tie-regime and locality evidence, without refitting data."""
from pathlib import Path
import hashlib
import json
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE/'figures'
BG = '#fbfaf7'
INK = '#243846'

def setup():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,
        'text.color':INK,'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK,
        'svg.hashsalt':'kkt-output-refinement-2026-11-07'})

def save(fig, name):
    for suffix in ('png','svg'):
        fig.savefig(OUT/(name+'.'+suffix),dpi=180,facecolor=BG)
    plt.close(fig)

def style(ax):
    ax.set_facecolor(BG)
    ax.spines[['top','right']].set_visible(False)
    ax.grid(alpha=.15)

def output_plot(mobile):
    source = ROOT/'benchmark/results/output-contract-2026-11-07/capture02/analysis.json'
    data = json.loads(source.read_text())
    curves = [('legacy_set/colliding_ids','#b54d39','Legacy set · colliding IDs'),
              ('legacy_set/dense_ids','#395a72','Legacy set · dense IDs'),
              ('vector/colliding_ids','#c58b22','Vector · colliding IDs'),
              ('vector/dense_ids','#1d877b','Vector · dense IDs')]
    fig,axes = plt.subplots(2 if mobile else 1,1 if mobile else 2,
                          figsize=(5,9) if mobile else (10.2,5.3))
    for ax,(order,cases) in zip(axes.flat,data['campaigns'].items()):
        for name,color,label in curves:
            rows=cases[name]['sizes']; xs=[r['edges'] for r in rows]
            ax.fill_between(xs,[min(r['cpu_ns'])/1e3 for r in rows],
                            [max(r['cpu_ns'])/1e3 for r in rows],color=color,alpha=.10)
            ax.plot(xs,[r['median_cpu_ns']/1e3 for r in rows],
                    '--' if name.endswith('dense_ids') else '-',color=color,
                    marker='o' if name.startswith('legacy') else 's',markersize=4,linewidth=1.7)
        ax.set_xscale('log',base=2);ax.set_yscale('log')
        ax.set_xticks([512,2048,8192,32768],['512','2K','8K','32K'])
        ax.set_title(order.title()+' run order',loc='left',fontweight='bold',pad=10)
        ax.set_xlabel('Star edges');ax.set_ylabel('CPU microseconds per complete call')
        ax.set_ylim(1,1e6);style(ax)
    handles=[Line2D([],[],color=c,linestyle='--' if n.endswith('dense_ids') else '-',label=l)
             for n,c,l in curves]
    fig.suptitle('One avoidable quadratic stage',fontsize=17 if mobile else 20,fontweight='bold',y=.975)
    fig.legend(handles=handles,ncol=1 if mobile else 2,loc='upper center',
               bbox_to_anchor=(.5,.945),frameon=False,fontsize=9)
    fig.subplots_adjust(top=.77 if mobile else .71,bottom=.125 if mobile else .20,
                        left=.15 if mobile else .085,right=.97,wspace=.25,hspace=.38)
    note=('Full default solver + result destruction; input construction excluded.\n'
          'Lines: medians of 5 repetitions. Bands: full observed ranges.\n'
          'Different return contracts, explicitly labeled. Stars do not exercise recursion.')
    fig.text(.5,.025,note,ha='center',va='bottom',fontsize=8 if mobile else 8.5,color='#53626d')
    save(fig,'output-contract-mobile' if mobile else 'output-contract')
    return source

def ties_plot(mobile):
    source=ROOT/'benchmark/tied_weight_regime/analysis04/summary.csv'
    with source.open() as stream: rows=list(csv.DictReader(stream))
    curves=[('ties','#b54d39','Raw equal weights (unsupported)'),
            ('distinct','#395a72','Distinct-weight control'),
            ('ranked_ties','#1d877b','Ties ranked once')]
    fig,axes=plt.subplots(2 if mobile else 1,1 if mobile else 2,
                         figsize=(5,8.8) if mobile else (10.2,5.4))
    for ax,config,title in zip(axes.flat,('selected','default'),
                              ('Retained-edge variant','Default deduplicating control')):
        for arm,color,label in curves:
            group=sorted((r for r in rows if r['config']==config and r['arm']==arm),key=lambda r:int(r['n']))
            xs=[int(r['n']) for r in group]
            ax.fill_between(xs,[float(r['kkt_edges_per_m_min']) for r in group],
                            [float(r['kkt_edges_per_m_max']) for r in group],color=color,alpha=.1)
            ax.plot(xs,[float(r['kkt_edges_per_m_median']) for r in group],
                    '--' if arm=='ranked_ties' else '-',color=color,linewidth=1.8,
                    marker='s' if arm=='ranked_ties' else 'o',markersize=4)
        ax.set_xscale('log',base=4);ax.set_xticks([256,1024,4096,16384,65536],['256','1K','4K','16K','64K'])
        ax.set_ylim(0,9);ax.set_xlabel('Vertices');ax.set_ylabel('Recursive edge volume / input edges')
        ax.set_title(title,loc='left',fontweight='bold',fontsize=11,pad=10);style(ax)
    fig.suptitle('When the filter removes nothing',fontsize=17 if mobile else 20,fontweight='bold',y=.975)
    handles=[Line2D([],[],color=c,linestyle='--' if a=='ranked_ties' else '-',label=l) for a,c,l in curves]
    fig.legend(handles=handles,ncol=1 if mobile else 3,loc='upper center',bbox_to_anchor=(.5,.94),frameon=False,fontsize=9)
    fig.subplots_adjust(top=.77 if mobile else .78,bottom=.15 if mobile else .23,
                        left=.14 if mobile else .08,right=.97,wspace=.25,hspace=.40)
    fig.text(.5,.025,'Untimed operation counts: median and full range over 3 seeds.\n'
             'Ranked and distinct curves overlap. Ranking adds 4 linear radix passes\n'
             'plus copying and index/rank writes, excluded from the solver-only counter.',
             ha='center',va='bottom',fontsize=8 if mobile else 8.5,color='#53626d')
    save(fig,'tie-regime-mobile' if mobile else 'tie-regime')
    return source

def locality_plot(mobile):
    sources=[ROOT/f'benchmark/results/output-locality-2026-11-07/selected-{o}01-analysis/analysis.json'
             for o in ('forward','reverse')]
    studies=[json.loads(p.read_text()) for p in sources]
    families=[('leaf_hierarchy4','Hierarchical leaf/core'),('leaf_shuffled4','Shuffled-weight leaf/core'),
              ('random_32','Random, 32 edges/vertex'),('grid2d_random','2D grid'),
              ('hierarchical_path','Hierarchical path'),('star','Star')]
    fig,axes=plt.subplots(6 if mobile else 3,1 if mobile else 2,
                         figsize=(5,16.5) if mobile else (10.2,9))
    for ax,(family,title) in zip(axes.flat,families):
        for study,color in zip(studies,('#b54d39','#395a72')):
            for seed,linestyle in zip((19000013,19000043),('-','--')):
                rows=sorted((r for r in study['cases'] if r['facts']['family']==family and
                             r['facts']['graph_seed']==seed),key=lambda r:r['facts']['n'])
                xs=[r['facts']['n'] for r in rows]
                ax.plot(xs,[r['arms']['degree_packed']['cpu_ratio'] for r in rows],color=color,
                        linestyle=linestyle,marker='o',markersize=3.5,linewidth=1.7)
                ax.plot(xs,[r['arms']['identity_copy']['cpu_ratio'] for r in rows],color='#99958c',
                        linestyle=linestyle,linewidth=.9,alpha=.6)
        ax.axhline(1,color=INK,linewidth=.8)
        ax.axhline(.9,color='#1d877b',linestyle=':',linewidth=.9)
        ax.set_xscale('log',base=2);ax.set_xticks([16384,65536,262144,1048576],['16K','64K','256K','1M'])
        ax.set_ylim(.8,2.3);ax.set_title(title,loc='left',fontweight='bold',pad=8,fontsize=11)
        ax.set_xlabel('Vertices');ax.set_ylabel('Full-policy CPU / original');style(ax)
    handles=[Line2D([],[],color='#b54d39',label='Packing · forward order'),
             Line2D([],[],color='#395a72',label='Packing · reverse order'),
             Line2D([],[],color='#99958c',label='Identity-copy control'),
             Line2D([],[],color=INK,linestyle='--',label='Second graph seed')]
    fig.suptitle('Locality must pay for its preparation',fontsize=15 if mobile else 20,fontweight='bold',y=.98)
    fig.legend(handles=handles,ncol=1 if mobile else 2,loc='upper center',bbox_to_anchor=(.5,.958),frameon=False,fontsize=9)
    fig.subplots_adjust(top=.87 if mobile else .86,bottom=.075 if mobile else .12,
                        left=.15 if mobile else .09,right=.97,wspace=.25,hspace=.55)
    fig.text(.5,.015,'Selected retained-edge solver; all degree counting, copying and relabeling included.\n'
             'Each line is one graph seed; each point is a six-call CPU median ratio.\n'
             'Below 1 is faster. Dotted line marks a 10% gain; no case passes in both orders.',
             ha='center',va='bottom',fontsize=7 if mobile else 8.5,color='#53626d')
    save(fig,'degree-packing-mobile' if mobile else 'degree-packing')
    return sources

def main():
    setup()
    sources=set()
    for mobile in (False,True):
        sources.add(output_plot(mobile))
        sources.add(ties_plot(mobile))
        sources.update(locality_plot(mobile))
        sources.update(map_width_plot(mobile))
    (OUT/'SOURCES.json').write_text(json.dumps({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                                             for p in sorted(sources)},indent=2)+'\n')

def map_width_plot(mobile):
    sources=[ROOT/f'benchmark/results/map-width-2026-11-07/analysis-{o}01/analysis.json'
             for o in ('forward','reverse')]
    studies=[json.loads(p.read_text()) for p in sources]
    assert all(s['status']=='pass' and len(s['cases'])==66 for s in studies)
    families=[('leaf_hierarchy4','Hierarchical leaf/core'),('leaf_shuffled4','Shuffled-weight leaf/core'),
              ('random_32','Random, 32 edges/vertex'),('grid2d_random','2D grid'),
              ('hierarchical_path','Hierarchical path'),('star','Star (no map conversion)')]
    values=[r['arms'][arm]['cpu_ratio'] for s in studies for r in s['cases']
            for arm in ('narrow','wide_refactor')]
    ymin=min(.88,min(values)-.02); ymax=max(1.08,max(values)+.02)
    fig,axes=plt.subplots(6 if mobile else 3,1 if mobile else 2,
                         figsize=(5,16.5) if mobile else (10.2,9))
    for ax,(family,title) in zip(axes.flat,families):
        for study,color in zip(studies,('#b54d39','#395a72')):
            for seed,linestyle in zip((19000013,19000043),('-','--')):
                rows=sorted((r for r in study['cases'] if r['facts']['family']==family and
                             r['facts']['graph_seed']==seed),key=lambda r:r['facts']['n'])
                xs=[r['facts']['n'] for r in rows]
                ax.plot(xs,[r['arms']['wide_refactor']['cpu_ratio'] for r in rows],color='#99958c',
                        linestyle=linestyle,linewidth=.9,alpha=.65)
                ax.plot(xs,[r['arms']['narrow']['cpu_ratio'] for r in rows],color=color,
                        linestyle=linestyle,marker='o',markersize=3.5,linewidth=1.7)
        ax.axhline(1,color=INK,linewidth=.8)
        ax.axhline(.9,color='#1d877b',linestyle=':',linewidth=.9)
        ax.set_xscale('log',base=2)
        ax.set_xticks([16384,32768,65536,262144,1048576],['16K','32K','64K','256K','1M'])
        ax.set_ylim(ymin,ymax);ax.set_title(title,loc='left',fontweight='bold',pad=8,fontsize=11)
        ax.set_xlabel('Vertices');ax.set_ylabel('Full-call CPU / original');style(ax)
    handles=[Line2D([],[],color='#b54d39',label='Narrow policy · forward order'),
             Line2D([],[],color='#395a72',label='Narrow policy · reverse order'),
             Line2D([],[],color='#99958c',label='Forced-wide refactor control'),
             Line2D([],[],color=INK,linestyle='--',label='Second graph seed')]
    fig.suptitle('Charging for a narrower component map',fontsize=14 if mobile else 19,fontweight='bold',y=.98)
    fig.legend(handles=handles,ncol=1 if mobile else 2,loc='upper center',bbox_to_anchor=(.5,.958),frameon=False,fontsize=9)
    fig.subplots_adjust(top=.87 if mobile else .86,bottom=.085 if mobile else .15,
                        left=.15 if mobile else .09,right=.97,wspace=.25,hspace=.55)
    fig.text(.5,.015,'Selected retained-edge solver; allocation, conversion and old-map release included.\n'
             'Each line is one graph seed; each point is a six-call CPU median ratio.\n'
             'Below 1 is faster; dotted 0.9 is the predeclared target. No case passes both orders.\n'
             'Narrowing eligibility uses component count, not input size.',
             ha='center',va='bottom',fontsize=7 if mobile else 8.5,color='#53626d')
    save(fig,'map-width-mobile' if mobile else 'map-width')
    return sources

if __name__=='__main__':main()
