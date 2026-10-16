#!/usr/bin/env python3
"""Pure plot-input arithmetic/provenance tests. No rendering or native launches."""
import copy
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prefix_plots_tested',HERE/'plot_results.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)


def phase_fixture():
    result=[]
    for family in p.FAMILIES:
        for n in p.SIZES:
            for graph in p.GRAPHS:
                values=dict(minimum_scan=Fraction(-3,2),contraction=Fraction(1,3),query_gather=Fraction(-2,7),
                            lca_build=Fraction(5,11),filtering=Fraction(-4,9),outside_collector=Fraction(1,5))
                values['total']=sum(values.values())
                for phase,value in values.items():
                    result.append(dict(family=family,n=n,m=32*n,N=33*n,graph_seed=graph,sampling_seed=3001,
                        numerator_policy='prefix',denominator_policy='reference',phase=phase,
                        mean_delta_ns_per_N=float(value),exact_numerator=value.numerator,exact_denominator=value.denominator))
    return result


class PlotTests(unittest.TestCase):
    def test_signed_phase_partition_preserves_every_input_and_exact_total(self):
        rows=p.phase_groups(phase_fixture())
        self.assertEqual(len(rows),24*6)
        for family in p.FAMILIES:
            for n in p.SIZES:
                for graph in p.GRAPHS:
                    values={r['group']:Fraction(r['exact_numerator'],r['exact_denominator']) for r in rows
                            if r['family']==family and r['n']==n and r['graph_seed']==graph}
                    self.assertEqual(values['other_collected'],Fraction(1,3)-Fraction(4,9))
                    self.assertEqual(values['total'],sum(v for k,v in values.items() if k!='total'))
                    self.assertLess(values['minimum_scan'],0)
                    self.assertGreater(values['lca_build'],0)
                    self.assertLess(values['query_gather'],0)
        for mutation in ('missing-input','duplicate','wrong-total','wrong-N','wrong-seed','wrong-policy','wrong-float'):
            altered=copy.deepcopy(phase_fixture())
            if mutation=='missing-input':altered=altered[7:]
            elif mutation=='duplicate':altered.append(dict(altered[0]))
            elif mutation=='wrong-total':
                altered[6]['exact_numerator']+=1
                altered[6]['mean_delta_ns_per_N']=float(Fraction(altered[6]['exact_numerator'],altered[6]['exact_denominator']))
            elif mutation=='wrong-N':altered[0]['N']+=1
            elif mutation=='wrong-seed':altered[0]['sampling_seed']+=1
            elif mutation=='wrong-policy':altered[0]['numerator_policy']='old_parent'
            else:altered[0]['mean_delta_ns_per_N']+=.01
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):p.phase_groups(altered)

    def test_csv_checks_normalization_columns_and_strict_json(self):
        rows=[dict(n=1024,m=32768,N=33792,median_ns=100,ratio=.8)]
        text=p.csv_text(rows);p.same_csv(text,rows)
        for field in ('n','m','N','median_ns','ratio'):
            changed=copy.deepcopy(rows);changed[0][field]+=1
            with self.subTest(field=field),self.assertRaises(ValueError):p.same_csv(p.csv_text(changed),rows)
        duplicate='n,m,N,median_ns,ratio,n\n1024,32768,33792,100,0.8,1024\n'
        reordered=p.csv_text([dict(reversed(list(rows[0].items())))])
        for text in (duplicate,reordered):
            with self.assertRaisesRegex(ValueError,'column order/schema'):p.same_csv(text,rows)
        for text in ('{"x":1,"x":2}','{"x":NaN}'):
            with self.assertRaises(ValueError):p.parse(text)

    def test_analysis_loader_joins_strict_raw_and_recomputed_tables(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder).resolve();capture_path=folder/'capture.json';capture_path.write_text('{}')
            raw=[dict(warmup=True,wall_ns=5),dict(warmup=False,wall_ns=6)]
            raw_path=folder/'all_raw_rows.json';raw_path.write_text(json.dumps(raw))
            tables={'times':[dict(n=1024,m=32768,N=33792,median_ns=6)]}
            csv_path=folder/'times.csv';csv_path.write_text(p.csv_text(tables['times']))
            source=HERE/'analyze.py'
            info=dict(schema='kkt_prefix_analysis_v1',validation='pass',native_execution=False,
                rows_removed=0,rows_adjusted=0,capture=str(capture_path),raw_rows=2,warmup_rows=1,
                input_sha256={str(source):p.sha(source),str(capture_path):p.sha(capture_path)},
                output_sha256={'all_raw_rows.json':p.sha(raw_path),'times.csv':p.sha(csv_path)},tables={'times':1})
            info_path=folder/'analysis.json';info_path.write_text(json.dumps(info))
            capture=dict(mode='timing',build_record_sha256='a'*64,declaration=dict(repetitions=3,warmups=1))
            runner=SimpleNamespace(load=mock.Mock(return_value=(capture,raw,{str(capture_path):p.sha(capture_path)})))
            arithmetic=SimpleNamespace(timing=mock.Mock(return_value=tables),fits=mock.Mock(return_value={}))
            result=p.load_analysis(folder,'timing',{},runner,arithmetic)
            self.assertEqual(result['tables'],tables);runner.load.assert_called_once_with(capture_path)
            for mutation in ('raw','raw-type','table','error','capture-mode','warmups'):
                changed=copy.deepcopy(info);bad_capture=copy.deepcopy(capture)
                raw_path.write_text(json.dumps(raw));csv_path.write_text(p.csv_text(tables['times']))
                if mutation=='raw':raw_path.write_text(json.dumps([dict(warmup=True,wall_ns=999),raw[1]]))
                elif mutation=='raw-type':raw_path.write_text(json.dumps([raw[0],dict(warmup=False,wall_ns=6.0)]))
                elif mutation=='table':csv_path.write_text(p.csv_text([dict(n=1024,m=32768,N=999,median_ns=6)]))
                elif mutation=='error':changed['error']='failed attempt'
                elif mutation=='capture-mode':bad_capture['mode']='control'
                else:bad_capture['declaration']['warmups']=2
                changed['output_sha256']={'all_raw_rows.json':p.sha(raw_path),'times.csv':p.sha(csv_path)}
                info_path.write_text(json.dumps(changed));runner.load.return_value=(bad_capture,raw,{str(capture_path):p.sha(capture_path)})
                with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                    p.load_analysis(folder,'timing',{},runner,arithmetic)


if __name__=='__main__':unittest.main()
