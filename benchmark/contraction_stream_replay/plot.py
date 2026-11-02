"""Render one COMPLETE seven-size stream-replay analysis. No native launch or new fit.

Root only after captures close:
  /Users/random_person/.venvs/py314/bin/python benchmark/contraction_stream_replay/plot.py \
    --analysis /absolute/completed/analysis.json --output /absolute/fresh/figures
Run separately for forward/reverse; campaigns and seeds are never pooled.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random')
TITLES=('Hierarchy','Shuffled weights','Random')
SIZES=tuple(2**power for power in range(14,21))
SEEDS=(19000013,19000043)
KERNELS=('map_only','stream')
NAMES=('Mapped component checksum','Sequential component stream · no-map control')
COLORS=('#2166a5','#d57824')
ANALYZER_SHA='ea9503b7828e5d1cbda574c6694700a5911279e44e2f4e99376923e570a6190f'
OUTPUTS={'calls.csv','aggregates.csv','comparisons.csv','round_comparisons.csv','metadata.json'}
BOUND={}


def need(ok,why):
    if not ok:raise ValueError(why)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bind(path,expected=None):
    path=Path(path).resolve();digest=sha(path)
    need(expected is None or digest==expected,'input hash drift: '+str(path))
    need(str(path) not in BOUND or BOUND[str(path)]==digest,'inconsistent input')
    BOUND[str(path)]=digest


def read_json(path):
    def unique(pairs):
        out={}
        for key,value in pairs:
            need(key not in out,'duplicate JSON key');out[key]=value
        return out
    return json.loads(path.read_text(),object_pairs_hook=unique,
        parse_constant=lambda value:(_ for _ in ()).throw(ValueError(value)))


def read_csv(path):
    with path.open(newline='') as stream:
        reader=csv.DictReader(stream);need(reader.fieldnames and len(set(reader.fieldnames))==len(reader.fieldnames),'CSV header')
        rows=list(reader)
    need(all(None not in row and None not in row.values() for row in rows),'CSV width');return rows


def exact(row,name):
    value=Fraction(row[name+'_exact']);number=float(row[name])
    need(math.isfinite(number) and math.isclose(number,float(value),rel_tol=1e-12,abs_tol=1e-12),'exact/float join '+name)
    return value


def key(row):return row['family'],int(row['n']),int(row['graph_seed']),row['kernel'],row['mode']


def load(path):
    bind(path);info=read_json(path)
    need(info['schema']=='contraction_stream_analysis_v1' and info['validation']=='pass' and
         info['timing_quality']=='observations_accepted' and info['campaign_order'] in ('forward','reverse'),'complete accepted analysis')
    expected={'children':42,'calls':840,'warmups':168,'measured_calls':672,'aggregates':168,'comparisons':168,'round_comparisons':840,'historical_identity_joins':18,'new_native_oracle_inputs':24}
    need(all(info[k]==v for k,v in expected.items()) and info['analysis_source_sha256']==ANALYZER_SHA,'source/full matrix')
    analyzer=Path(__file__).resolve().parent/'analyze.py';bind(analyzer,ANALYZER_SHA)
    need(info['input_sha256'].get(str(analyzer))==ANALYZER_SHA and set(info['output_sha256'])==OUTPUTS,'analyzer/export join')
    for name,digest in info['output_sha256'].items():bind(path.parent/name,digest)
    calls=read_csv(path.parent/'calls.csv');aggregate_rows=read_csv(path.parent/'aggregates.csv')
    comparisons=read_csv(path.parent/'comparisons.csv');rounds=read_csv(path.parent/'round_comparisons.csv')
    need((len(calls),len(aggregate_rows),len(comparisons),len(rounds))==(840,168,168,840),'retained table counts')
    domain={(f,n,s,k,m) for f in FAMILIES for n in SIZES for s in SEEDS for k in KERNELS for m in ('dense','padded')}
    groups={}
    for row in calls:
        k=key(row);r=int(row['round'])
        need(k in domain and r in (-1,0,1,2,3) and row['warmup']==str(r<0),'call domain')
        need(r not in groups.setdefault(k,{}),'duplicate round');groups[k][r]=row
    need(set(groups)==domain and all(set(v)=={-1,0,1,2,3} for v in groups.values()),'all rounds/arms retained')
    aggregates={key(row):row for row in aggregate_rows};need(len(aggregates)==168 and set(aggregates)==domain,'complete aggregate domain')
    for k,row in aggregates.items():
        f,n,s,kernel,mode=k;m=n*(16 if f=='gnm_random' else 32)
        measured=[groups[k][r] for r in range(4)]
        need(int(row['m'])==m and int(row['measured_calls'])==4 and int(row['natural_edge_visits'])==4*m and
             int(row['cpu_ns'])==sum(int(x['cpu_ns']) for x in measured),'coherent CPU sum')
        mean=exact(row,'cpu_ns_per_edge');lo=exact(row,'cpu_ns_per_edge_min');hi=exact(row,'cpu_ns_per_edge_max')
        values=[Fraction(int(x['cpu_ns']),m) for x in measured]
        need(mean==Fraction(int(row['cpu_ns']),4*m) and lo==min(values) and hi==max(values) and 0<lo<=mean<=hi and
             int(row['cpu_ns_per_edge_defined_calls'])==4,'four-call mean/range')
        need(row['decoded_semantic_control']==str(kernel=='stream') and row['timed_map_reads_present']==str(kernel!='stream'),
             'stream control labels')
    pairs={};round_pairs={}
    expected_contrasts=set()
    for f in FAMILIES:
        for n in SIZES:
            for seed in SEEDS:
                for kernel in KERNELS:expected_contrasts.add((f,n,seed,'padded_over_dense',kernel,'dense',kernel,'padded'))
                for mode in ('dense','padded'):
                    expected_contrasts.add((f,n,seed,'stream_over_map_only','map_only',mode,'stream',mode))
    def contrast(row):return (row['family'],int(row['n']),int(row['graph_seed']),row['comparison'],row['reference_kernel'],row['reference_mode'],row['candidate_kernel'],row['candidate_mode'])
    need(len({contrast(r) for r in comparisons})==168 and {contrast(r) for r in comparisons}==expected_contrasts,'all contrasts retained')
    need(len({(contrast(r),int(r['round'])) for r in rounds})==840 and
         {(contrast(r),int(r['round'])) for r in rounds}=={(c,r) for c in expected_contrasts for r in (-1,0,1,2,3)},'all round contrasts retained')
    for row in comparisons:
        if row['comparison']!='padded_over_dense':continue
        f,n,seed,_,ref,rm,candidate,cm=contrast(row);need(ref==candidate and (rm,cm)==('dense','padded'),'placement orientation')
        k=(f,n,seed,ref);value=exact(row,'candidate_over_reference_cpu_ns_per_edge')
        need(value==exact(aggregates[k+('padded',)],'cpu_ns_per_edge')/exact(aggregates[k+('dense',)],'cpu_ns_per_edge'),'coherent placement ratio')
        need(row['duplicated_stream_control']==str(ref=='stream'),'negative control label');pairs[k]=value
    for row in rounds:
        if row['comparison']!='padded_over_dense':continue
        f,n,seed,_,kernel,rm,candidate,cm=contrast(row);r=int(row['round'])
        need(row['warmup']==str(r<0),'round comparison warmup')
        value=exact(row,'candidate_over_reference_cpu_ns_per_edge')
        need(value==Fraction(int(groups[(f,n,seed,kernel,'padded')][r]['cpu_ns']),int(groups[(f,n,seed,kernel,'dense')][r]['cpu_ns'])),
             'individual paired-round ratio')
        round_pairs.setdefault((f,n,seed,kernel),{})[r]=value
    need(len(pairs)==len(round_pairs)==84,'84 placement curve points')
    plotted=[]
    for f in FAMILIES:
        for kernel in KERNELS:
            for seed in SEEDS:
                for n in SIZES:
                    row=aggregates[(f,n,seed,kernel,'dense')];values=[round_pairs[(f,n,seed,kernel)][r] for r in range(4)]
                    plotted.append(dict(family=f,n=n,graph_seed=seed,kernel=kernel,stream_negative_control=kernel=='stream',
                        edge_payload_bytes=int(row['m'])*16,dense_map_payload_bytes=4*n,padded_map_span_bytes=4*(16*(n-1)+1),
                        dense_cpu_ns_per_edge=float(exact(row,'cpu_ns_per_edge')),dense_cpu_min=float(exact(row,'cpu_ns_per_edge_min')),
                        dense_cpu_max=float(exact(row,'cpu_ns_per_edge_max')),padded_over_dense_cpu=float(pairs[(f,n,seed,kernel)]),
                        padded_over_dense_round_min=float(min(values)),padded_over_dense_round_max=float(max(values))))
    return info,plotted


def render(out,info,points):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    paper='#fcfbf8'
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,
        'axes.titleweight':'bold','figure.facecolor':paper,'axes.facecolor':paper,'savefig.facecolor':paper,'svg.fonttype':'none','pdf.fonttype':42})
    outputs=[]
    for ratio in (False,True):
        value='padded_over_dense_cpu' if ratio else 'dense_cpu_ns_per_edge'
        low='padded_over_dense_round_min' if ratio else 'dense_cpu_min'
        high='padded_over_dense_round_max' if ratio else 'dense_cpu_max'
        title='Map placement sensitivity and the no-map control' if ratio else 'Mapped gathers versus a sequential component stream'
        ylabel='CPU cost ratio · padded / dense' if ratio else 'Process CPU time per original edge (ns / edge)'
        name='stream-placement-ratios' if ratio else 'stream-dense-cpu'
        fig,axes=plt.subplots(1,3,figsize=(16.4,7.8),sharey=True)
        fig.subplots_adjust(left=.07,right=.985,top=.68,bottom=.24,wspace=.13)
        ymax=max(p[high] for p in points)*1.08
        if ratio:ymax=max(ymax,1.15)
        for ax,family,family_title in zip(axes,FAMILIES,TITLES):
            for k,kernel in enumerate(KERNELS):
                for s,seed in enumerate(SEEDS):
                    data=[p for p in points if p['family']==family and p['kernel']==kernel and p['graph_seed']==seed]
                    need([p['n'] for p in data]==list(SIZES),'plot order')
                    xs=[p['n'] for p in data]
                    ax.fill_between(xs,[p[low] for p in data],[p[high] for p in data],color=COLORS[k],alpha=.07,lw=0)
                    ax.vlines(xs,[p[low] for p in data],[p[high] for p in data],color=COLORS[k],alpha=.3,lw=.8)
                    ax.plot(xs,[p[value] for p in data],color=COLORS[k],ls='-' if s==0 else '--',marker='o' if s==0 else '^',lw=1.7,ms=4)
            if ratio:ax.axhline(1,color='#555555',lw=1,ls=':',zorder=0)
            ax.set_xscale('log',base=2);ax.set_xticks(SIZES,['16K','32K','64K','128K','256K','512K','1M']);ax.set_ylim(0,ymax)
            ax.set_xlabel('Original vertices n');ax.set_title(family_title,pad=57)
            edge_factor=(16 if family=='gnm_random' else 32)*16/(2**20)
            upper=ax.secondary_xaxis('top',functions=(lambda x,f=edge_factor:x*f,lambda x,f=edge_factor:x/f))
            upper.set_xticks([n*edge_factor for n in SIZES],[str(int(n*edge_factor)) for n in SIZES])
            upper.set_xlabel('Edge payload (MiB)',labelpad=7);upper.tick_params(labelsize=8)
            ax.tick_params(axis='x',labelsize=9)
            ax.grid(axis='y',lw=.6,alpha=.4,color='#aaa69f');ax.set_axisbelow(True)
        axes[0].set_ylabel(ylabel)
        handles=[Line2D([],[],color=COLORS[i],lw=2,label=NAMES[i]) for i in range(2)]
        handles += [Line2D([],[],color='#555555',ls='-',marker='o',label='G1 · 19000013'),Line2D([],[],color='#555555',ls='--',marker='^',label='G2 · 19000043')]
        fig.suptitle(title,x=.07,y=.965,ha='left',fontsize=20)
        fig.text(.07,.912,f'First/root contraction only · {info["campaign_order"]} campaign · all 42 inputs and seven dyadic sizes, four measured calls per arm',color='#444444')
        fig.legend(handles=handles,ncol=2,loc='upper left',bbox_to_anchor=(.065,.89),frameon=False,fontsize=9.5,columnspacing=2.4)
        if ratio:
            footer='Lines: ratios of coherent four-call CPU/edge totals. Bands/whiskers: observed paired-round min–max; not confidence intervals. Parity = 1.\nStream is a no-map negative control: dense/padded labels change preparation history, but the timed Edge payload is identical.\nEvery family, seed and size is retained. Placement also changes page/indexing effects; arm timings are not additive latency components.'
        else:
            footer='Lines: coherent four-call CPU time / natural edge count m. Bands/whiskers: observed four-call min–max; not confidence intervals.\nBoth kernels use one fixed Edge/map/degree allocation set and 16-byte Edge stride; encoding, decoding and zeroing are outside timing.\nShared linear y scale; no seed/campaign pooling. Separate dependency graphs are diagnostic controls, not full-solver improvements.'
        footer+='\nDense-map KiB (left→right): 64, 128, 256, 512, 1024, 2048, 4096. Padded span ≈1–64 MiB. Upper axes: Edge payload, not transfers.'
        fig.text(.07,.135,footer,fontsize=9,color='#444444',va='top',linespacing=1.5)
        for extension in ('png','svg','pdf'):
            path=out/(name+'.'+extension);fig.savefig(path,dpi=200,facecolor=paper);outputs.append(path.name)
        plt.close(fig)
    return outputs,matplotlib.__version__


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--analysis',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();analysis=args.analysis.resolve();out=args.output.resolve()
    need(analysis.name=='analysis.json' and analysis.is_file() and not out.exists(),'completed analysis / fresh output required')
    bind(__file__);info,points=load(analysis)
    for path,digest in BOUND.items():need(sha(path)==digest,'input changed before render')
    out.mkdir(parents=True)
    with (out/'plot_data.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(points[0]),lineterminator='\n');writer.writeheader();writer.writerows(points)
    outputs,version=render(out,info,points);outputs+=['plot_data.csv']
    for path,digest in BOUND.items():need(sha(path)==digest,'input changed during render')
    result=dict(schema='contraction_stream_plots_v1',validation='pass',analysis=str(analysis),campaign_order=info['campaign_order'],
        input_sha256=BOUND,output_sha256={name:sha(out/name) for name in outputs},matplotlib_version=version,points_per_figure=84,
        curves_per_figure=12,new_fits=False,campaigns_pooled=False,rendered_images_visually_reviewed=False,
        scope='Two separately rendered views of one closed campaign. All families/sizes/kernels/seeds and observed four-round ranges retained; no CI or additive latency claim.')
    (out/'render.json').write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print(json.dumps({'validation':'pass','campaign_order':info['campaign_order'],'points_per_figure':84}))


if __name__=='__main__':main()
