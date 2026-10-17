#!/usr/bin/env python3
"""Three scientific figures; imports Matplotlib only when root requests rendering."""
import argparse
from fractions import Fraction as Q
import importlib.util
import json
from pathlib import Path
import platform

HERE=Path(__file__).resolve().parent
_spec=importlib.util.spec_from_file_location('working_set_plot_analysis',HERE/'analyze.py')
analysis=importlib.util.module_from_spec(_spec); _spec.loader.exec_module(analysis)
require=analysis.require
COLORS={'wall':'#2563a6','cpu':'#d46a21'}
CLOCK_LABELS={'wall':'Wall','cpu':'Process CPU'}


def index_tables(tables):
    require(set(tables)==set(analysis.COUNTS),'plot table inventory')
    require({name:len(rows) for name,rows in tables.items()}==analysis.COUNTS,'plot matrix sizes')
    result={}
    for table,parts in (('comparisons',('curve_index','clock','target_bits')),
                        ('conditions',('curve_index','clock','target_bits','condition')),
                        ('anchors',('curve_index','clock','position'))):
        index={}
        for row in tables[table]:
            key=tuple(row[k] for k in parts); require(key not in index,'duplicate plot key'); index[key]=row
        if table=='conditions': expected={(ci,clock,w,c) for ci in range(4) for clock in analysis.CLOCKS for w in range(6,21) for c in ('target','anchor')}
        elif table=='comparisons': expected={(ci,clock,w) for ci in range(4) for clock in analysis.CLOCKS for w in range(6,21)}
        else: expected={(ci,clock,p) for ci in range(4) for clock in analysis.CLOCKS for p in range(15)}
        require(set(index)==expected,'plot key matrix'); result[table]=index
    return result


def curve_series(index,ci,clock):
    comparisons=[index['comparisons'][ci,clock,w] for w in range(6,21)]
    result=dict(x=[r['target_touched_label_bytes'] for r in comparisons])
    require(all(type(v) is int and v>0 for v in result['x'])
            and all(a<=b for a,b in zip(result['x'],result['x'][1:])),'footprint axis')
    for condition in ('target','anchor'):
        rows=[index['conditions'][ci,clock,w,condition] for w in range(6,21)]
        for metric in ('median','minimum','maximum'):
            result[condition+'_'+metric]=[float(Q(r[metric+'_ns_per_query_exact'])) for r in rows]
    for metric in ('ratio_of_medians','median_of_paired_ratios','minimum_paired_ratio','maximum_paired_ratio'):
        result[metric]=[float(Q(r[metric+'_exact'])) for r in comparisons]
    return result


def byte_label(value,position=None):
    if value>=1024**2: return f'{value/1024**2:g} MiB'
    return f'{value/1024:g} KiB'


def render(analysis_path,output):
    # Strict reload includes all original raw rows, native/sanitizer/codegen
    # gates, owned receipts and fresh exact arithmetic before any plotting.
    source_bound={}
    for p in (Path(__file__),HERE/'REPORTING.md'): analysis.add(source_bound,p)
    info,tables,bound=analysis.load_analysis(analysis_path)
    for p,h in source_bound.items(): analysis.add(bound,p,h)
    output=Path(output).resolve(); output.mkdir(parents=True,exist_ok=False)
    status=dict(schema='kkt_prefix_working_set_figures_v1',validation='running',
                analysis_record=str(Path(analysis_path).resolve()),analysis_sha256=analysis.sha(analysis_path),
                bound_sha256=bound,outputs={})
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.ticker import FuncFormatter
        from matplotlib.lines import Line2D
        status.update(matplotlib_version=matplotlib.__version__,python_version=platform.python_version())
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.titlesize':13,
                             'axes.labelsize':11,'svg.fonttype':'none','savefig.facecolor':'white'})
        indexed=index_tables(tables)
        all_series={(ci,clock):curve_series(indexed,ci,clock) for ci in range(4) for clock in analysis.CLOCKS}
        xmin=min(s['x'][0] for s in all_series.values()); xmax=max(s['x'][-1] for s in all_series.values())
        cost_max=max(v for s in all_series.values() for key in ('target_maximum','anchor_maximum') for v in s[key])
        ratio_min=min(v for s in all_series.values() for v in s['minimum_paired_ratio'])
        ratio_max=max(v for s in all_series.values() for v in s['maximum_paired_ratio'])
        anchor_calls=[r for r in tables['calls'] if r['condition']=='anchor']
        require(len(anchor_calls)==480,'all anchor calls including both clocks')
        anchor_max=max(float(Q(r['ns_per_query_exact'])) for r in anchor_calls)

        def canvas(title,subtitle,footer):
            fig,axes=plt.subplots(2,2,figsize=(14,10.8),sharex=True,sharey=True)
            fig.subplots_adjust(left=.08,right=.98,bottom=.22,top=.86,hspace=.28,wspace=.17)
            fig.suptitle(title,y=.975,fontsize=20,fontweight='bold')
            fig.text(.5,.925,subtitle,ha='center',fontsize=11)
            fig.text(.08,.035,footer,ha='left',va='bottom',fontsize=9.5,linespacing=1.5)
            for ci,ax in enumerate(axes.flat):
                seed,order=analysis.CURVES[ci]
                ax.set_title(f'Process {ci+1}: seed {seed}, {order}')
                ax.grid(True,alpha=.18); ax.spines[['top','right']].set_visible(False)
            return fig,list(axes.flat)

        def save(fig,name):
            for extension in ('png','svg'):
                path=output/(name+'.'+extension); fig.savefig(path,dpi=200)
                status['outputs'][path.name]=dict(sha256=analysis.sha(path),bytes=path.stat().st_size)
            plt.close(fig)

        fig,axes=canvas('One fixed helper, a growing accessed label set',
                        'Actual production depth queries · fixed H=22 and Q=1,048,576 · assertions enabled',
                        'Points: median of 3 timed calls; bands: observed minimum–maximum, not confidence intervals.\n'
                        'Both conditions are indexed by the target’s actual touched-label payload; the anchor always uses W=64.\n'
                        'Addressable bytes and requested line/page units remain separate in the CSVs. Four processes; nested calls are not independent samples.')
        for ci,ax in enumerate(axes):
            for clock in analysis.CLOCKS:
                s=all_series[ci,clock]; color=COLORS[clock]
                for condition,style in (('target','-'),('anchor','--')):
                    ax.plot(s['x'],s[condition+'_median'],style,color=color,marker='o' if condition=='target' else None,markersize=3)
                    ax.fill_between(s['x'],s[condition+'_minimum'],s[condition+'_maximum'],color=color,alpha=.12 if condition=='target' else .06)
            ax.set_xscale('log',base=2); ax.set_xlim(xmin*.9,xmax*1.1); ax.set_ylim(0,cost_max*1.10)
            ax.xaxis.set_major_formatter(FuncFormatter(byte_label)); ax.set_xlabel('Target touched-label payload (log scale)'); ax.set_ylabel('Nanoseconds per query')
        handles=[Line2D([0],[0],color=COLORS[c],linestyle=s,label=CLOCK_LABELS[c]+' · '+condition)
                 for c in analysis.CLOCKS for condition,s in (('target','-'),('W64 anchor','--'))]
        fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.125),ncol=4,frameon=False)
        save(fig,'query_cost')

        fig,axes=canvas('Target cost relative to its local W64 anchor',
                        'Both median definitions are retained · values above 1 mean the target took longer',
                        'Solid: ratio of separate condition medians. Dashed: median of 3 ordinal target/anchor call ratios.\n'
                        'Bands: minimum–maximum ordinal ratios; calls occur in sequential condition groups, not simultaneous pairs.\n'
                        'The W64 target is an identical-stream internal control. No bootstrap, sample pooling, cache-level attribution or full-solver inference.')
        for ci,ax in enumerate(axes):
            for clock in analysis.CLOCKS:
                s=all_series[ci,clock]; color=COLORS[clock]
                ax.plot(s['x'],s['ratio_of_medians'],'-',color=color,marker='o',markersize=3)
                ax.plot(s['x'],s['median_of_paired_ratios'],'--',color=color)
                ax.fill_between(s['x'],s['minimum_paired_ratio'],s['maximum_paired_ratio'],color=color,alpha=.12)
            ax.axhline(1,color='#555555',linewidth=1)
            ax.set_xscale('log',base=2); ax.set_xlim(xmin*.9,xmax*1.1)
            ax.set_ylim(min(.9,ratio_min*.95),max(1.1,ratio_max*1.05))
            ax.xaxis.set_major_formatter(FuncFormatter(byte_label)); ax.set_xlabel('Target touched-label payload (log scale)'); ax.set_ylabel('Target / anchor')
        handles=[Line2D([0],[0],color=COLORS[c],linestyle=s,label=CLOCK_LABELS[c]+' · '+label)
                 for c in analysis.CLOCKS for label,s in (('ratio of medians','-'),('median of ratios','--'))]
        fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.125),ncol=2,frameon=False)
        save(fig,'target_anchor_ratios')

        fig,axes=canvas('Every repeated hot-window anchor, in process order',
                        'The same W64 ordered endpoint stream repeats at each of 15 positions for a given seed',
                        'Filled dots: all 3 timed calls. Hollow diamonds: every warmup. Lines: timed-call medians.\n'
                        'Small horizontal offsets separate clocks and repetitions only; x is chronological position, not width.\n'
                        'Changing setup work can precondition memory differently. A warmup and stable-looking anchors do not prove identical cache, clock or core state.')
        for ci,ax in enumerate(axes):
            for clock in analysis.CLOCKS:
                color=COLORS[clock]; offset=-.12 if clock=='wall' else .12
                points=[r for r in anchor_calls if r['curve_index']==ci and r['clock']==clock]
                for warmup in (False,True):
                    group=[r for r in points if r['warmup'] is warmup]
                    x=[r['position']+1+offset+(r['repetition']-2)*.035 for r in group]
                    y=[float(Q(r['ns_per_query_exact'])) for r in group]
                    ax.scatter(x,y,s=18 if warmup else 12,marker='D' if warmup else 'o',
                               facecolors='none' if warmup else color,edgecolors=color,alpha=.7,linewidths=.8)
                med=[indexed['anchors'][ci,clock,p] for p in range(15)]
                ax.plot(range(1,16),[float(Q(r['median_ns_per_query_exact'])) for r in med],color=color,linewidth=1.4)
            ax.set_xlim(.5,15.5); ax.set_xticks((1,3,5,7,9,11,13,15)); ax.set_ylim(0,anchor_max*1.10)
            ax.set_xlabel('Chronological target/anchor block'); ax.set_ylabel('Anchor nanoseconds per query')
        handles=[Line2D([0],[0],color=COLORS[c],label=CLOCK_LABELS[c]) for c in analysis.CLOCKS]
        handles += [Line2D([0],[0],color='#555555',marker='o',linestyle='',label='timed call'),
                    Line2D([0],[0],color='#555555',marker='D',markerfacecolor='none',linestyle='',label='warmup')]
        fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.125),ncol=4,frameon=False)
        save(fig,'anchor_drift')
        for name,rows in tables.items():
            path=output/(name+'.csv'); analysis.write_csv(path,rows)
            status['outputs'][path.name]=dict(sha256=analysis.sha(path),bytes=path.stat().st_size,rows=len(rows))
        analysis.recheck(bound); status['validation']='pass'
    except BaseException as error:
        status.update(validation='failed',error=repr(error)); raise
    finally: (output/'figures.json').write_text(json.dumps(status,indent=2,allow_nan=False)+'\n')


def main():
    cli=argparse.ArgumentParser(); cli.add_argument('--analysis',type=Path,required=True); cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args(); render(args.analysis,args.output)


if __name__=='__main__': main()
