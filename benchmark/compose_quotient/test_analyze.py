#!/usr/bin/env python3
"""Synthetic parser/arithmetic checks. Does not execute a compiler or solver."""
import copy
from fractions import Fraction
import math
import unittest

import importlib.util
from pathlib import Path
_spec = importlib.util.spec_from_file_location('compose_analysis_tested', Path(__file__).with_name('analyze.py'))
a = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(a)


def fixture(kind='reference', policies=None):
    if policies is None:
        policies = ('old_packed', 'reference', 'composed') if kind == 'work' else ('reference', 'composed')
    cases = [dict(family=f, n=n, graph_seed=g, sampling_seed=3001)
             for f in ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
             for n in (1024, 16384, 262144, 1048576) for g in (19000013, 19000043)]
    reps = 1 if kind == 'work' else 3
    declaration = dict(instrumentation=kind, cases=cases, policies=policies, repetitions=reps)
    rows = []
    for case in cases:
        n = case['n']
        m = n * (16 if case['family'] == 'gnm_random' else 32)
        for policy in policies:
            factor = {'reference': 100, 'composed': 80, 'old_packed': 99}[policy]
            for rep in range(reps + 1):
                phases = {name: dict(wall_ns=(n + m) * factor * (i + 1) + rep)
                          for i, name in enumerate(('minimum_scan', 'other', 'zero'))}
                phases['zero']['wall_ns'] = 0
                total = sum(x['wall_ns'] for x in phases.values())
                rows.append(dict(case, m=m, policy=policy, repetition=rep, warmup=rep == 0,
                                 input_fingerprint=case['graph_seed'] + n,
                                 topology_fingerprint=case['graph_seed'] + n + 7,
                                 wall_ns=total + n, cpu_ns=(n + m) * factor + rep * 7,
                                 work={**{f'field_{i}': n * i for i in range(60)},
                                       'contraction_vertices': 2*n, 'contraction_edges': 2*m,
                                       'contraction_calls': 4, 'lca_queries': m,
                                       'contraction_vertex_visits': 3*n+(n if policy == 'composed' else 0)},
                                 phases=phases, phase_total_ns=total))
    return rows, declaration


class AnalysisTests(unittest.TestCase):
    def test_complete_matrix_and_malformed_inputs(self):
        rows, declaration = fixture()
        self.assertEqual(len(a.validate(rows, declaration)), 192)
        for bad in (rows[:-1], rows + [rows[0]]):
            with self.assertRaises(ValueError):
                a.validate(bad, declaration)
        for field, value in (('warmup', 1), ('repetition', False), ('input_fingerprint', 0),
                             ('wall_ns', 0), ('cpu_ns', True), ('graph_seed', 1)):
            bad = copy.deepcopy(rows)
            bad[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                a.validate(bad, declaration)

    def test_all_pairs_and_distinct_median_definitions(self):
        rows, declaration = fixture()
        first = a.key(rows[0])
        for row in rows:
            if a.key(row) == first and not row['warmup']:
                row['wall_ns'] = ((100, 50, 6) if row['policy'] == 'composed' else
                                  (10, 100, 2))[row['repetition'] - 1]
        tables = a.timing(rows, declaration)
        self.assertEqual({k: len(v) for k, v in tables.items()}, dict(times=96, pairs=144, cases=48))
        case = next(r for r in tables['cases'] if a.key(r) == first and r['clock'] == 'wall_ns')
        self.assertEqual(case['median_paired_ratio'], 3)
        self.assertEqual(case['ratio_of_separate_medians'], 5)
        self.assertEqual((case['wins'], case['ties'], case['losses']), (1, 0, 2))
        for row in tables['pairs']:
            self.assertEqual(Fraction(row['numerator_ns'], row['denominator_ns']),
                             Fraction(row['exact_numerator'], row['exact_denominator']))

    def test_control_includes_direct_composed_to_unchanged_packed(self):
        rows, declaration = fixture(policies=('reference', 'composed', 'old_packed'))
        tables = a.timing(rows, declaration)
        self.assertEqual({(r['numerator_policy'], r['denominator_policy']) for r in tables['pairs']},
                         {('composed', 'reference'), ('old_packed', 'reference'), ('composed', 'old_packed')})
        self.assertEqual(len(tables['pairs']), 432)

    def test_linear_and_nlogn_oracles_retain_every_size_and_residual(self):
        rows, declaration = fixture()
        for row in rows:
            N = row['n'] + row['m']
            row['wall_ns'] = N * 17
            row['cpu_ns'] = round(11 * N * math.log2(N))
        tables = a.fits(rows, declaration)
        self.assertEqual({k: len(v) for k, v in tables.items()}, dict(fits=144, residuals=960, endpoint_growth=24))
        for row in tables['fits']:
            self.assertEqual(row['distinct_sizes'], 4)
            self.assertEqual(row['selected_between_two'], row['model'] == ('N' if row['clock'] == 'wall_ns' else 'NlgN'))
            if row['clock'] == 'wall_ns' and row['model'] == 'N':
                self.assertAlmostEqual(row['coefficient_ns'], 17, places=10)
        self.assertTrue(all(r['endpoint_time_per_N_ratio'] == 1 for r in tables['endpoint_growth'] if r['clock'] == 'wall_ns'))
        self.assertEqual({r['n'] for r in tables['residuals']}, {1024, 16384, 262144, 1048576})

    def test_same_input_in_both_size_orders_is_kept_separate(self):
        rows, declaration = fixture()
        rows = [dict(r, size_order=order) for order in ('ascending', 'descending') for r in rows]
        declaration['cases'] = [dict(c, size_order=order)
                                for order in ('ascending', 'descending') for c in declaration['cases']]
        self.assertEqual(len(a.validate(rows, declaration)), 384)
        tables = a.fits(rows, declaration)
        self.assertEqual(len(tables['fits']), 288)
        self.assertEqual({r['size_order'] for r in tables['fits']}, {'ascending', 'descending'})
        self.assertTrue(all(r['observations'] in (4, 12) for r in tables['fits']))

    def test_work_has_64_common_fields_and_explicit_bounded_policy_values(self):
        rows, declaration = fixture(kind='work')
        tables = a.work(rows, declaration)
        self.assertEqual({name:len(values) for name,values in tables.items()},
                         dict(work=24*65, composition_deltas=24, composition_totals=1))
        for row in tables['work']:
            self.assertEqual(row['reference_value'], row['old_packed_value'])
            self.assertTrue(row['all_repetitions_equal'])
            if row['counter'] == 'contraction_vertex_visits':
                self.assertEqual(row['counter_contract'], 'bounded_extra_vertex_visits')
                self.assertFalse(row['policies_equal'])
                self.assertEqual((row['common_value'],row['value_per_N']), ('',''))
                self.assertEqual(row['composed_minus_reference'], row['n'])
                self.assertEqual(row['composition_upper_bound'], 2*row['n'])
            else:
                self.assertEqual(row['counter_contract'], 'exact_across_all_policies')
                self.assertTrue(row['policies_equal'])
                self.assertEqual(row['common_value'], row['reference_value'])
        for row in tables['work']:
            if row['counter'] in ('contraction_edges','lca_queries'):
                self.assertIsInstance(row['common_value'], int)
        summary=tables['composition_totals'][0]
        self.assertEqual(summary['inputs_with_positive_delta'],24)
        self.assertEqual(summary['composed_reference_exact_fields'],64)
        self.assertEqual(summary['old_packed_reference_exact_fields'],65)
        self.assertLessEqual(summary['added_vertex_visits'],summary['aggregate_upper_bound'])

    def test_work_rejects_counter_old_control_repetition_bound_and_dispatch_corruption(self):
        original,declaration=fixture(kind='work')
        for mutation in ('warmup','old-drift','other-field','negative','over-bound','all-zero','missing-policy','boolean','schema'):
            rows=copy.deepcopy(original);decl=copy.deepcopy(declaration)
            if mutation == 'warmup':rows[0]['work']['field_0'] += 1
            elif mutation == 'missing-policy':
                rows=[r for r in rows if r['policy'] != 'old_packed']
                decl['policies']=[p for p in decl['policies'] if p != 'old_packed']
            else:
                for row in rows:
                    values=row['work'];n=row['n']
                    if mutation == 'old-drift' and row['policy']=='old_packed':values['field_1']+=1
                    elif mutation == 'other-field' and row['policy']=='composed':values['field_1']+=1
                    elif mutation in ('negative','over-bound','all-zero') and row['policy']=='composed':
                        values['contraction_vertex_visits']=3*n+{'negative':-1,'over-bound':2*n+1,'all-zero':0}[mutation]
                    elif mutation == 'boolean':values['field_0']=False
                    elif mutation == 'schema':values.pop('field_0')
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):a.work(rows,decl)

    def test_individual_zero_and_upper_bound_delta_are_valid_without_a_common_changed_value(self):
        rows,declaration=fixture(kind='work');first=a.key(rows[0])
        for row in rows:
            if row['policy']=='composed':
                row['work']['contraction_vertex_visits']=3*row['n']+(0 if a.key(row)==first else 2*row['n'])
        tables=a.work(rows,declaration)
        first_changed=next(r for r in tables['work'] if a.key(r)==first and r['counter']=='contraction_vertex_visits')
        self.assertTrue(first_changed['policies_equal'])  # True for this input only.
        self.assertEqual(first_changed['common_value'],'')  # Contract remains bounded, not globally exact.
        self.assertEqual(tables['composition_totals'][0]['inputs_with_positive_delta'],23)
        for row in tables['composition_deltas']:
            self.assertEqual(row['extra_visits'],0 if a.key(row)==first else row['upper_bound'])

    def test_phase_differences_add_exactly_and_zero_is_explicit(self):
        rows, declaration = fixture(kind='phase')
        tables = a.phase(rows, declaration)
        self.assertEqual({k: len(v) for k, v in tables.items()}, dict(phase_times=240, phase_deltas=120))
        groups = {}
        for row in tables['phase_deltas']:
            groups.setdefault(a.key(row), {})[row['phase']] = Fraction(row['exact_numerator'], row['exact_denominator'])
            if row['phase'] == 'zero':
                self.assertEqual(row['ratio_status'], 'both_zero')
                self.assertEqual(row['ratio_of_means'], '')
        for values in groups.values():
            self.assertEqual(sum(v for k, v in values.items() if k != 'total'), values['total'])
        rows[0]['phase_total_ns'] += 1
        with self.assertRaises(ValueError):
            a.phase(rows, declaration)

    def test_minimum_scan_uses_one_pass_counter_and_matches_work_identity(self):
        rows, declaration = fixture(kind='phase')
        work_rows, work_declaration = fixture(kind='work', policies=('old_packed', 'reference', 'composed'))
        table = a.minimum_scan_per_edge(rows, declaration, work_rows, work_declaration)
        self.assertEqual(len(table), 48)
        for result in table:
            self.assertEqual(result['events'], 2 * result['m'])
            self.assertEqual(result['counter'], 'contraction_edges')
        for row in work_rows:
            row['input_fingerprint'] += 1
        with self.assertRaises(ValueError):
            a.minimum_scan_per_edge(rows, declaration, work_rows, work_declaration)


if __name__ == '__main__':
    unittest.main()
