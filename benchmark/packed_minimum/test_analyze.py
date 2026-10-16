#!/usr/bin/env python3
"""Synthetic parser/arithmetic checks. Does not execute a compiler or solver."""
import copy
from fractions import Fraction
import math
import unittest

import analyze as a


def fixture(kind='reference', policies=('reference', 'packed')):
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
            factor = {'reference': 100, 'packed': 80, 'old_depth': 99}[policy]
            for rep in range(reps + 1):
                phases = {name: dict(wall_ns=(n + m) * factor * (i + 1) + rep)
                          for i, name in enumerate(('minimum_scan', 'other', 'zero'))}
                phases['zero']['wall_ns'] = 0
                total = sum(x['wall_ns'] for x in phases.values())
                rows.append(dict(case, m=m, policy=policy, repetition=rep, warmup=rep == 0,
                                 input_fingerprint=case['graph_seed'] + n,
                                 topology_fingerprint=case['graph_seed'] + n + 7,
                                 wall_ns=total + n, cpu_ns=(n + m) * factor + rep * 7,
                                 work={f'field_{i}': n * i for i in range(65)},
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
                row['wall_ns'] = ((100, 50, 6) if row['policy'] == 'packed' else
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

    def test_control_includes_direct_packed_to_unchanged(self):
        rows, declaration = fixture(policies=('reference', 'packed', 'old_depth'))
        tables = a.timing(rows, declaration)
        self.assertEqual({(r['numerator_policy'], r['denominator_policy']) for r in tables['pairs']},
                         {('packed', 'reference'), ('old_depth', 'reference'), ('packed', 'old_depth')})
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

    def test_work_compares_every_field_policy_and_warmup(self):
        rows, declaration = fixture(kind='work')
        tables = a.work(rows, declaration)
        self.assertEqual(len(tables['work']), 24 * 65)
        bad = copy.deepcopy(rows)
        bad[0]['work']['field_0'] = 1
        with self.assertRaises(ValueError):
            a.work(bad, declaration)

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
        work_rows, work_declaration = fixture(kind='work', policies=('old_depth', 'reference', 'packed'))
        for row in work_rows:
            row['work'].pop('field_64')
            row['work']['contraction_edges'] = 2 * row['m']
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
