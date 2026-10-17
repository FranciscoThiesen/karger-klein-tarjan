"""Independent scalar review; imports no demo, experiment, or plotting module."""
from pathlib import Path
from fractions import Fraction
import csv
import hashlib
import json
import math

SOURCE = Path('/tmp/kkt-bounded-cost-demo')
OUT = Path('/tmp/kkt-bounded-cost-demo-review')
GOOGLE = Path('/Users/random_person/Desktop/kkt-benchmark-dependencies/google-benchmark-v1.5.2-attempt04/src/complexity.cc')
PROOF = Path('/Users/random_person/Desktop/kkt-linear-scaling/.build/scaling-investigation/depth-google-build01/build.json')
MODELS = ('1', 'log2N', 'N', 'Nlog2N', 'N2', 'N3')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def rows(name, header):
    with (SOURCE/'arithmetic01'/name).open(newline='') as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == header, 'CSV header '+name)
        result = list(reader)
    require(all(set(row) == set(header) and all(value is not None for value in row.values())
                for row in result), 'CSV fields '+name)
    return result

def main():
    files = [SOURCE/'demo.py', SOURCE/'README.md', SOURCE/'PREPARATION.json',
             *sorted((SOURCE/'arithmetic01').iterdir()), GOOGLE, PROOF, Path(__file__)]
    bound = {str(p.resolve()): sha(p) for p in files}
    prep = json.loads((SOURCE/'PREPARATION.json').read_text())
    manifest = json.loads((SOURCE/'arithmetic01/manifest.json').read_text())
    require(all(sha(SOURCE/name) == h for name, h in prep['source_sha256'].items()), 'prepared source hash')
    require(sha(SOURCE/'arithmetic01/manifest.json') == prep['arithmetic_manifest_sha256'], 'arithmetic manifest hash')
    require(manifest['schema'] == 'bounded_linear_cost_illustration_v1' and manifest['rendered'] is False
            and manifest['visual_qa'] == 'not rendered', 'illustration scope/render status')
    require(set(manifest['files']) == {'synthetic-points.csv','all-six-model-scores.csv','choices.csv'}, 'complete output inventory')
    require(all(sha(SOURCE/'arithmetic01'/n) == h for n,h in manifest['files'].items()), 'original output drift')
    proof = json.loads(PROOF.read_text())
    require(proof['bound_sha256'][str(GOOGLE)] == sha(GOOGLE)
            == '4ed74169a0db8eed8948448e9f70ce0d60cfa832db4f0afc7bdf6ed448d72b09', 'pinned primary fitting source')
    points = rows('synthetic-points.csv', ['N','synthetic_T','synthetic_T_per_N'])
    require(len(points) == 15, 'all 15 synthetic points')
    expected = []
    for exponent, row in zip(range(10,25), points):
        n = 2**exponent
        t = n if n <= 65536 else 3*n-131072
        require(int(row['N']) == n and int(row['synthetic_T']) == t, 'synthetic formula/point order')
        require(float(row['synthetic_T_per_N']) == float(Fraction(t,n)) and n <= t <= 3*n, 'point ratio/bounds')
        expected.append((n,t))
    fit_rows = rows('all-six-model-scores.csv', ['model','maximum_N','observations',
                    'coefficient_numerator','coefficient_denominator','sse_numerator','sse_denominator','normalized_rms'])
    require(len(fit_rows) == 30, 'all 30 model/range rows')
    comparisons, choices, maximum_float_delta = [], [], 0.0
    for last in range(20,25):
        samples = expected[:last-9]
        t = [v for n,v in samples]
        scores = []
        for model_index, model in enumerate(MODELS):
            basis = []
            floating = []
            for n,_ in samples:
                e = n.bit_length()-1
                basis.append({'1':1,'log2N':e,'N':n,'Nlog2N':n*e,'N2':n*n,'N3':n*n*n}[model])
                # Mirror the primary source's floating curve definitions only as
                # a numerical check, not as a native-library execution claim.
                logn = 1.44269504088896340736*math.log(float(n))
                floating.append({'1':1.0,'log2N':logn,'N':float(n),'Nlog2N':n*logn,
                                 'N2':math.pow(n,2),'N3':math.pow(n,3)}[model])
            gt, gg = sum(g*y for g,y in zip(basis,t)), sum(g*g for g in basis)
            c = Fraction(gt,gg)
            sse = Fraction(sum(y*y for y in t))-Fraction(gt*gt,gg)
            normalized_squared = sse*len(t)/sum(t)**2
            rms = math.sqrt(float(normalized_squared))
            row = fit_rows[(last-20)*6+model_index]
            require(row['model'] == model and int(row['maximum_N']) == 2**last
                    and int(row['observations']) == len(t), 'complete model/range/order')
            require((int(row['coefficient_numerator']),int(row['coefficient_denominator']))
                    == (c.numerator,c.denominator), 'exact normal-equation coefficient')
            require((int(row['sse_numerator']),int(row['sse_denominator']))
                    == (sse.numerator,sse.denominator), 'exact expanded SSE')
            require(float(row['normalized_rms']) == rms, 'exact rational-to-float RMS')
            fc = sum(g*y for g,y in zip(floating,t))/sum(g*g for g in floating)
            fr = math.sqrt(sum((y-fc*g)**2 for g,y in zip(floating,t))/len(t))/(sum(t)/len(t))
            maximum_float_delta = max(maximum_float_delta, abs(fr-rms))
            require(math.isclose(fr,rms,rel_tol=2e-14,abs_tol=2e-15), 'floating fitting-rule agreement')
            scores.append((normalized_squared,model))
            comparisons.append(dict(model=model,maximum_N=2**last,normalized_rms=rms,
                                    floating_rule_rms=fr,coefficient=str(c),sse=str(sse)))
        winner=min(scores,key=lambda pair:pair[0])[1]
        ordered=sorted(scores,key=lambda pair:pair[0])
        require(ordered[0][0] < ordered[1][0], 'unique fit winner')
        choices.append(dict(maximum_N=2**last,selected_model=winner))
    actual_choices=rows('choices.csv',['maximum_N','selected_model'])
    require(actual_choices == [{k:str(v) for k,v in row.items()} for row in choices], 'choices CSV')
    require(choices == manifest['model_choices'] and [r['selected_model'] for r in choices]
            == ['Nlog2N','Nlog2N','N','N','N'], 'all six model choices')
    readme=(SOURCE/'README.md').read_text()
    for last in range(20,25):
        result={r['model']:r for r in comparisons if r['maximum_N']==2**last}
        for model in ('N','Nlog2N'):
            require(f"{100*result[model]['normalized_rms']:.4f}%" in readme, 'README rounded error')
    require(all(sha(Path(name)) == h for name,h in bound.items()), 'input drift after review')
    record=dict(schema='bounded_cost_demo_independent_arithmetic_v1',validation='pass',
                scope='independent scalar arithmetic and primary source review; no experiment import/native/render',
                original_points=15,fit_rows=30,all_model_choices=choices,readme_rounded_error_cells=10,
                maximum_floating_rule_rms_absolute_difference=maximum_float_delta,
                exact_rules='c=sum(g*t)/sum(g*g); SSE=sum(t*t)-sum(g*t)^2/sum(g*g); RMS=sqrt(SSE/k)/mean(t)',
                source_hash_difference_preserved=dict(arithmetic_manifest=manifest['script_sha256'],current=sha(SOURCE/'demo.py'),
                    limitation='Older script bytes are not archived here. Current source and original outputs were independently recomputed; no exact prior-source equivalence is claimed.'),
                input_sha256=bound,model_rows=comparisons)
    with (OUT/'ARITHMETIC_REVIEW.json').open('x') as stream:
        stream.write(json.dumps(record,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:record[k] for k in ('validation','original_points','fit_rows','all_model_choices','maximum_floating_rule_rms_absolute_difference')}))

if __name__ == '__main__':
    main()
