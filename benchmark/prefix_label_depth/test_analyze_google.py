#!/usr/bin/env python3
"""Synthetic arithmetic tests only; execute after native performance campaigns."""
import copy
import csv
import tempfile
import importlib.util
from pathlib import Path
import sys
import unittest

import analyze_google as report

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'current_complexity'
previous=list(sys.path)
try:
    sys.path.insert(0,str(OLD))
    spec=importlib.util.spec_from_file_location('prefix_google_report_fixtures',OLD/'test_analyze_complexity.py')
    fixtures=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixtures)
finally:sys.path[:]=previous


def fixture():
    rows=[];captures=[];documents=[]
    for f in report.FAMILIES:
        for g in report.GRAPHS:
            for o in report.ORDERS:
                for p in report.POLICIES:
                    spec=dict(family=f,algorithm='kkt',graph_seed=g,sampling_seed=3001,size_order=o)
                    native,_=fixtures.make_native(spec);doc=fixtures.make_library(spec,native)
                    rows.extend(dict(r,policy=p) for r in native)
                    captures.append(dict(spec=spec,policy=p,library_big_o=doc['benchmarks'][-2],library_rms=doc['benchmarks'][-1]))
                    documents.append(doc)
    return rows,captures,documents


class GoogleArithmeticTests(unittest.TestCase):
    def test_complete_matrices_four_clock_channels_and_actual_labels(self):
        rows,cap,docs=fixture();tables=report.native_tables(rows)
        tables.update(report.library_tables(cap,docs,tables['native-callback-means']))
        self.assertEqual({k:len(v) for k,v in tables.items()}, {'native-pairs':1584,'native-cases':264,'native-times':528,
            'native-callback-means':1584,'actual-library-choices':24,'library-coefficient-comparisons':12,
            'library-points':528,'library-observations':792,'independent-library-fit-checks':144})
        self.assertTrue(all(r['selected_model']=='N^2' for r in tables['actual-library-choices']))
        self.assertTrue(all(r['wins']==r['losses']==0 and r['ties']==6 for r in tables['native-cases']))
        summary=report.summary(tables)
        self.assertEqual(summary['native']['wall_ns']['input_order_positions'],132)
        self.assertEqual(summary['native']['cpu_ns']['trial_pairs'],792)
        self.assertEqual(summary['actual_models'],{'reference':{'N^2':12},'prefix':{'N^2':12}})
        row=tables['library-observations'][0]
        self.assertAlmostEqual(row['library_manual_ns'],row['native_elapsed_mean_ns'],delta=1)
        self.assertNotEqual(row['library_cpu_ns'],row['native_cpu_mean_ns'])

    def test_exact_pairing_retains_losses_and_distinct_median_definitions(self):
        rows,_,_=fixture();target=[r for r in rows if r['family']=='gnm_random' and r['n']==1024 and r['graph_seed']==19000013 and r['size_order']=='ascending' and r['phase']=='timed']
        ref=[1,4,10,20,50,100];prefix=[2,3,7,25,45,120]
        for policy,values in (('reference',ref),('prefix',prefix)):
            chosen=sorted((r for r in target if r['policy']==policy),key=lambda r:(r['invocation'],r['iteration']))
            for row,value in zip(chosen,values):row['elapsed_ns']=value
        table=report.native_tables(rows)
        r=next(r for r in table['native-cases'] if r['family']=='gnm_random' and r['n']==1024 and r['graph_seed']==19000013 and r['size_order']=='ascending' and r['clock']=='wall_ns')
        self.assertEqual((r['wins'],r['losses'],r['ties']),(3,3,0))
        self.assertNotEqual(r['median_paired_ratio'],r['ratio_of_separate_medians'])
        self.assertAlmostEqual(r['ratio_of_separate_medians'],16/15)

    def test_optional_plot_verification_rejects_corrupt_normalization_dimensions(self):
        rows,cap,docs=fixture();tables=report.native_tables(rows)
        tables.update(report.library_tables(cap,docs,tables['native-callback-means']))
        names={'google-native-time-points.csv':'native-times','google-native-ratio-points.csv':'native-cases',
               'google-library-points.csv':'library-points','actual-google-fit-choices.csv':'actual-library-choices'}
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            for filename,name in names.items():report.write_csv(root/filename,tables[name])
            result=report.compare_plot_tables(root,tables,lambda path:path.read_text())
            self.assertEqual(result,{'google-native-time-points.csv':528,'google-native-ratio-points.csv':264,
                                     'google-library-points.csv':528,'actual-google-fit-choices.csv':24})
            for filename,dimension in (('google-native-time-points.csv','N'),('google-native-ratio-points.csv','m'),
                                       ('google-library-points.csv','N')):
                path=root/filename;original=path.read_text();bad=list(csv.DictReader(original.splitlines()))
                bad[0][dimension]=str(int(bad[0][dimension])+1)
                with path.open('w',newline='') as stream:
                    writer=csv.DictWriter(stream,fieldnames=list(bad[0]));writer.writeheader();writer.writerows(bad)
                with self.subTest(filename=filename,dimension=dimension),self.assertRaisesRegex(ValueError,'plot exact dimension'):
                    report.compare_plot_tables(root,tables,lambda path:path.read_text())
                path.write_text(original)

    def test_reject_missing_duplicate_wrong_N_and_cross_order_fingerprint(self):
        rows,_,_=fixture()
        for mode in ('missing','duplicate','dimension','fingerprint'):
            bad=copy.deepcopy(rows)
            if mode=='missing':bad.pop()
            elif mode=='duplicate':bad[-1]=copy.deepcopy(bad[0])
            elif mode=='dimension':bad[0]['N']+=1
            else:bad[0]['input_fingerprint']+=1
            with self.subTest(mode=mode),self.assertRaises(ValueError):report.native_tables(bad)

    def test_reject_false_actual_model_or_coefficient_and_manual_join(self):
        rows,cap,docs=fixture();means=report.native_tables(rows)['native-callback-means']
        for mode in ('model','coefficient','manual'):
            c,d=copy.deepcopy(cap),copy.deepcopy(docs)
            if mode=='model':d[0]['benchmarks'][-2]['big_o']='N';c[0]['library_big_o']=d[0]['benchmarks'][-2]
            elif mode=='coefficient':d[0]['benchmarks'][-2]['cpu_coefficient']*=1.01;c[0]['library_big_o']=d[0]['benchmarks'][-2]
            else:d[0]['benchmarks'][0]['real_time']*=1.01
            with self.subTest(mode=mode),self.assertRaises(ValueError):report.library_tables(c,d,means)


if __name__=='__main__':unittest.main(verbosity=2)
