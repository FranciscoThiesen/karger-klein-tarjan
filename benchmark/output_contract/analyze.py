#!/usr/bin/env python3
"""Independently replay Google Benchmark's coefficient/RMS arithmetic."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics

MODELS = {'(1)': lambda n: 1., 'lgN': math.log2, 'N': float,
          'NlgN': lambda n: n*math.log2(n), 'N^2': lambda n: n*n, 'N^3': lambda n:n*n*n}
NS = {'ns':1., 'us':1e3, 'ms':1e6, 's':1e9}

def fit(points, fn):
    xs = [fn(n) for n,t in points]; ys = [t for n,t in points]
    coefficient = sum(x*y for x,y in zip(xs,ys))/sum(x*x for x in xs)
    rms = math.sqrt(sum((y-coefficient*x)**2 for x,y in zip(xs,ys))/len(xs))/statistics.mean(ys)
    return dict(coefficient_ns=coefficient, normalized_rms=rms)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    args = parser.parse_args()
    receipt = json.loads((args.capture/'receipt.json').read_text())
    assert receipt['status'] == 'pass'
    out = dict(validation='pass', scope='Actual library CPU selections; native wall uses the same selected model.', campaigns={})
    for order in ('forward','reverse'):
        path = args.capture/(order+'.json')
        assert hashlib.sha256(path.read_bytes()).hexdigest() == receipt[order]['json_sha256']
        records = json.loads(path.read_text())['benchmarks']
        assert not any(r.get('error_occurred') for r in records)
        result = {}
        for api in ('legacy_set','vector'):
            for layout in ('dense_ids','colliding_ids'):
                name = api+'/'+layout
                rows = [r for r in records if r['name'].startswith(name+'/') and r['run_type']=='iteration']
                assert len(rows) == 35, (name, len(rows))
                cpu = [(int(r['vertices']+r['edges']),r['cpu_time']*NS[r['time_unit']]) for r in rows]
                wall = [(int(r['vertices']+r['edges']),r['real_time']*NS[r['time_unit']]) for r in rows]
                fits = {model:fit(cpu,fn) for model,fn in MODELS.items()}
                selected = min(fits, key=lambda model: fits[model]['normalized_rms'])
                library = next(r for r in records if r['name'].startswith(name) and r.get('aggregate_name')=='BigO')
                rms = next(r for r in records if r['name'].startswith(name) and r.get('aggregate_name')=='RMS')
                assert selected == library['big_o'], (selected, library)
                assert math.isclose(fits[selected]['coefficient_ns'],library['cpu_coefficient']*NS[library['time_unit']],rel_tol=1e-10)
                assert math.isclose(fits[selected]['normalized_rms'],rms['rms'],rel_tol=1e-10,abs_tol=1e-12)
                assert math.isclose(fit(wall,MODELS[selected])['coefficient_ns'],library['real_coefficient']*NS[library['time_unit']],rel_tol=1e-10)
                sizes = []
                for k in sorted({int(r['edges']) for r in rows}):
                    group = [r for r in rows if int(r['edges'])==k]
                    sizes.append(dict(edges=k,N=2*k+1,
                        cpu_ns=[r['cpu_time']*NS[r['time_unit']] for r in group],
                        wall_ns=[r['real_time']*NS[r['time_unit']] for r in group],
                        median_cpu_ns=statistics.median(r['cpu_time']*NS[r['time_unit']] for r in group),
                        median_wall_ns=statistics.median(r['real_time']*NS[r['time_unit']] for r in group)))
                result[name] = dict(library_cpu_model=selected, cpu_fits=fits, sizes=sizes)
        out['campaigns'][order] = result
    (args.capture/'analysis.json').write_text(json.dumps(out,indent=2)+'\n')
    for order, variants in out['campaigns'].items():
        print(order,[(name,v['library_cpu_model'],round(100*v['cpu_fits'][v['library_cpu_model']]['normalized_rms'],2)) for name,v in variants.items()])

if __name__ == '__main__': main()
