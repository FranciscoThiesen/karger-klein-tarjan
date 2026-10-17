#!/usr/bin/env python3
"""Prepared pure plot-input tests; no Matplotlib, native jobs or campaign imports."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prefix_google_plot_tested',HERE/'plot_google.py')
plot=importlib.util.module_from_spec(spec);spec.loader.exec_module(plot)


class PlotInputs(unittest.TestCase):
    def test_complete_series_no_subset_or_duplicate(self):
        rows=[dict(family='leaf_hierarchy4',graph_seed=g,n=n,size_order='ascending',policy='prefix',clock='wall_ns')
              for g in plot.GRAPHS for n in reversed(plot.SIZES)]
        selected=plot.series(rows,family='leaf_hierarchy4',graph_seed=plot.GRAPHS[0],
                             size_order='ascending',policy='prefix',clock='wall_ns')
        self.assertEqual([r['n'] for r in selected],list(plot.SIZES))
        for broken in (rows[1:],rows+[dict(rows[0])],
                       [dict(r,n=3) if i==0 else r for i,r in enumerate(rows)]):
            with self.assertRaises(ValueError):
                plot.series(broken,graph_seed=plot.GRAPHS[0])
        adjacent=[dict(last_n=n) for n in plot.SIZES[1:]]
        self.assertEqual(len(plot.series(adjacent,expected=plot.SIZES[1:],field='last_n')),10)
        with self.assertRaises(ValueError): plot.series(adjacent[:-1],expected=plot.SIZES[1:],field='last_n')

    def test_actual_menu_keeps_every_model(self):
        rows=[dict(model=m,selected=str(m=='N'),policy='reference') for m in reversed(plot.MODELS)]
        rows += [dict(model=m,selected=str(m=='NlgN'),policy='prefix') for m in plot.MODELS]
        self.assertEqual([r['model'] for r in plot.menu(rows,policy='prefix')],list(plot.MODELS))
        self.assertEqual(next(r['model'] for r in plot.menu(rows,policy='reference') if r['selected']=='True'),'N')
        bad=[rows[:5],rows[:6]+[dict(rows[0])],
             [dict(r,selected='False') for r in rows[:6]],
             [dict(r,selected=True) for r in rows[:6]],
             [dict(r,selected='True') for r in rows[:6]]]
        for values in bad:
            with self.assertRaises(ValueError): plot.menu(values,policy='reference')

    def test_hash_bindings_reject_drift_and_conflicts(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder).resolve()/'input';path.write_text('first')
            proof={};plot.bind(path,proof);plot.bind(path,proof)
            self.assertEqual(set(proof),{str(path)})
            copied={};plot.merge(copied,proof);self.assertEqual(copied,proof)
            with self.assertRaises(ValueError): plot.merge(copied,{str(path):'0'*64})
            path.write_text('second')
            with self.assertRaises(ValueError): plot.bind(path,proof)

    def test_load_replays_strict_capture_and_independent_arithmetic(self):
        with tempfile.TemporaryDirectory() as folder:
            here=Path(folder).resolve()
            for name in ('plot_google.py','review_google_arithmetic.py','google.py'): (here/name).write_text(name)
            paths=[here/name for name in ('capture.json','analysis.json','adjacent.json')]
            info=dict(schema='kkt_prefix_google_capture_v1',validation='pass')
            summary=dict(schema='kkt_prefix_google_arithmetic_v1',validation='pass',native_execution=False,input_sha256={})
            tables={k:[{} for _ in range(n)] for k,n in plot.COUNTS.items()}
            google=SimpleNamespace(load=mock.Mock(return_value=(info,[{}]*2376,{})))
            review=SimpleNamespace(verify=mock.Mock(return_value=(summary,tables)),recheck=mock.Mock())
            def imported(path,name):
                return google if Path(path).name=='google.py' else review
            with mock.patch.object(plot,'HERE',here),mock.patch.object(plot,'module',side_effect=imported):
                actual,exported,proof,checker=plot.load(*paths)
                self.assertIs(actual,summary);self.assertIs(exported,tables);self.assertIs(checker,review)
                google.load.assert_called_once_with(paths[0].resolve())
                review.verify.assert_called_once_with(*paths);review.recheck.assert_called_once_with(proof)
                self.assertEqual(set(proof),{str(here/name) for name in ('plot_google.py','review_google_arithmetic.py','google.py')})
                for mutation in ('status','raw_count','table_count','conflict','arithmetic'):
                    broken_info=dict(info);broken_summary=dict(summary);broken_tables=dict(tables);strict={}
                    raw=[{}]*2376
                    if mutation=='status': broken_info['validation']='failed'
                    if mutation=='raw_count': raw=raw[:-1]
                    if mutation=='table_count': broken_tables['cases']=broken_tables['cases'][:-1]
                    if mutation=='conflict': strict={str(here/'google.py'):'0'*64}
                    if mutation=='arithmetic': broken_summary['native_execution']=True
                    google.load.return_value=(broken_info,raw,strict)
                    review.verify.return_value=(broken_summary,broken_tables)
                    with self.subTest(mutation=mutation),self.assertRaises(ValueError): plot.load(*paths)


if __name__=='__main__': unittest.main()

