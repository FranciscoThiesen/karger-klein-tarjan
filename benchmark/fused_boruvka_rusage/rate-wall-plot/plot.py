#!/usr/bin/env python3
"""Plot complete capture01 counted-rate chronology and every paired wall ratio."""
import argparse,csv,hashlib,io,json
from fractions import Fraction as F
from pathlib import Path
ANALYSIS=Path('/private/tmp/kkt-fused-boruvka-rusage-analysis01/analysis.json')
ANALYSIS_SHA='4e9c0df6934ca45a9d6811abe1b48fb2ebcdbaee176d8f1cce7db8119b469429'
AUDIT=Path('/private/tmp/kkt-fused-boruvka-rusage-result-audit01/AUDIT.json')
AUDIT_SHA='1d78841ccd21a2d27627b258e442b890651abf37d308afc269ac481e1f7504e7'
FAMILIES=('leaf_hierarchy4','leaf_shuffled4','gnm_random');SEEDS=(19000013,19000043);SIZES=(1024,16384,262144,1048576)
LABELS=('Hierarchy','Shuffled','Random');BOUND={}
def need(x,why):
    if not x:raise ValueError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p,h=None):
    p=Path(p).resolve();b=p.read_bytes();d=hashlib.sha256(b).hexdigest();need(h is None or d==h,'hash '+str(p));need(str(p) not in BOUND or BOUND[str(p)]==d,'input drift');BOUND[str(p)]=d;return b

def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--output',type=Path,required=True);args=cli.parse_args()
    for p,h in {'/private/tmp/kkt-fused-boruvka-sleep-evidence01/PROVENANCE.json': '60fd228d1ec39a20263c68913f1122de1d4fcf868ea5873007727a2f24c59ece', '/private/tmp/kkt-fused-boruvka-sleep-evidence01/pmset-sleep-events.txt': '462248775ab72848cf04e42590fc0ab2c4fd478ca2162c9d755011f77c81a3ff', '/private/tmp/kkt-fused-boruvka-sleep-evidence01/pmset.stderr': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'}.items():read(p,h)
    read(__file__);info=json.loads(read(ANALYSIS,ANALYSIS_SHA));audit=json.loads(read(AUDIT,AUDIT_SHA))
    need(info['validation']==audit['validation']=='pass' and audit['cells_checked']==27000 and audit['input_sha256'][str(ANALYSIS)]==ANALYSIS_SHA,'completed independent audit')
    need(info['schema']=='kkt_fused_boruvka_rusage_arithmetic_v1' and info['table_rows']==dict(calls=144,cases=48,pairs=24,adjacent=36,endpoints=24),'complete matrix')
    need(info['candidate_policy']=='fused' and info['reference_policy']=='fresh_composed_prefix031','baseline')
    def rows(name):
        need(audit['tables'][name]['sha256']==info['output_sha256'][name+'.csv'],'audit export join');return list(csv.DictReader(io.StringIO(read(ANALYSIS.parent/(name+'.csv'),info['output_sha256'][name+'.csv']).decode())))
    cases=sorted(rows('cases'),key=lambda r:int(r['launch_index']));pairs=rows('pairs')
    need(len(cases)==48 and [int(r['launch_index']) for r in cases]==list(range(48)),'all chronological children')
    expected={(f,g,n) for f in FAMILIES for g in SEEDS for n in SIZES}
    need(len(pairs)==24 and {(r['family'],int(r['graph_seed']),int(r['n'])) for r in pairs}==expected,'all paired cases')
    need({(r['policy'],r['family'],int(r['graph_seed']),int(r['n'])) for r in cases}=={(p,*k) for p in ('reference','fused') for k in expected},'all policy cases')
    pairs.sort(key=lambda r:(FAMILIES.index(r['family']),SEEDS.index(int(r['graph_seed'])),int(r['n'])))
    exact=[];rate=[]
    for r in cases:
        C,CPU=int(r['sum_cycles']),int(r['sum_cpu_ns']);need(C>0 and CPU>0 and r['measured_calls']=='2' and r['excluded_warmup_calls']=='1','positive coherent totals')
        all_p=(int(r['sum_pinstructions'])==int(r['sum_instructions']) and int(r['sum_pcycles'])==C and int(r['sum_user_ptime_mach'])+int(r['sum_system_ptime_mach'])==int(r['sum_user_time_mach'])+int(r['sum_system_time_mach']))
        value=F(C,CPU);rate.append((r,value,all_p));exact.append(dict(panel='chronology',policy=r['policy'],launch_index=r['launch_index'],family=r['family'],graph_seed=r['graph_seed'],n=r['n'],cycles=C,cpu_ns=CPU,all_P_totals=all_p,counted_cycles_per_cpu_ns_exact=str(value),fused_over_reference_wall_exact=''))
    wall=[]
    for r in pairs:
        value=F(r['fused_over_reference_coherent_wall_ns_per_N_exact']);need(value>0,'positive wall ratio');wall.append(value);exact.append(dict(panel='wall_ratios',policy='fused/reference',launch_index='',family=r['family'],graph_seed=r['graph_seed'],n=r['n'],cycles='',cpu_ns='',all_P_totals='',counted_cycles_per_cpu_ns_exact='',fused_over_reference_wall_exact=str(value)))
    # Matplotlib is loaded only when root executes this rendering command.
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.size':10,'svg.fonttype':'none','pdf.fonttype':42})
    fig,(ax,bx)=plt.subplots(1,2,figsize=(14.4,9.0),gridspec_kw={'width_ratios':[1.2,1]})
    colors={'reference':'#0072B2','fused':'#D55E00'}
    ax.plot([int(r['launch_index']) for r,v,p in rate],[float(v) for r,v,p in rate],color='#b0b0b0',lw=.7,zorder=1)
    for r,v,all_p in rate:ax.scatter(int(r['launch_index']),float(v),color=colors[r['policy']],marker='o' if all_p else 'x',s=35,zorder=3)
    ax.set(xlabel='Process launch index (zero-based; all 48 children)',ylabel='Counted cycles / original CPU nanosecond',title='Counter/time chronology: two measured calls per process',xlim=(-1,48),ylim=(0,max(float(v) for r,v,p in rate)*1.12))
    ax.grid(alpha=.22);ax.axvline(24.5,color='#777777',lw=.8,ls='--')
    ax.legend(handles=[Line2D([],[],marker='o',ls='',color=colors[p],label=p) for p in colors]+[Line2D([],[],marker='o',ls='',color='#444444',label='P totals equal overall I, C and time'),Line2D([],[],marker='x',ls='',color='#444444',label='At least one P subset differs')],loc='lower left',fontsize=9)
    for i,(r,v) in enumerate(zip(pairs,wall)):bx.scatter(float(v),i,color='#009E73' if v<1 else '#CC3311',s=35);bx.text(float(v)+.025,i,f'{float(v):.3f}',va='center',fontsize=8)
    names=[f"{LABELS[FAMILIES.index(r['family'])]} G{SEEDS.index(int(r['graph_seed']))+1} / {int(r['n']):,}" for r in pairs]
    bx.set_yticks(range(24),names);bx.invert_yaxis();bx.axvline(1,color='#777777',lw=1,ls='--');bx.set(xlabel='Fused / fresh selected031 reference wall time',title='All 24 wall ratios; lower is lower',xlim=(0,max(float(v) for v in wall)+.25));bx.grid(axis='x',alpha=.22)
    fig.suptitle('Fusion capture01: counter/time discontinuity and retained clock losses',fontsize=16,y=.97)
    fig.text(.5,.045,'Diagnostic on Apple M3 Max; assertions enabled; host quietness unverified. No causal frequency or cache inference.\nP subsets describe task-wide counters, not pinned execution. Warmups remain in the raw archive; displayed process totals exclude them.\nThe wall panel retains the 1.93× observation. Capture02 is a separate full repeat: timing quality REJECTED by confirmed thermal sleep; no pooling.',ha='center',va='bottom',fontsize=9)
    fig.subplots_adjust(left=.075,right=.97,bottom=.16,top=.89,wspace=.5)
    args.output=args.output.resolve();args.output.mkdir(parents=True,exist_ok=False)
    with (args.output/'diagnostic-data.csv').open('x',newline='') as f:w=csv.DictWriter(f,fieldnames=list(exact[0]));w.writeheader();w.writerows(exact)
    for ext in ('png','svg','pdf'):fig.savefig(args.output/('chronology-wall.'+ext),dpi=180)
    plt.close(fig)
    for p,h in BOUND.items():need(sha(p)==h,'final input drift')
    result=dict(schema='kkt_fused_boruvka_rate_wall_plot_v1',validation='rendered_pending_visual_review',input_sha256=BOUND,processes=48,paired_cases=24,plotted_values=72,output_sha256={p.name:sha(p) for p in args.output.iterdir() if p.is_file()},interpretation='Counted cycles per original CPU nanosecond, not a direct frequency measurement; all losses retained')
    with (args.output/'render.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result))
if __name__=='__main__':main()
