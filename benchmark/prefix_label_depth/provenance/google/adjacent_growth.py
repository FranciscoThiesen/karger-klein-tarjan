#!/usr/bin/env python3
"""Descriptive adjacent doubling ratios from completed Google native medians.

Reads only the passed analysis manifest and its hashed native-times.csv.
No experiment imports, native jobs, confidence intervals or model refitting.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path

FAMILIES = ('leaf_hierarchy4','leaf_shuffled4','gnm_random')
GRAPHS = (19000013,19000043)
ORDERS = ('ascending','descending')
POLICIES = ('reference','prefix')
CLOCKS = ('wall_ns','cpu_ns')
SIZES = tuple(1 << bit for bit in range(10,21))
INTEGER_FIELDS = tuple(('n m N graph_seed sampling_seed input_fingerprint '
                        'topology_fingerprint observations minimum_ns maximum_ns').split())
FIELDS = set(INTEGER_FIELDS+('family','size_order','policy','clock','median_ns','median_ns_per_N'))
LIMITATION = ('Six timed calls per policy/size/clock are nested within three callbacks in one process curve. '
    'Ascending and descending orders reuse the same graphs and carry different machine histories. '
    'Adjacent ratios of separate size medians are descriptive, not paired trial ratios or independent replicates. '
    'No confidence intervals, causal attribution, asymptotic proof, subset selection or Google model relabeling. '
    'Exact fractions refer to exported median decimal strings; logarithmic exponents and NlogN references are floating point.')


def require(ok, message):
    if not ok: raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    result = {}
    for key,value in pairs:
        require(key not in result,'duplicate JSON key'); result[key] = value
    return result


def strict_json(text):
    def nonfinite(value): raise ValueError('nonfinite JSON: '+value)
    return json.loads(text,object_pairs_hook=unique_object,parse_constant=nonfinite)


def uint(text):
    require(type(text) is str and text.isascii() and text.isdigit(),'noninteger CSV value')
    value = int(text)
    require(str(value) == text and value < 1 << 64,'noncanonical/out-of-range CSV integer')
    return value


def adjacent_metrics(N0,N1,t0,t1):
    require(type(N0) is int and type(N1) is int and N0 > 1 and N1 == 2*N0,'not an adjacent doubling')
    t0,t1 = Fraction(str(t0)),Fraction(str(t1))
    require(t0 > 0 and t1 > 0,'nonpositive median')
    time_ratio = t1/t0; rate_ratio = (t1/N1)/(t0/N0)
    log0,log1 = math.log2(N0),math.log2(N1)
    nlogn_rate = log1/log0; nlogn_time = 2*nlogn_rate
    return dict(time_ratio=float(time_ratio),time_ratio_exact=str(time_ratio),
        rate_ratio=float(rate_ratio),rate_ratio_exact=str(rate_ratio),
        local_alpha=math.log2(float(time_ratio)),linear_time_ratio=2,linear_rate_ratio=1,linear_alpha=1,
        nlogn_time_ratio=nlogn_time,nlogn_rate_ratio=nlogn_rate,nlogn_alpha=math.log2(nlogn_time))


def build_table(rows):
    expected = {(f,g,o,p,c,n) for f in FAMILIES for g in GRAPHS for o in ORDERS
                for p in POLICIES for c in CLOCKS for n in SIZES}
    indexed = {}; fingerprints = {}
    for source in rows:
        require(type(source) is dict and set(source) == FIELDS,'native-times CSV columns')
        row = dict(source)
        for name in INTEGER_FIELDS: row[name] = uint(row[name])
        key = (row['family'],row['graph_seed'],row['size_order'],row['policy'],row['clock'],row['n'])
        require(key in expected and key not in indexed,'duplicate/undeclared native time row')
        require(row['sampling_seed'] == 3001 and row['observations'] == 6,'sampling/call count')
        require(row['m'] == row['n']*(16 if row['family'] == 'gnm_random' else 32) and
                row['N'] == row['n']+row['m'],'native dimensions/N')
        median = Fraction(str(row['median_ns']))
        rate = Fraction(str(row['median_ns_per_N']))
        require(0 < row['minimum_ns'] <= median <= row['maximum_ns'],'median range/domain')
        require(math.isclose(float(rate),float(median/row['N']),rel_tol=2e-15,abs_tol=1e-12),
                'native median/N mismatch')
        identity = (row['family'],row['n'],row['graph_seed'])
        fp = (row['m'],row['input_fingerprint'],row['topology_fingerprint'])
        require(identity not in fingerprints or fingerprints[identity] == fp,'cross-curve fingerprint mismatch')
        fingerprints[identity] = fp; row['median'] = median; indexed[key] = row
    require(len(rows) == len(indexed) == 528 and set(indexed) == expected,'incomplete 528-row matrix')
    result = []
    for f in FAMILIES:
        for g in GRAPHS:
            for order in ORDERS:
                for policy in POLICIES:
                    for clock in CLOCKS:
                        for first,last in zip(SIZES,SIZES[1:]):
                            a,b = (indexed[(f,g,order,policy,clock,n)] for n in (first,last))
                            row = dict(family=f,graph_seed=g,sampling_seed=3001,size_order=order,policy=policy,clock=clock)
                            for prefix,value in (('first',a),('last',b)):
                                for name in ('n','m','N','input_fingerprint','topology_fingerprint'):
                                    row[prefix+'_'+name] = value[name]
                                row[prefix+'_median_ns'] = value['median_ns']
                                row[prefix+'_median_ns_exact'] = str(value['median'])
                            row.update(adjacent_metrics(a['N'],b['N'],a['median'],b['median']))
                            result.append(row)
    require(len(result) == 480,'incomplete adjacent matrix')
    return result


def load(analysis_path):
    path = Path(analysis_path).resolve(); csv_path = path.parent/'native-times.csv'
    manifest_bytes = path.read_bytes(); metadata = strict_json(manifest_bytes.decode())
    require(type(metadata) is dict and metadata.get('schema') == 'kkt_prefix_google_analysis_v1' and
            metadata.get('validation') == 'pass' and 'error' not in metadata and
            metadata.get('native_execution') is False,'incomplete upstream analysis')
    for name,wanted in (('raw_rows',2376),('warmup_rows',792),('rows_removed',0),('rows_adjusted',0)):
        require(type(metadata.get(name)) is int and metadata[name] == wanted,'upstream '+name)
    count = metadata.get('table_counts',{}).get('native-times')
    require(type(count) is int and count == 528,'upstream native table count')
    csv_bytes = csv_path.read_bytes()
    require(metadata.get('output_sha256',{}).get(csv_path.name) == digest(csv_bytes),'native-times hash mismatch')
    reader = csv.DictReader(io.StringIO(csv_bytes.decode(),newline=''))
    require(reader.fieldnames is not None and len(reader.fieldnames) == len(FIELDS) and
            set(reader.fieldnames) == FIELDS,'duplicate/missing CSV header')
    output = build_table(list(reader))
    bound = {str(path):digest(manifest_bytes),str(csv_path):digest(csv_bytes)}
    return output,bound


def recheck(bound):
    for path,expected in bound.items(): require(digest(Path(path).read_bytes()) == expected,'input changed: '+path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis',type=Path,required=True); parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args(); rows,bound = load(args.analysis)
    source = Path(__file__).resolve(); bound[str(source)] = digest(source.read_bytes())
    recheck(bound); out = args.output.resolve(); out.mkdir(parents=True,exist_ok=False)
    record = dict(schema='kkt_adjacent_growth_v1',validation='running',native_execution=False,
        input_sha256=bound,input_rows=528,adjacent_rows=480,rows_removed=0,rows_adjusted=0,
        normalization='N=n+m',exponent='alpha=log2(median_time_at_2N/median_time_at_N)',
        basis='linear: N; NlogN: N*log2(N)',limitation=LIMITATION,
        validation_scope='Passed upstream analysis plus hashed native-times CSV; no full native-artifact recheck.')
    (out/'analysis.json').write_text(json.dumps(record,indent=2)+'\n')
    try:
        csv_path = out/'adjacent-growth.csv'
        with csv_path.open('x',newline='') as stream:
            writer = csv.DictWriter(stream,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
        recheck(bound)
        record.update(validation='pass',output_sha256={csv_path.name:digest(csv_path.read_bytes())})
    except BaseException as error:
        record.update(validation='failed',error=repr(error)); raise
    finally:
        (out/'analysis.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    print('PASS adjacent growth: 528 input rows, 480 doubling intervals; no fits or confidence intervals.')


if __name__ == '__main__': main()
