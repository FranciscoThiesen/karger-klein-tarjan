"""Prepared stdlib tests; no execution during the Google capture."""
import copy
import csv
from fractions import Fraction
import io
import json
import math
from pathlib import Path
import tempfile
import unittest
import adjacent_growth as subject


def rows():
    result=[]
    for f in subject.FAMILIES:
        for g in subject.GRAPHS:
            for order in subject.ORDERS:
                for p in subject.POLICIES:
                    for clock in subject.CLOCKS:
                        for n in subject.SIZES:
                            m=n*(16 if f == 'gnm_random' else 32); N=n+m; t=3*N
                            result.append(dict(family=f,n=str(n),m=str(m),N=str(N),graph_seed=str(g),
                                sampling_seed='3001',size_order=order,policy=p,clock=clock,observations='6',
                                input_fingerprint=str(g+n),topology_fingerprint=str(n),
                                minimum_ns=str(t),median_ns=str(float(t)),maximum_ns=str(t),median_ns_per_N='3.0'))
    return result


def write_inputs(folder, values):
    stream=io.StringIO(newline=''); writer=csv.DictWriter(stream,fieldnames=list(values[0]))
    writer.writeheader(); writer.writerows(values); data=stream.getvalue().encode()
    (folder/'native-times.csv').write_bytes(data)
    metadata=dict(schema='kkt_packed_google_analysis_v1',validation='pass',native_execution=False,
        raw_rows=2376,warmup_rows=792,rows_removed=0,rows_adjusted=0,table_counts={'native-times':528},
        output_sha256={'native-times.csv':subject.digest(data)})
    path=folder/'analysis.json'; path.write_text(json.dumps(metadata)); return path


class GrowthTests(unittest.TestCase):
    def test_linear_complete_matrix(self):
        result=subject.build_table(rows()); self.assertEqual(len(result),480)
        for row in result:
            self.assertEqual(row['time_ratio_exact'],'2'); self.assertEqual(row['rate_ratio_exact'],'1')
            self.assertEqual(row['local_alpha'],1); self.assertEqual(row['last_n'],2*row['first_n'])
        self.assertEqual({r['first_n'] for r in result},set(subject.SIZES[:-1]))

    def test_exact_nlogn_and_rational_decimal_arithmetic(self):
        actual=subject.adjacent_metrics(1024,2048,10240,22528)
        self.assertEqual(actual['time_ratio_exact'],'11/5'); self.assertEqual(actual['rate_ratio_exact'],'11/10')
        self.assertAlmostEqual(actual['local_alpha'],actual['nlogn_alpha'])
        self.assertAlmostEqual(actual['local_alpha'],math.log2(2.2))
        decimal=subject.adjacent_metrics(33*1024,33*2048,'10.5','21.5')
        self.assertEqual(Fraction(decimal['time_ratio_exact']),Fraction(43,21))
        self.assertEqual(Fraction(decimal['rate_ratio_exact']),Fraction(43,42))
        with self.assertRaises(ValueError): subject.adjacent_metrics(1024,4096,10,20)
        with self.assertRaises(ValueError): subject.adjacent_metrics(1024,2048,0,20)

    def test_matrix_and_value_corruption(self):
        valid=rows()
        for bad in (valid[:-1],valid+[copy.deepcopy(valid[0])],valid[1:]+[copy.deepcopy(valid[1])]):
            with self.assertRaises(ValueError): subject.build_table(bad)
        for field,value in (('N','1'),('m','1'),('n','02048'),('observations','3'),
                            ('sampling_seed','3002'),('input_fingerprint','777'),
                            ('median_ns','nan'),('median_ns','0'),('median_ns_per_N','4'),
                            ('minimum_ns','-1'),('graph_seed','true'),('clock','library_cpu_ns')):
            bad=copy.deepcopy(valid); bad[0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError): subject.build_table(bad)

    def test_hash_manifest_and_input_recheck(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary); path=write_inputs(folder,rows())
            result,bound=subject.load(path); self.assertEqual(len(result),480);subject.recheck(bound)
            data=(folder/'native-times.csv').read_bytes();(folder/'native-times.csv').write_bytes(data+b'\n')
            with self.assertRaises(ValueError): subject.load(path)
            with self.assertRaises(ValueError): subject.recheck(bound)
            (folder/'native-times.csv').write_bytes(data)
            metadata=json.loads(path.read_text());metadata['validation']='running';path.write_text(json.dumps(metadata))
            with self.assertRaises(ValueError): subject.load(path)
            metadata['validation']='pass';metadata['rows_removed']=True;path.write_text(json.dumps(metadata))
            with self.assertRaises(ValueError): subject.load(path)

    def test_duplicate_header_and_json_keys(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary);path=write_inputs(folder,rows())
            data=(folder/'native-times.csv').read_bytes().replace(b',median_ns,',b',n,',1)
            (folder/'native-times.csv').write_bytes(data)
            metadata=json.loads(path.read_text());metadata['output_sha256']['native-times.csv']=subject.digest(data)
            path.write_text(json.dumps(metadata))
            with self.assertRaises(ValueError): subject.load(path)
        with self.assertRaises(ValueError): subject.strict_json('{"validation":"pass","validation":"pass"}')


if __name__ == '__main__': unittest.main()
