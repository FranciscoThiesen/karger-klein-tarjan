"""A synthetic counterexample to reading an empirical fit as an asymptotic proof.

No KKT measurements, benchmarks, native solvers, or hardware parameters are used.
"""
from fractions import Fraction
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math

THRESHOLD = 65536
MODELS = ('1', 'log2N', 'N', 'Nlog2N', 'N2', 'N3')
SOURCE = 'https://github.com/google/benchmark/blob/73d4d5e8d6d449fc8663765a42aa8aeeee844489/src/complexity.cc'


def basis(name, exponent):
    n = 1 << exponent
    return {'1': 1, 'log2N': exponent, 'N': n, 'Nlog2N': n*exponent,
            'N2': n*n, 'N3': n*n*n}[name]


def duration(n):
    return n + 2*max(0, n-THRESHOLD)


def score(name, last_exponent):
    exponents = range(10, last_exponent+1)
    g = [basis(name, e) for e in exponents]
    t = [duration(1 << e) for e in exponents]
    coefficient = Fraction(sum(a*b for a,b in zip(g,t)), sum(a*a for a in g))
    sse = sum((Fraction(y)-coefficient*x)**2 for x,y in zip(g,t))
    squared_rms = sse / len(t) / Fraction(sum(t),len(t))**2
    return dict(model=name, maximum_N=1 << last_exponent, observations=len(t),
                coefficient_numerator=coefficient.numerator,
                coefficient_denominator=coefficient.denominator,
                sse_numerator=sse.numerator, sse_denominator=sse.denominator,
                normalized_rms=math.sqrt(float(squared_rms)))


def write_csv(path, rows):
    with path.open('x', newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--render',action='store_true')
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    points=[dict(N=1 << e, synthetic_T=duration(1 << e),
                 synthetic_T_per_N=float(Fraction(duration(1 << e),1 << e)))
            for e in range(10,25)]
    assert all(p['N'] <= p['synthetic_T'] <= 3*p['N'] for p in points)
    fits=[score(model,last) for last in range(20,25) for model in MODELS]
    choices=[dict(maximum_N=1 << last,
                  selected_model=min((r for r in fits if r['maximum_N']==1 << last),
                                     key=lambda r:r['normalized_rms'])['model'])
             for last in range(20,25)]
    write_csv(args.output/'synthetic-points.csv',points)
    write_csv(args.output/'all-six-model-scores.csv',fits)
    write_csv(args.output/'choices.csv',choices)
    if args.render:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,
            'axes.spines.top':False,'axes.spines.right':False,
            'figure.facecolor':'#fcfbf8','axes.facecolor':'#fcfbf8',
            'savefig.facecolor':'#fcfbf8','text.color':'#24303a',
            'axes.labelcolor':'#24303a','svg.hashsalt':'bounded-linear-cost-demo'})
        fig,axes=plt.subplots(1,2,figsize=(13,6))
        fig.subplots_adjust(left=.08,right=.97,top=.72,bottom=.27,wspace=.3)
        fig.suptitle('Linear time, an N log N fit',x=.08,y=.96,
                     ha='left',fontsize=22,weight=700)
        fig.text(.08,.86,'Synthetic illustration — not KKT measurements or a hardware model',
                 fontsize=12,color='#58636b')
        ax=axes[0];xs=[p['N'] for p in points]
        ax.axvspan(2**10,2**20,color='#dceced',alpha=.8)
        ax.plot(xs,[p['synthetic_T_per_N'] for p in points],color='#007e87',marker='o')
        ax.axhline(3,color='#58636b',ls='--',lw=1)
        ax.set_xscale('log',base=2);ax.set_xticks([2**10,2**16,2**20,2**24],['1K','64K','1M','16M'])
        ax.set_ylim(.8,3.25);ax.set_ylabel('Synthetic cost per item, T / N');ax.set_xlabel('Abstract input size N')
        ax.set_title('Always between N and 3N',loc='left')
        ax.text(2**10*1.1,3.08,'Upper bound: 3',fontsize=10)
        ax.grid(alpha=.18)
        ax=axes[1]
        for model,color,label in [('N','#007e87','N'),('Nlog2N','#b35d23','N log₂ N')]:
            rows=[r for r in fits if r['model']==model]
            ax.plot([r['maximum_N'] for r in rows],[100*r['normalized_rms'] for r in rows],
                    marker='o',color=color,label=label)
        ax.set_xscale('log',base=2);ax.set_xticks([2**e for e in range(20,25)],['1M','2M','4M','8M','16M'])
        ax.set_xlabel('Largest N included; every fit starts at 1K')
        ax.set_ylabel('Normalized RMS error (%)');ax.set_ylim(bottom=0)
        ax.set_title('The fitted name changes with the range',loc='left');ax.legend(frameon=False)
        ax.grid(alpha=.18)
        fig.text(.08,.145,'T(N) = N + 2 max(0, N − 65,536). The formula is Θ(N) for all positive N.',fontsize=11)
        fig.text(.08,.065,'Through-origin least squares, normalized as Google Benchmark v1.5.2. All six model scores are retained.\n'
                 'The constant 65,536 and multiplier 2 are illustrative; neither was inferred from the KKT data.',
                 fontsize=9.5,linespacing=1.5)
        for suffix in ('png','svg'):fig.savefig(args.output/('bounded-linear-cost.'+suffix),dpi=180)
        plt.close(fig)
    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.output.iterdir() if p.is_file()}
    (args.output/'manifest.json').write_text(json.dumps(dict(schema='bounded_linear_cost_illustration_v1',
        scope='synthetic arithmetic only; not an actual Google Benchmark run or KKT observation',
        formula='N + 2*max(0,N-65536)',proof='N <= T(N) <= 3N for every positive N',
        fitting_rule_source=SOURCE,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        model_choices=choices,files=files,rendered=args.render,visual_qa='pending' if args.render else 'not rendered'),indent=2)+'\n')
    print(json.dumps(choices))


if __name__=='__main__':
    main()
