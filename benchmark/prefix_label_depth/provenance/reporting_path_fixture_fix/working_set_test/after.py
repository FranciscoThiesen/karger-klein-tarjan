"""Synthetic arithmetic/serialization checks; native proof replay is not mocked as evidence."""
import copy
import csv
from fractions import Fraction as Q
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('working_set_arithmetic_test',HERE/'analyze.py')
a=importlib.util.module_from_spec(spec); spec.loader.exec_module(a)


def synthetic_curves():
    curves=[]
    for ci,(seed,order) in enumerate(a.CURVES):
        rows=[]; widths=list(range(6,21)); widths=widths if order=='ascending' else widths[::-1]
        for position,target in enumerate(widths):
            for cpos in range(2):
                condition='target' if cpos==(position+ci)%2 else 'anchor'
                width=target if condition=='target' else 6
                # Deliberately complete possible coverage, not a PRNG simulation.
                unique=2*(1<<width)
                values=[500,2000*(target-5),30000*(target-5),8000*(target-5)] if condition=='target' else [500,1000*(position+1),10000*(position+1),20000*(position+1)]
                for rep,wall in enumerate(values):
                    index=len(rows)
                    rows.append(dict(schema='kkt_prefix_working_set_row_v1',height=22,n=(1<<23)-1,q=1<<20,
                                     seed=seed,order=order,rotation=ci,position=position,target_bits=target,
                                     condition_position=cpos,condition=condition,width_bits=width,repetition=rep,warmup=rep==0,
                                     checksum=1<<20,wall_ns=wall,cpu_ns=2*wall,utc_start_ns=1000000000*(index+1),
                                     utc_end_ns=1000000000*(index+1)+1000000,stream_digest=seed+width,
                                     unique_endpoints=unique,touched_label_bytes=16*unique,addressable_label_bytes=32*(1<<width),
                                     cacheline_bytes=64,page_bytes=16384,touched_cachelines=max(1,unique//4),
                                     touched_pages=max(1,unique//1024),label_base_address=4096*(ci+1),pair_buffer_address=(1<<30)+4096*ci,
                                     full_label_bytes=16*((1<<23)-1),pair_buffer_bytes=8*(1<<20),coverage_buffer_bytes=1<<21,
                                     coverage_buffer_address=(1<<29)+4096*ci,maximum_label_bits=43,constructor_ns=100,setup_ns=200,
                                     validation='pass'))
        curves.append(rows)
    return curves


class ArithmeticTests(unittest.TestCase):
    def test_median_definitions_are_different_and_exact(self):
        stats=a.paired([2,30,8],[1,10,20])
        self.assertEqual(stats['ratio_of_medians'],Q(4,5)); self.assertEqual(stats['median_of_paired_ratios'],2)
        self.assertEqual(stats['minimum_paired_ratio'],Q(2,5)); self.assertEqual(stats['maximum_paired_ratio'],3)
        self.assertEqual((stats['target_faster'],stats['ties'],stats['target_slower']),(1,0,2))
        self.assertEqual(a.median([1,2,3,4]),Q(5,2))
        for left,right in (([1,2],[1,2]),([True,2,3],[1,2,3]),([0,2,3],[1,2,3])):
            with self.assertRaises(ValueError): a.paired(left,right)

    def test_complete_counts_clocks_warmups_and_raw_preservation(self):
        curves=synthetic_curves(); summary,tables=a.summarize(curves)
        self.assertEqual({name:len(rows) for name,rows in tables.items()},a.COUNTS)
        self.assertEqual(sum(r['warmup'] for r in tables['raw']),120)
        self.assertEqual(sum(r['warmup'] for r in tables['calls']),240)
        self.assertEqual({r['clock'] for r in tables['calls']},{'wall','cpu'})
        for ci,rows in enumerate(curves):
            self.assertEqual([{k:v for k,v in r.items() if k!='curve_index'} for r in tables['raw'][ci*120:(ci+1)*120]],rows)
        for wall,cpu in zip(tables['calls'][::2],tables['calls'][1::2]):
            self.assertEqual(Q(cpu['ns_per_query_exact']),2*Q(wall['ns_per_query_exact']))
        for clock in a.CLOCKS:
            self.assertEqual(sum(summary['outcomes'][clock]['ordinal_pairs'].values()),180)
            self.assertEqual(sum(summary['outcomes'][clock]['ratio_of_medians'][k] for k in ('target_faster','ties','target_slower')),60)

    def test_anchor_chronology_and_endpoint_identity(self):
        _,tables=a.summarize(synthetic_curves())
        self.assertEqual(len(tables['endpoints']),8)
        for row in tables['endpoints']:
            self.assertEqual(Q(row['last_over_first_anchor_exact']),15)
            self.assertEqual(Q(row['minimum_anchor_over_first_exact']),1)
            self.assertEqual(Q(row['maximum_anchor_over_first_exact']),15)
            self.assertEqual(Q(row['target_high_over_low_exact']),15)
            expected=1 if row['order']=='ascending' else 225
            self.assertEqual(Q(row['ratio_high_over_low_exact']),expected)
            self.assertEqual(Q(row['ratio_high_over_low_exact']),Q(row['target_high_over_low_exact'])/Q(row['anchor_at_high_over_low_exact']))

    def test_matrix_typed_identity_and_stream_corruption(self):
        good=synthetic_curves()
        for key,value in (('seed',False),('position',1),('repetition',False),('checksum',1),('touched_label_bytes',1),('wall_ns',True)):
            bad=copy.deepcopy(good); bad[0][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): a.summarize(bad)
        bad=copy.deepcopy(good)
        for row in bad[1]: row['stream_digest']+=1
        with self.assertRaisesRegex(ValueError,'stream mismatch'): a.summarize(bad)
        with self.assertRaises(ValueError): a.summarize(good[:-1])
        bad=copy.deepcopy(good);bad[0]=bad[0][:-1]
        with self.assertRaises(ValueError): a.summarize(bad)

    def test_actual_payload_kept_separate_from_addressable_and_granules(self):
        curves=synthetic_curves()
        for rows in curves:
            for row in rows:
                row['unique_endpoints']//=2; row['touched_label_bytes']//=2
        _,tables=a.summarize(curves)
        for row in tables['footprints']:
            self.assertEqual(Q(row['label_coverage_fraction_exact']),Q(1,2))
            self.assertEqual(row['touched_label_bytes']*2,row['addressable_label_bytes'])
            self.assertEqual(row['requested_cacheline_capacity_bytes'],row['cacheline_bytes']*row['touched_cachelines'])
            self.assertEqual(row['requested_page_capacity_bytes'],row['page_bytes']*row['touched_pages'])

    def test_csv_headers_cells_and_exact_fraction_corruption(self):
        _,tables=a.summarize(synthetic_curves()); rows=tables['comparisons']
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'table.csv';a.write_csv(path,rows);a.check_csv(path,rows)
            original=path.read_text(); lines=original.splitlines()
            for header in (lines[0]+','+lines[0].split(',')[0],','.join(reversed(lines[0].split(',')))):
                path.write_text(header+'\n'+'\n'.join(lines[1:])+'\n')
                with self.assertRaises(ValueError): a.check_csv(path,rows)
            path.write_text(original.replace('4/5','7/5',1))
            with self.assertRaises(ValueError): a.check_csv(path,rows)

    def test_analysis_reload_recomputes_instead_of_trusting_export(self):
        summary,tables=a.summarize(synthetic_curves())
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);capture=root/'capture.json';capture.write_text('{}\n');out=root/'analysis'
            bound={str(capture.resolve()):a.sha(capture)}
            with patch.object(a,'inspect_capture',side_effect=lambda *args: (summary,tables,bound.copy())) as checker:
                a.produce(capture,out); info,actual,proof=a.load_analysis(out/'analysis.json')
                self.assertEqual(checker.call_count,2);self.assertEqual(actual,tables)
                self.assertIn(str((out/'comparisons.csv').resolve()),proof)
                with self.assertRaises(FileExistsError): a.produce(capture,out)
                # Update the output hash too: semantic replay must still fail.
                path=out/'comparisons.csv';path.write_text(path.read_text().replace('4/5','7/5',1))
                info['tables']['comparisons']['sha256']=a.sha(path)
                (out/'analysis.json').write_text(json.dumps(info))
                with self.assertRaisesRegex(ValueError,'CSV cells'): a.load_analysis(out/'analysis.json')

    def test_duplicate_json_and_changed_input_rejected(self):
        with self.assertRaises(ValueError): a.strict_json('{"x":1,"x":2}')
        with self.assertRaises(ValueError): a.strict_json('{"x":Infinity}')
        with self.assertRaises(ValueError): a.strict_json('{"x":1e999}')
        summary,tables=a.summarize(synthetic_curves())
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);capture=root/'capture.json';capture.write_text('{}\n');out=root/'analysis'
            bound={str(capture.resolve()):a.sha(capture)}
            with patch.object(a,'inspect_capture',side_effect=lambda *args: (summary,tables,bound.copy())):
                a.produce(capture,out);capture.write_text('{"changed":true}\n')
                with self.assertRaisesRegex(ValueError,'capture binding drift'): a.load_analysis(out/'analysis.json')


if __name__=='__main__': unittest.main()
