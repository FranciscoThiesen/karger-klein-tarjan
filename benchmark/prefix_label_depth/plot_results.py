#!/usr/bin/env python3
"""Figures from complete prefix-label depth screen analyses; no solver execution."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
GRAPHS=(19000013,19000043)
SIZES=(1024,16384,262144,1048576)
CLOCKS=('wall_ns','cpu_ns')
LABELS=('Ordered hierarchy + leaves','Shuffled weights + leaves','Connected random graph')
POLICIES=('reference','prefix')
COLORS={'reference':'#5f6672','prefix':'#007e87'}
SEED_COLORS=('#007e87','#b35d23')
GROUPS=('minimum_scan','lca_build','query_gather','other_collected','outside_collector')
GROUP_LABELS=('Minimum scan','LCA construction','Query gather','Other collected phases','Outside collector')
GROUP_COLORS=('#0b7e87','#e4ad3a','#5867a8','#9aa1a6','#d17964')


def require(ok,message):
    if not ok:raise ValueError(message)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path,bound,expected=None):
    path=Path(path).resolve();digest=sha(path)
    require(expected is None or expected==digest,'artifact hash mismatch: '+str(path))
    require(str(path) not in bound or bound[str(path)]==digest,'conflicting artifact binding')
    text=path.read_text();require(sha(path)==digest,'artifact changed while reading')
    bound[str(path)]=digest;return text


def parse(text):
    def pairs(items):
        result={}
        for key,value in items:
            require(key not in result,'duplicate JSON key');result[key]=value
        return result
    return json.loads(text,object_pairs_hook=pairs,
                      parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))


def csv_text(rows):
    require(bool(rows),'empty plot table')
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
    writer.writeheader();writer.writerows(rows);return stream.getvalue()


def same_csv(text,rows):
    reader=csv.DictReader(io.StringIO(text))
    require(reader.fieldnames==list(rows[0]),'analysis CSV column order/schema differs')
    require(list(reader)==list(csv.DictReader(io.StringIO(csv_text(rows)))),
            'analysis CSV differs from validated raw arithmetic')


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result


def merge(bound,other):
    for path,digest in other.items():
        require(path not in bound or bound[path]==digest,'conflicting source/build bindings')
        bound[path]=digest


def load_analysis(folder,mode,bound,runner,arithmetic):
    """Strict original capture reload plus exact exported-table recomputation."""
    info=parse(read(folder/'analysis.json',bound))
    require(info['schema']=='kkt_prefix_analysis_v1' and info['validation']=='pass'
            and 'error' not in info and info['native_execution'] is False,
            'incomplete analysis')
    require(info['rows_removed']==info['rows_adjusted']==0,'adjusted analysis')
    source=HERE/'analyze.py'
    read(source,bound,info['input_sha256'][str(source)])
    capture_path=Path(info['capture']).resolve()
    read(capture_path,bound,info['input_sha256'][str(capture_path)])
    capture,rows,proof=runner.load(capture_path)
    require(capture['mode']==mode,'wrong capture mode for plot')
    merge(bound,proof);merge(bound,info['input_sha256'])
    stored=parse(read(folder/'all_raw_rows.json',bound,info['output_sha256']['all_raw_rows.json']))
    require(json.dumps(stored,sort_keys=True,allow_nan=False)==json.dumps(rows,sort_keys=True,allow_nan=False)
            and info['raw_rows']==len(rows)
            and info['warmup_rows']==sum(row['warmup'] for row in rows),'analysis raw rows differ from capture')
    declaration=capture['declaration']
    require(declaration['repetitions']==3 and declaration['warmups']==1,'unexpected plot repetition schedule')
    if mode=='phase':tables=arithmetic.phase(rows,declaration)
    else:
        tables=arithmetic.timing(rows,declaration);tables.update(arithmetic.fits(rows,declaration))
    for name,values in tables.items():
        require(info['tables'][name]==len(values),'analysis table count differs')
        same_csv(read(folder/(name+'.csv'),bound,info['output_sha256'][name+'.csv']),values)
    return dict(build_sha256=capture['build_record_sha256'],tables=tables,
                capture=str(capture_path),analysis=str(folder/'analysis.json'))


def phase_groups(deltas):
    """Exact signed partition; preserves the complete per-phase source table too."""
    by=defaultdict(dict)
    for row in deltas:
        require(row['numerator_policy']=='prefix' and row['denominator_policy']=='reference',
                'unexpected phase comparison')
        key=tuple(row[k] for k in ('family','n','m','graph_seed','sampling_seed','N'))
        require(row['phase'] not in by[key],'duplicate phase row')
        value=Fraction(row['exact_numerator'],row['exact_denominator'])
        require(float(value)==row['mean_delta_ns_per_N'],'phase rational/float mismatch')
        by[key][row['phase']]=value
    expected={(f,n,g) for f in FAMILIES for n in SIZES for g in GRAPHS}
    require({(key[0],key[1],key[3]) for key in by}==expected and len(by)==24,'incomplete phase plot matrix')
    rows=[]
    for key,values in sorted(by.items()):
        family,n,m,graph,sampling,N=key
        require(N==n+m and sampling==3001,'phase graph size/seed mismatch')
        require({'minimum_scan','lca_build','query_gather','outside_collector','total'}<=set(values),
                'missing phase group prefix')
        require(sum(v for k,v in values.items() if k!='total')==values['total'],'phase sum differs from total')
        grouped={name:values[name] for name in GROUPS if name!='other_collected'}
        grouped['other_collected']=sum((v for k,v in values.items() if k not in set(GROUPS)|{'total'}),Fraction())
        require(sum(grouped.values())==values['total'],'grouped phase identity failed')
        for group in (*GROUPS,'total'):
            value=values['total'] if group=='total' else grouped[group]
            rows.append(dict(family=family,n=n,m=m,N=N,graph_seed=graph,sampling_seed=sampling,
                group=group,mean_delta_ns_per_N=float(value),exact_numerator=value.numerator,
                exact_denominator=value.denominator))
    return rows


def render(data,phase_points,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,
        'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'#fcfbf8',
        'axes.facecolor':'#fcfbf8','savefig.facecolor':'#fcfbf8','text.color':'#24303a',
        'axes.labelcolor':'#24303a','svg.hashsalt':'kkt-prefix-label-depth-screen'})
    def save(fig,name):
        for ext in ('png','svg'):fig.savefig(output/(name+'.'+ext),dpi=180)
        plt.close(fig)
    def layout(title,subtitle):
        fig,axes=plt.subplots(2,3,figsize=(14,8.5))
        fig.suptitle(title,x=.07,y=.96,ha='left',va='top',fontsize=19,weight='semibold')
        fig.text(.07,.905,subtitle,color='#58636b',fontsize=10,va='top')
        fig.subplots_adjust(left=.07,right=.98,top=.82,bottom=.25,hspace=.43,wspace=.28)
        return fig,axes
    def xaxis(ax,sizes):
        ax.set_xscale('log',base=2)
        labels={1024:'1K',16384:'16K',262144:'256K',1048576:'1M'}
        ax.set_xticks(sizes,[labels[n] for n in sizes]);ax.set_xlim(min(sizes)/1.12,max(sizes)*1.12)
        ax.set_xlabel('Vertices n');ax.grid(alpha=.16,linewidth=.7)
    times=data['timing']['tables']['times']
    fig,axes=layout('Runtime per input element','Depth-query reference and prefix-label depth · N = n + m · all 24 inputs')
    for ci,clock in enumerate(CLOCKS):
        for fi,family in enumerate(FAMILIES):
            ax=axes[ci,fi]
            for graph,style in zip(GRAPHS,('-','--')):
                for policy in POLICIES:
                    rows=sorted((r for r in times if r['family']==family and r['graph_seed']==graph
                                 and r['clock']==clock and r['policy']==policy),key=lambda r:r['n'])
                    require([r['n'] for r in rows]==list(SIZES),'incomplete time curve')
                    ax.plot(SIZES,[r['median_ns']/r['N'] for r in rows],color=COLORS[policy],ls=style,marker='o',ms=4,lw=1.8)
                    ax.fill_between(SIZES,[r['minimum_ns']/r['N'] for r in rows],
                                    [r['maximum_ns']/r['N'] for r in rows],color=COLORS[policy],alpha=.10)
            ax.set_title(LABELS[fi] if ci==0 else '',loc='left');xaxis(ax,SIZES);ax.set_ylim(bottom=0)
            ax.set_ylabel(('Elapsed' if ci==0 else 'Process CPU')+' ns / (n + m)')
    legend=[Line2D([0],[0],color=COLORS[p],marker='o',lw=2,label=label)
            for p,label in zip(POLICIES,('Depth-query reference','Prefix-label depth'))]
    legend += [Line2D([0],[0],color='#24303a',ls=style,label='G'+str(GRAPHS.index(g)+1)+': '+str(g)) for g,style in zip(GRAPHS,('-','--'))]
    fig.legend(handles=legend,loc='lower center',bbox_to_anchor=(.5,.105),ncol=4,frameon=False)
    fig.text(.5,.035,'Points: medians of three timed calls; shading: the complete min–max range. Warmups are archived, excluded from summaries.\n'
             'G1 sizes ascend; G2 descend, so seed and order are confounded. Rising time/N is not proof of asymptotic complexity.',
             ha='center',fontsize=9.2,linespacing=1.5)
    save(fig,'native-time-per-N')
    for mode in ('timing','control'):
        if mode not in data:continue
        cases=data[mode]['tables']['cases'];control=mode=='control';sizes=(SIZES[0],SIZES[-1]) if control else SIZES
        fig,axes=layout('Unchanged-parent control' if control else 'Prefix-label / reference runtime',
                       'G1: 19000013 · endpoints 1K and 1M · below 1 is faster' if control else 'Both median definitions and every trial-ratio range · below 1 is faster')
        comparisons=(('prefix','reference'),('old_parent','reference'),('prefix','old_parent')) if control else (('prefix','reference'),)
        for ci,clock in enumerate(CLOCKS):
            for fi,family in enumerate(FAMILIES):
                ax=axes[ci,fi]
                for ix,(num,den) in enumerate(comparisons):
                    for gi,graph in enumerate(GRAPHS[:1] if control else GRAPHS):
                        rows=sorted((r for r in cases if r['family']==family and r['graph_seed']==graph
                            and r['clock']==clock and r['numerator_policy']==num and r['denominator_policy']==den),key=lambda r:r['n'])
                        require([r['n'] for r in rows]==list(sizes),'incomplete ratio curve')
                        color=('#007e87','#b35d23','#5867a8')[ix] if control else SEED_COLORS[gi]
                        ax.plot(sizes,[r['ratio_of_separate_medians'] for r in rows],color=color,marker='o',ms=4,lw=1.8)
                        ax.scatter(sizes,[r['median_paired_ratio'] for r in rows],color=color,marker='x',s=28,zorder=4)
                        ax.fill_between(sizes,[r['minimum'] for r in rows],[r['maximum'] for r in rows],color=color,alpha=.10)
                ax.axhline(1,color='#505760',lw=1,ls='--');lo,hi=ax.get_ylim();ax.set_ylim(min(lo,.98),max(hi,1.02))
                ax.set_title(LABELS[fi] if ci==0 else '',loc='left');xaxis(ax,sizes)
                ax.set_ylabel(('Elapsed' if ci==0 else 'Process CPU')+' ratio')
        legend=([Line2D([0],[0],color=c,lw=2,label=label) for c,label in zip(
            ('#007e87','#b35d23','#5867a8'),('Prefix / fresh reference','Old parent / fresh reference','Prefix / old parent'))]
            if control else [Line2D([0],[0],color=c,lw=2,label='G'+str(GRAPHS.index(g)+1)+': '+str(g)) for g,c in zip(GRAPHS,SEED_COLORS)])
        legend += [Line2D([0],[0],color='#24303a',marker='o',ls='',label='Ratio of medians'),
                   Line2D([0],[0],color='#24303a',marker='x',ls='',label='Median paired ratio')]
        fig.legend(handles=legend,loc='lower center',bbox_to_anchor=(.5,.105),ncol=len(legend),frameon=False,fontsize=9)
        fig.text(.5,.035,'Shading: minimum to maximum of the three same-label trial ratios; policies ran in separate processes.\n'
                 'No sizes, losses or outliers are removed. These are not independent repeated-process confidence intervals.'
                 +('' if control else '\nG1 ascends and G2 descends: graph seed and size order are confounded.'),
                 ha='center',fontsize=9.2,linespacing=1.5)
        save(fig,mode+'-ratios')
    if phase_points:
        fig,axes=plt.subplots(1,3,figsize=(15,7.6),sharey=True)
        phase_extents=[0.0]
        fig.suptitle('Where does the instrumented time difference occur?',x=.06,y=.96,ha='left',fontsize=19,weight='semibold')
        fig.text(.06,.89,'Prefix-label depth − depth-query reference · mean elapsed ns / (n + m) · negative is lower time',fontsize=10,color='#58636b')
        for ax,family,label in zip(axes,FAMILIES,LABELS):
            labels=[]
            for x,(n,g) in enumerate((n,g) for n in SIZES for g in GRAPHS):
                values={r['group']:r['mean_delta_ns_per_N'] for r in phase_points if r['family']==family and r['n']==n and r['graph_seed']==g}
                require(set(values)==set(GROUPS)|{'total'},'incomplete phase stack')
                positive=negative=0
                for group,color in zip(GROUPS,GROUP_COLORS):
                    value=values[group];bottom=positive if value>=0 else negative
                    ax.bar(x,value,bottom=bottom,color=color,width=.72)
                    if value>=0:positive+=value
                    else:negative+=value
                phase_extents.extend((negative,positive,values['total']))
                ax.scatter([x],[values['total']],marker='D',s=28,color='#24303a',zorder=5)
                labels.append({1024:'1K',16384:'16K',262144:'256K',1048576:'1M'}[n]+'\nG'+str(GRAPHS.index(g)+1))
            ax.set_title(label,loc='left');ax.set_xticks(range(8),labels,fontsize=8.5)
            ax.set_xlabel('Vertices n and graph seed');ax.axhline(0,color='#505760',lw=.9);ax.grid(axis='y',alpha=.16)
        axes[0].set_ylabel('Mean difference: elapsed ns / (n + m)')
        low,high=min(phase_extents),max(phase_extents)
        padding=max((high-low)*.05,1e-6)
        axes[0].set_ylim(low-padding,high+padding)
        handles=[Patch(facecolor=c,label=label) for c,label in zip(GROUP_COLORS,GROUP_LABELS)]
        handles.append(Line2D([0],[0],marker='D',ls='',color='#24303a',label='Total difference'))
        fig.subplots_adjust(left=.06,right=.98,top=.78,bottom=.34,wspace=.15)
        fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.14),ncol=3,frameon=False,fontsize=9)
        fig.text(.5,.035,'Signed phase contributions add exactly to the net diamond before float plotting; all phases remain in the exported CSV.\n'
                 'G1: 19000013; G2: 19000043. Three calls per policy; both construction scopes are included.\n'
                 'Times are not halved by scope count. Descriptive phase timing, not a hardware cause.\n'
                 'G1 ascends and G2 descends: graph seed and size order are confounded.',
                 ha='center',fontsize=9.2,linespacing=1.5)
        save(fig,'phase-contributions')
    return matplotlib.__version__


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing',required=True,type=Path,help='Completed timing-analysis directory')
    parser.add_argument('--phase',type=Path,help='Completed phase-analysis directory')
    parser.add_argument('--control',type=Path,help='Completed control-analysis directory')
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    bound={};status=dict(schema='kkt_prefix_figures_v1',validation='running',native_execution=False,
        rows_removed=0,rows_adjusted=0,visual_review='pending',input_sha256=bound,invocation=sys.argv,
        fit_note='Custom through-origin N/Nlog2N fits on all four screen sizes (two control sizes), not Google Benchmark.',
        phase_note='Signed mean-time attribution; both lca_build scopes retained, durations not divided by entry counts; no causal hardware claim.')
    try:
        for path in (Path(__file__),HERE/'PLOTS.md',HERE/'test_plot_results.py',HERE/'run.py',HERE/'analyze.py'):read(path,bound)
        runner=module('prefix_figure_runner',HERE/'run.py');arithmetic=module('prefix_figure_arithmetic',HERE/'analyze.py')
        data={mode:load_analysis(folder.resolve(),mode,bound,runner,arithmetic)
              for mode,folder in (('timing',args.timing),('phase',args.phase),('control',args.control)) if folder is not None}
        require(len({x['build_sha256'] for x in data.values()})==1,'plot captures use different builds')
        for mode,value in data.items():
            for name,rows in value['tables'].items():(output/(mode+'-'+name+'.csv')).write_text(csv_text(rows))
        grouped=phase_groups(data['phase']['tables']['phase_deltas']) if 'phase' in data else []
        if grouped:(output/'phase-grouped-points.csv').write_text(csv_text(grouped))
        status['matplotlib_version']=render(data,grouped,output)
        runner.base.recheck(bound)
        status.update(validation='pass',analyses={mode:value['analysis'] for mode,value in data.items()},
                      tables={mode:{name:len(rows) for name,rows in value['tables'].items()} for mode,value in data.items()})
    except BaseException as error:
        status.update(validation='failed',error=repr(error));raise
    finally:
        status['output_sha256']={p.name:sha(p) for p in output.iterdir() if p.is_file()}
        (output/'figures.json').write_text(json.dumps(status,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':main()
