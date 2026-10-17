#!/usr/bin/env python3
"""One descriptive-fit figure; completed audited exports only, no native work."""
import argparse
import csv
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path

ANALYSIS_SHA = '26cb4ffd069a885810410e6e3f5259833a879f2e3af2cadf403387c6d91e2e02'
REVIEW = Path('/private/tmp/kkt-prefix-retired-fit-review01/REVIEW.json')
REVIEW_SHA = 'df1c3ab6ac14f824a6660390d83b2773585b61bc5b1a3fa21b9fdc626e83978c'
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
METRICS = ('instructions', 'cycles', 'cpu_ns', 'wall_ns')
MODELS = ('(1)', 'lgN', 'N', 'NlgN', 'N^2', 'N^3')
RANGES = ('1K_to_1M', '16K_to_1M')
AGGREGATIONS = ('measured_calls', 'size_mean')
DISPLAY = {'leaf_hierarchy4':'Hierarchy', 'leaf_shuffled4':'Shuffled weights', 'gnm_random':'Random'}
COLORS = {'N':'#2166AC', 'NlgN':'#D55E00'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path, bound, expected=None):
    path = Path(path).resolve()
    data = path.read_bytes()
    value = hashlib.sha256(data).hexdigest()
    require(expected is None or value == expected, 'hash mismatch: '+str(path))
    require(str(path) not in bound or bound[str(path)] == value, 'input drift')
    bound[str(path)] = value
    return data


def strict_json(data):
    def pairs(items):
        result = {}
        for k,v in items:
            require(k not in result, 'duplicate JSON key')
            result[k] = v
        return result
    def invalid(value):
        raise ValueError('nonfinite JSON: '+value)
    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid)


def table(path, bound, expected):
    reader = csv.DictReader(io.StringIO(read(path,bound,expected).decode()))
    require(reader.fieldnames and len(reader.fieldnames)==len(set(reader.fieldnames)), 'duplicate CSV column')
    result = list(reader)
    require(all(None not in r and None not in r.values() for r in result), 'malformed CSV')
    return result


def load(analysis):
    bound = {}
    read(__file__,bound)
    read(Path(__file__).with_name('README.md'),bound)
    info = strict_json(read(analysis,bound,ANALYSIS_SHA))
    proof = strict_json(read(REVIEW,bound,REVIEW_SHA))
    require(info['schema']=='kkt_prefix_retired_descriptive_fits_v1' and info['validation']=='pass'
            and proof['validation']=='pass', 'incomplete descriptive analysis/review')
    require(proof['input_sha256'][str(analysis.resolve())]==ANALYSIS_SHA, 'review/analysis identity')
    require(info['actual_google_execution'] is False and info['raw_calls_checked']==72
            and info['measured_calls']==48 and info['warmups_retained_but_not_fitted']==24, 'analysis scope')
    fits = table(analysis.parent/'fits.csv',bound,info['output_sha256']['fits.csv'])
    choices = table(analysis.parent/'choices.csv',bound,info['output_sha256']['choices.csv'])
    expected = {(f,g,r,a,m) for f in FAMILIES for g in SEEDS for r in RANGES for a in AGGREGATIONS for m in METRICS}
    indexed = {}
    for row in fits:
        group = row['family'],int(row['graph_seed']),row['interval'],row['aggregation'],row['metric']
        key = group+(row['model'],)
        require(group in expected and row['model'] in MODELS and key not in indexed, 'fit identity')
        require(row['size_order']==('ascending' if group[1]==SEEDS[0] else 'descending'), 'seed/order identity')
        sizes = 4 if group[2]=='1K_to_1M' else 3
        require(int(row['distinct_sizes'])==sizes and int(row['observations'])==sizes*(2 if group[3]=='measured_calls' else 1), 'fit observation count')
        require(all(math.isfinite(float(row[k])) and float(row[k])>=0 for k in ('coefficient','sse','normalized_rms','normalized_rms_percent')), 'nonfinite/negative fit')
        require(math.isclose(float(row['normalized_rms_percent']),100*float(row['normalized_rms']),rel_tol=2e-15), 'RMS units')
        indexed[key] = row
    require(set(indexed)=={k+(m,) for k in expected for m in MODELS}, 'complete 576-fit matrix')
    seen = set()
    for row in choices:
        group = row['family'],int(row['graph_seed']),row['interval'],row['aggregation'],row['metric']
        require(group in expected and group not in seen, 'choice identity')
        seen.add(group)
        for model in MODELS:
            require(row[model+'_rms_percent']==indexed[group+(model,)]['normalized_rms_percent'], 'choice/fit RMS join')
        best = min(MODELS,key=lambda model:float(indexed[group+(model,)]['normalized_rms']))
        require(row['best_model']==best and row['best_normalized_rms_percent']==row[best+'_rms_percent'], 'model choice/tie order')
    require(seen==expected, 'complete 96-choice matrix')
    selected = []
    for metric in ('instructions','cycles'):
        for rank,(family,seed) in enumerate((f,g) for f in FAMILIES for g in SEEDS):
            for model in ('N','NlgN'):
                original = indexed[family,seed,'1K_to_1M','measured_calls',metric,model]
                selected.append(dict(row_rank=rank,label=DISPLAY[family]+' G'+str(SEEDS.index(seed)+1),
                                     **original,rms_percent_decimal_exact=str(Fraction(original['normalized_rms_percent']))))
    require(len(selected)==24, 'all six curves/two metrics/two models')
    return selected,bound


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--analysis',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    analysis = args.analysis.resolve()
    rows,bound = load(analysis)
    args.output.mkdir(exist_ok=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.ticker import MaxNLocator
    plt.rcParams.update({'font.size':10,'axes.titlesize':13,'axes.labelsize':10,
                         'svg.fonttype':'none','pdf.fonttype':42,'savefig.facecolor':'white'})
    fig,axes = plt.subplots(1,2,figsize=(12.8,6.8),sharey=True)
    fig.subplots_adjust(left=.14,right=.97,bottom=.27,top=.77,wspace=.32)
    labels = [DISPLAY[f]+' G'+str(SEEDS.index(g)+1) for f in FAMILIES for g in SEEDS]
    limits = {}
    for ax,metric,title in zip(axes,('instructions','cycles'),('Retired instructions','Counted cycles')):
        data = [r for r in rows if r['metric']==metric]
        maximum = max(float(r['normalized_rms_percent']) for r in data)
        limit = math.ceil(1.25*maximum)
        limits[metric] = [0,limit]
        for model,offset in (('N',-.17),('NlgN',.17)):
            for row in (r for r in data if r['model']==model):
                value = float(row['normalized_rms_percent']); y=int(row['row_rank'])+offset
                ax.barh(y,value,height=.29,color=COLORS[model],zorder=3)
                ax.annotate(f'{value:.4f}',(value,y),xytext=(5,0),textcoords='offset points',
                            ha='left',va='center',fontsize=9,color='#202020',clip_on=False)
        ax.set_title(title,pad=12,fontweight='bold')
        ax.set_xlim(0,limit)
        ax.set_yticks(range(6),labels)
        ax.tick_params(axis='y',labelleft=True,length=0,pad=7)
        ax.set_xlabel(f'Normalized RMS (%) · linear axis, 0–{limit}',labelpad=10)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5,integer=True))
        ax.grid(axis='x',color='#DDE2E7',linewidth=.7,zorder=0)
        ax.spines[['top','right','left']].set_visible(False)
        for y in (1.5,3.5): ax.axhline(y,color='#EDF0F2',linewidth=.8,zorder=0)
    axes[0].set_ylim(5.55,-.55)
    fig.suptitle('Instruction volume and execution cost fit differently',y=.965,fontsize=17,fontweight='bold')
    fig.text(.5,.91,'Selected experimental prefix KKT · assertions on · same six family/seed curves',ha='center',fontsize=11)
    fig.legend(handles=[Patch(color=COLORS['N'],label='N'),Patch(color=COLORS['NlgN'],label='N log₂ N')],
               loc='upper center',bbox_to_anchor=(.55,.875),ncol=2,frameon=False,fontsize=11)
    footer = (
        'Four sizes: 1K, 16K, 256K, 1M vertices; N = n + m. Eight measured calls per fit; warmups excluded.',
        'No-intercept, equal-weight fits of raw totals; RMS = √mean(residual²) / mean(observed). Panel x-ranges differ.',
        'Offline use of the frozen Google Benchmark formula; no new Google run. Host quietness unverified; no CI or causal claim.',
        'G1 ascends and G2 descends (seed/order confounded). CPU, wall, later-range and all six-model scores remain in the report CSVs.'
    )
    for y,text in zip((.155,.117,.079,.041),footer): fig.text(.5,y,text,ha='center',fontsize=9,color='#333333')
    with (args.output/'plotted.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    artifacts=['plotted.csv']
    for suffix in ('png','svg','pdf'):
        name='instructions-versus-cycles-fit.'+suffix
        fig.savefig(args.output/name,dpi=220)
        artifacts.append(name)
    plt.close(fig)
    for p,h in bound.items(): require(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,'final input drift: '+p)
    record={'schema':'kkt_prefix_retired_fit_figure_v1','validation':'rendered_pending_root_pixel_qa',
            'analysis':str(analysis),'input_sha256':bound,'matplotlib_version':matplotlib.__version__,
            'source_fit_rows_validated':576,'source_choice_rows_validated':96,'plotted_rows':24,
            'curves':6,'metrics':['instructions','cycles'],'models':['N','NlgN'],
            'interval':'1K_to_1M','aggregation':'measured_calls','axis_limits_rms_percent':limits,
            'source_values_preserved':'plotted.csv keeps exact decimal input cells and their Fraction interpretation',
            'error_bars':False,'new_google_execution':False,'native_execution':False,
            'output_sha256':{n:hashlib.sha256((args.output/n).read_bytes()).hexdigest() for n in artifacts}}
    (args.output/'render.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({'output':str(args.output.resolve()),'validation':record['validation'],'plotted_rows':24}))


if __name__=='__main__': main()
