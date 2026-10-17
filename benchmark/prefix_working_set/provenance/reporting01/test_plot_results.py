"""Pure figure-data checks; no Matplotlib import or rendering."""
import copy
from fractions import Fraction as Q
import importlib.util
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent


def load(name,file):
    spec=importlib.util.spec_from_file_location(name,HERE/file)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


p=load('working_set_plot_test','plot_results.py')
fixture=load('working_set_plot_fixture','test_analyze.py')


class PlotDataTests(unittest.TestCase):
    def test_every_curve_clock_width_and_ratio_extreme_is_preserved(self):
        _,tables=p.analysis.summarize(fixture.synthetic_curves());indexed=p.index_tables(tables)
        for ci in range(4):
            for clock in p.analysis.CLOCKS:
                series=p.curve_series(indexed,ci,clock)
                self.assertEqual({len(v) for v in series.values()},{15})
                self.assertEqual(series['x'][0],2048);self.assertEqual(series['x'][-1],32*1024**2)
                for index,width in enumerate(range(6,21)):
                    row=indexed['comparisons'][ci,clock,width]
                    for metric in ('ratio_of_medians','median_of_paired_ratios','minimum_paired_ratio','maximum_paired_ratio'):
                        self.assertEqual(series[metric][index],float(Q(row[metric+'_exact'])))
        anchor=[r for r in tables['calls'] if r['condition']=='anchor']
        self.assertEqual(len(anchor),480);self.assertEqual(sum(r['warmup'] for r in anchor),120)

    def test_duplicate_missing_and_wrong_plot_keys_rejected(self):
        _,good=p.analysis.summarize(fixture.synthetic_curves())
        for name in ('comparisons','conditions','anchors'):
            bad=copy.deepcopy(good);bad[name][-1]=copy.deepcopy(bad[name][0])
            with self.subTest(name=name),self.assertRaises(ValueError):p.index_tables(bad)
        bad=copy.deepcopy(good);bad['raw'].pop()
        with self.assertRaises(ValueError):p.index_tables(bad)
        bad=copy.deepcopy(good);bad['comparisons'][0]['clock']='library_cpu'
        with self.assertRaises(ValueError):p.index_tables(bad)

    def test_footprint_axis_uses_actual_bytes_and_formats_units(self):
        curves=fixture.synthetic_curves()
        for rows in curves:
            for row in rows:
                row['unique_endpoints']//=2;row['touched_label_bytes']//=2
        _,tables=p.analysis.summarize(curves);index=p.index_tables(tables)
        self.assertEqual(p.curve_series(index,0,'wall')['x'][0],1024)
        self.assertEqual(p.curve_series(index,0,'wall')['x'][-1],16*1024**2)
        self.assertEqual(p.byte_label(2048),'2 KiB');self.assertEqual(p.byte_label(32*1024**2),'32 MiB')


if __name__=='__main__':unittest.main()
