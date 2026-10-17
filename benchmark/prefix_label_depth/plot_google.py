#!/usr/bin/env python3
"""Complete finite-range prefix Google figures, with strict reload and independent arithmetic."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
LABELS=('Ordered hierarchy','Shuffled hierarchy','Random graph')
GRAPHS=(19000013,19000043)
ORDERS=('ascending','descending')
POLICIES=('reference','prefix')
CLOCKS=('wall_ns','cpu_ns')
SIZES=tuple(1<<b for b in range(10,21))
MODELS=('(1)','lgN','N','NlgN','N^2','N^3')
COLORS={'reference':'#8c6368','prefix':'#187f80'}
SEED_COLORS=('#306aa3','#b6782e')
COUNTS={'times':528,'cases':264,'pairs':1584,'choices':24,'fits':144,'adjacent':480,'endpoints':48}


def require(ok,message):
    if not ok: raise ValueError(message)


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value


def bind(path,proof):
    path=Path(path).resolve();digest=hashlib.sha256(path.read_bytes()).hexdigest()
    require(str(path) not in proof or proof[str(path)]==digest,'input drift: '+str(path))
    proof[str(path)]=digest


def merge(proof,extra):
    for path,digest in extra.items():
        require(path not in proof or proof[path]==digest,'conflicting source/capture proof')
        proof[path]=digest


def load(capture,analysis,adjacent):
    proof={}
    for name in ('plot_google.py','review_google_arithmetic.py','google.py'): bind(HERE/name,proof)
    google=module(HERE/'google.py','prefix_google_figures_validator')
    info,raw,strict_proof=google.load(Path(capture).resolve())
    require(info['schema']=='kkt_prefix_google_capture_v1' and info['validation']=='pass' and
            'error' not in info and len(raw)==2376,'complete strict Google capture')
    merge(proof,strict_proof)
    review=module(HERE/'review_google_arithmetic.py','prefix_google_figures_arithmetic')
    summary,tables=review.verify(capture,analysis,adjacent)
    require(summary['schema']=='kkt_prefix_google_arithmetic_v1' and summary['validation']=='pass' and
            summary['native_execution'] is False and 'error' not in summary,'independent arithmetic')
    require(set(tables)==set(COUNTS) and all(len(tables[k])==n for k,n in COUNTS.items()),'complete plot tables')
    merge(proof,summary['input_sha256'])
    review.recheck(proof)
    return summary,tables,proof,review


def series(rows,expected=SIZES,field='n',**selectors):
    selected=[r for r in rows if all(str(r.get(k))==str(v) for k,v in selectors.items())]
    selected.sort(key=lambda r:int(r[field]))
    require(tuple(int(r[field]) for r in selected)==tuple(expected),'missing/duplicate plotted series')
    return selected


def menu(rows,**selectors):
    selected=[r for r in rows if all(str(r.get(k))==str(v) for k,v in selectors.items())]
    indexed={r['model']:r for r in selected}
    require(len(selected)==len(indexed)==6 and set(indexed)==set(MODELS),'complete six-model menu')
    require(sum(r['selected']=='True' for r in selected)==1 and
            all(r['selected'] in ('True','False') for r in selected),'actual selected model')
    return [indexed[m] for m in MODELS]


def render(tables,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,
        'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'#fcfbf8',
        'axes.facecolor':'#fcfbf8','savefig.facecolor':'#fcfbf8','text.color':'#24303a',
        'axes.labelcolor':'#24303a','svg.hashsalt':'kkt-prefix-google'})
    def save(fig,name):
        for suffix in ('png','svg'): fig.savefig(out/(name+'.'+suffix),dpi=180)
        plt.close(fig)
    def layout(title,subtitle):
        fig,axes=plt.subplots(2,3,figsize=(14.6,9.2))
        fig.suptitle(title,x=.07,y=.97,ha='left',va='top',fontsize=20,weight='semibold')
        fig.text(.07,.918,subtitle,va='top',fontsize=10.2,color='#58636b')
        fig.subplots_adjust(left=.07,right=.98,top=.835,bottom=.265,hspace=.50,wspace=.29)
        return fig,axes
    def footer(fig,handles,text,ncol=4):
        fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.145),ncol=ncol,frameon=False)
        fig.text(.5,.038,text,ha='center',va='bottom',fontsize=9.4,linespacing=1.55)
    def xaxis(ax,interval=False):
        ticks=(2048,8192,32768,131072,524288) if interval else (1024,4096,16384,65536,262144,1048576)
        labels=('2K','8K','32K','128K','512K') if interval else ('1K','4K','16K','64K','256K','1M')
        ax.set_xscale('log',base=2);ax.set_xticks(ticks,labels)
        ax.set_xlim((2048 if interval else 1024)/1.12,1048576*1.12)
        ax.set_xlabel('Larger endpoint n (doubling interval)' if interval else 'Vertices n')
        ax.grid(alpha=.16,linewidth=.7)
    policy_handles=[Line2D([0],[0],color=COLORS[p],lw=2,marker='o',label=p.capitalize()) for p in POLICIES]
    policy_handles += [Line2D([0],[0],color='#39454e',ls=style,label='G'+str(i+1)+' ('+str(g)+')')
                       for i,(g,style) in enumerate(zip(GRAPHS,('-','--')))]
    for order in ORDERS:
        fig,axes=layout('Measured time per input element',order.capitalize()+' size order · native solver clocks · N = n + m')
        for ci,clock in enumerate(CLOCKS):
            for fi,family in enumerate(FAMILIES):
                ax=axes[ci,fi]
                for g,style in zip(GRAPHS,('-','--')):
                    for p in POLICIES:
                        rows=series(tables['times'],family=family,graph_seed=g,size_order=order,policy=p,clock=clock)
                        x=[int(r['n']) for r in rows]
                        ax.plot(x,[float(r['median_ns'])/int(r['N']) for r in rows],
                                color=COLORS[p],ls=style,marker='o',ms=3.4,lw=1.8)
                        ax.fill_between(x,[float(r['minimum_ns'])/int(r['N']) for r in rows],
                                        [float(r['maximum_ns'])/int(r['N']) for r in rows],color=COLORS[p],alpha=.10)
                ax.set_title(LABELS[fi] if ci==0 else '',loc='left')
                ax.set_ylabel(('Elapsed' if ci==0 else 'Process CPU')+' ns / (n + m)')
                xaxis(ax);ax.set_ylim(bottom=0)
        footer(fig,policy_handles,'Points: medians of six timed calls; shading: full min–max range. Every size, policy and graph seed is retained.\n'
            'Calls are nested in three callbacks within one process curve. Orders reuse graphs with different machine histories.\n'
            'Flat time/N describes a finite measured range; it does not establish asymptotic complexity.')
        save(fig,'google-time-per-N-'+order)

        fig,axes=layout('Prefix / reference: gains and losses',order.capitalize()+' size order · below 1 is faster · both median definitions')
        for ci,clock in enumerate(CLOCKS):
            for fi,family in enumerate(FAMILIES):
                ax=axes[ci,fi]
                for g,color in zip(GRAPHS,SEED_COLORS):
                    rows=series(tables['cases'],family=family,graph_seed=g,size_order=order,clock=clock)
                    x=[int(r['n']) for r in rows]
                    ax.plot(x,[float(r['median_paired_ratio']) for r in rows],color=color,lw=1.8,marker='o',ms=4)
                    ax.scatter(x,[float(r['ratio_of_separate_medians']) for r in rows],color=color,marker='x',s=28,zorder=4)
                    ax.fill_between(x,[float(r['minimum']) for r in rows],[float(r['maximum']) for r in rows],color=color,alpha=.11)
                ax.axhline(1,color='#56616a',ls='--',lw=1)
                lo,hi=ax.get_ylim();ax.set_ylim(min(lo,.98),max(hi,1.02))
                ax.set_ylabel(('Elapsed' if ci==0 else 'Process CPU')+' ratio')
                ax.set_title(LABELS[fi] if ci==0 else '',loc='left');xaxis(ax)
        handles=[Line2D([0],[0],color=c,lw=2,label='G'+str(i+1)+' ('+str(g)+')') for i,(g,c) in enumerate(zip(GRAPHS,SEED_COLORS))]
        handles += [Line2D([0],[0],color='#39454e',marker='o',ls='',label='Median of paired ratios'),
                    Line2D([0],[0],color='#39454e',marker='x',ls='',label='Ratio of separate medians')]
        footer(fig,handles,'Shading spans all six same-label call ratios; policies ran in separate process curves. All losses remain visible.\n'
            'Paired labels are invocation/iteration identities, not simultaneous measurements or independent replications.\n'
            'The two size orders remain separate; no confidence intervals or selected-size summaries.')
        save(fig,'google-ratios-'+order)

        fig,axes=layout('The actual Google Benchmark fit menu',order.capitalize()+' size order · library CPU observations · all six zero-intercept bases')
        for gi,g in enumerate(GRAPHS):
            for fi,family in enumerate(FAMILIES):
                ax=axes[gi,fi]
                for p in POLICIES:
                    rows=menu(tables['fits'],family=family,graph_seed=g,size_order=order,policy=p)
                    y=[100*float(r['normalized_rms']) for r in rows]
                    ax.plot(range(6),y,color=COLORS[p],lw=1.5,marker='o',ms=4)
                    chosen=next(i for i,r in enumerate(rows) if r['selected']=='True')
                    ax.scatter([chosen],[y[chosen]],color=COLORS[p],marker='*',s=160,zorder=5,edgecolor='#fcfbf8',linewidth=.6)
                ax.set_xticks(range(6),('1','log N','N','N log N','N²','N³'),rotation=30,ha='right')
                ax.set_ylim(bottom=0);ax.grid(axis='y',alpha=.16)
                ax.set_title(LABELS[fi]+' · G'+str(gi+1),loc='left')
                ax.set_ylabel('Normalized RMS (%)')
        footer(fig,policy_handles[:2]+[Line2D([0],[0],color='#39454e',marker='*',ls='',ms=12,label='Actual CPU-selected model')],
            'Each curve fits 33 library CPU callback observations across all 11 sizes. Stars reproduce the actual exported choice.\n'
            'Manual-time coefficients use that CPU-selected basis; native solver CPU and library CPU clocks are distinct.\n'
            'A finite menu winner is not an asymptotic proof. Coefficients with different selected bases are not compared.',ncol=3)
        save(fig,'google-fit-menu-'+order)

        fig,axes=layout('How does time/N change at each doubling?',order.capitalize()+' size order · (time/N at 2N) / (time/N at N) · every adjacent interval')
        for ci,clock in enumerate(CLOCKS):
            for fi,family in enumerate(FAMILIES):
                ax=axes[ci,fi];example=None
                for g,style in zip(GRAPHS,('-','--')):
                    for p in POLICIES:
                        rows=series(tables['adjacent'],expected=SIZES[1:],field='last_n',
                                    family=family,graph_seed=g,size_order=order,policy=p,clock=clock)
                        x=[int(r['last_n']) for r in rows];example=rows
                        ax.plot(x,[float(r['rate_ratio']) for r in rows],color=COLORS[p],ls=style,marker='o',ms=3.3,lw=1.6)
                ax.axhline(1,color='#606870',ls=':',lw=1.2)
                ax.plot(x,[float(r['nlogn_rate_ratio']) for r in example],color='#a19a87',ls='-.',lw=1.3)
                ax.set_title(LABELS[fi] if ci==0 else '',loc='left')
                ax.set_ylabel(('Elapsed' if ci==0 else 'Process CPU')+' rate ratio');xaxis(ax,interval=True)
        handles=policy_handles+[Line2D([0],[0],color='#606870',ls=':',label='Linear basis: 1'),
                                Line2D([0],[0],color='#a19a87',ls='-.',label='N log N basis at these N')]
        footer(fig,handles,'Ratios use separate size medians, not paired calls across sizes. All 480 policy/clock/order intervals are exported.\n'
            'The two basis curves are mathematical references, not additional fitted models or evidence of a crossover.\n'
            'Exact rational time and rate ratios accompany the figures; local log₂ slopes are also preserved.',ncol=3)
        save(fig,'google-adjacent-growth-'+order)

    fig,axes=layout('Two predeclared endpoint comparisons','Relative normalized growth = prefix growth / reference growth = r(high) / r(low)')
    groups=[(o,n) for o in ORDERS for n in (1024,16384)]
    for ci,clock in enumerate(CLOCKS):
        for fi,family in enumerate(FAMILIES):
            ax=axes[ci,fi]
            for gi,(g,color) in enumerate(zip(GRAPHS,SEED_COLORS)):
                rows=[r for r in tables['endpoints'] if r['family']==family and int(r['graph_seed'])==g and r['clock']==clock]
                indexed={(r['size_order'],int(r['smallest_n'])):r for r in rows}
                require(len(rows)==4 and set(indexed)==set(groups),'complete endpoint panel')
                ax.plot([i+(.06 if gi else -.06) for i in range(4)],
                        [float(indexed[k]['relative_normalized_growth']) for k in groups],
                        color=color,ls='',marker='o',ms=6)
            ax.axhline(1,color='#56616a',ls='--',lw=1)
            ax.set_xticks(range(4),('Asc.\n1K→1M','Asc.\n16K→1M','Desc.\n1K→1M','Desc.\n16K→1M'))
            ax.set_xlim(-.4,3.4);ax.grid(axis='y',alpha=.16)
            ax.set_ylabel(('Elapsed' if ci==0 else 'Process CPU')+' relative growth')
            ax.set_title(LABELS[fi] if ci==0 else '',loc='left')
    footer(fig,[Line2D([0],[0],color=c,marker='o',ls='',label='G'+str(i+1)+' ('+str(g)+')') for i,(g,c) in enumerate(zip(GRAPHS,SEED_COLORS))],
        'Each growth is (time/N at 1M) / (time/N at the declared lower endpoint); r is the ratio of separate policy medians.\n'
        'Below 1 means the prefix rate grew less across these endpoints, not that either rate stayed constant or prefix was faster.\n'
        'Both ranges, orders, seeds and clocks are retained: 48 comparisons, with exact fractions and absolute rates in the CSV.',ncol=2)
    save(fig,'google-normalized-endpoints')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','analysis','adjacent','output'): parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    record=dict(schema='kkt_prefix_google_figures_v1',validation='running',native_execution=False,
                rows_removed=0,rows_adjusted=0,visual_qa='pending')
    try:
        summary,tables,proof,review=load(args.capture,args.analysis,args.adjacent)
        record.update(input_sha256=proof,table_counts=COUNTS,arithmetic=summary)
        for name,rows in tables.items(): review.write_csv(out/('google-'+name+'.csv'),rows)
        render(tables,out)
        review.recheck(proof)
        record.update(validation='pass',expected_figures=9)
    except BaseException as error:
        record.update(validation='failed',error=repr(error));raise
    finally:
        record['output_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()}
        (out/'figures.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'validation':record['validation'],'figures':9,'visual_qa':'pending'}))


if __name__=='__main__':main()

