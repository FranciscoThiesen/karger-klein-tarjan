#!/usr/bin/env python3
"""Synthetic parser/arithmetic checks. Does not execute a compiler or solver."""
import copy
from fractions import Fraction
import math
import unittest

import importlib.util
from pathlib import Path
_spec = importlib.util.spec_from_file_location('prefix_analysis_tested', Path(__file__).with_name('analyze.py'))
a = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(a)


def fixture(kind='reference', policies=None):
    if policies is None:
        policies = ('old_parent', 'reference', 'prefix') if kind == 'work' else ('reference', 'prefix')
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
            factor = {'reference': 100, 'prefix': 80, 'old_parent': 99}[policy]
            for rep in range(reps + 1):
                phases = {name: dict(wall_ns=(n + m) * factor * (i + 1) + rep)
                          for i, name in enumerate(('minimum_scan', 'other', 'zero'))}
                phases['zero']['wall_ns'] = 0
                total = sum(x['wall_ns'] for x in phases.values())
                rows.append(dict(case, m=m, policy=policy, repetition=rep, warmup=rep == 0,
                                 input_fingerprint=case['graph_seed'] + n,
                                 topology_fingerprint=case['graph_seed'] + n + 7,
                                 wall_ns=total + n, cpu_ns=(n + m) * factor + rep * 7,
                                 work={**dict.fromkeys(a.contract.WORK_FIELDS,0),
                                       'contraction_vertices': 2*n, 'contraction_edges': 2*m,
                                       'contraction_calls': 4, 'lca_queries': m, 'lca_calls': 1, 'path_max_height': 6,
                                       'lca_vertices': n, 'lca_euler_entries': 2*n-1,
                                       'initialized_slots': 5*n+(3*n if policy=='prefix' else 0),
                                       'lca_block_scan_visits': 2*n+(2*n if policy=='prefix' else 0)},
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
                row['wall_ns'] = ((100, 50, 6) if row['policy'] == 'prefix' else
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

    def test_control_includes_direct_prefix_to_unchanged_parent(self):
        rows, declaration = fixture(policies=('reference', 'prefix', 'old_parent'))
        tables = a.timing(rows, declaration)
        self.assertEqual({(r['numerator_policy'], r['denominator_policy']) for r in tables['pairs']},
                         {('prefix', 'reference'), ('old_parent', 'reference'), ('prefix', 'old_parent')})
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

    def test_even_synthetic_repetition_medians_remain_exact_rationals(self):
        rows,declaration=fixture();declaration['repetitions']=2
        rows=[r for r in rows if r['repetition']<=2]
        for row in rows:
            N=row['n']+row['m'];row['wall_ns']=row['cpu_ns']=N*(10+row['repetition'])
        tables=a.fits(rows,declaration)
        self.assertTrue(all(r['endpoint_time_per_N_ratio']==1 for r in tables['endpoint_growth']))
        for row in tables['fits']:
            if row['model']=='N':self.assertAlmostEqual(row['coefficient_ns'],11.5,places=10)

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

    def test_work_has_63_common_fields_and_two_exact_changed_policy_values(self):
        rows,declaration=fixture(kind='work');tables=a.work(rows,declaration)
        self.assertEqual({name:len(values) for name,values in tables.items()},
                         dict(work=24*65,prefix_deltas=24,prefix_totals=1,word_path_bound=24))
        for row in tables['work']:
            self.assertEqual(row['reference_value'],row['old_parent_value'])
            self.assertTrue(row['all_repetitions_equal'])
            if row['counter'] in a.contract.CHANGED_FIELDS:
                expected=3*row['n'] if row['counter']=='initialized_slots' else 2*row['n']
                rule='exact_plus_three_lca_vertices' if row['counter']=='initialized_slots' else 'exact_plus_two_lca_vertices'
                self.assertEqual(row['counter_contract'],rule)
                self.assertFalse(row['policies_equal'])
                self.assertEqual((row['common_value'],row['value_per_N']),('',''))
                self.assertEqual(row['prefix_minus_reference'],expected)
                self.assertEqual(row['expected_delta'],expected)
            else:
                self.assertEqual(row['counter_contract'],'exact_across_all_policies')
                self.assertTrue(row['policies_equal'])
                self.assertEqual(row['common_value'],row['reference_value'])
        summary=tables['prefix_totals'][0]
        self.assertEqual(summary['inputs_with_positive_delta'],24)
        self.assertEqual(summary['prefix_reference_exact_fields'],63)
        self.assertEqual(summary['old_parent_reference_exact_fields'],65)
        self.assertEqual(summary['added_initialized_slots'],summary['expected_initialized_slots_delta'])
        self.assertEqual(summary['added_initialized_slots'],3*summary['reference_lca_vertices'])
        self.assertEqual(summary['added_lca_block_scan_visits'],summary['expected_lca_block_scan_visits_delta'])
        self.assertEqual(summary['added_lca_block_scan_visits'],2*summary['reference_lca_vertices'])

    def test_word_path_bound_is_sufficient_not_a_measured_eligibility_count(self):
        rows,declaration=fixture(kind='work')
        result=a.work(rows,declaration)['word_path_bound']
        self.assertTrue(all(r['sufficient_word_path_guarantee'] and r['status']=='guaranteed_by_bound' for r in result))
        self.assertTrue(all(r['sufficient_label_bit_bound']==(r['n']-1).bit_length()+12 for r in result))
        for row in rows:row['work']['path_max_height']=40
        result=a.work(rows,declaration)['word_path_bound']
        self.assertTrue(all(not r['sufficient_word_path_guarantee'] and r['status']=='bound_inconclusive' for r in result))
        first=a.key(rows[0])
        for row in rows:
            if a.key(row)==first:
                row['work']['lca_calls']=row['work']['lca_vertices']=row['work']['lca_euler_entries']=0
                row['work']['path_max_height']=0
                row['work']['initialized_slots']=5*row['n']
                row['work']['lca_block_scan_visits']=2*row['n']
        result=a.work(rows,declaration)['word_path_bound']
        self.assertEqual(next(r for r in result if a.key(r)==first)['status'],'no_helpers')

    def test_work_rejects_old_control_repetition_exact_charge_and_dispatch_corruption(self):
        original,declaration=fixture(kind='work')
        for mutation in ('warmup','old-drift','other-field','negative','wrong-charge','one-charge','all-zero','missing-policy','boolean','schema'):
            rows=copy.deepcopy(original);decl=copy.deepcopy(declaration)
            if mutation=='warmup':rows[0]['work']['hash_insert_items']+=1
            elif mutation=='missing-policy':
                rows=[r for r in rows if r['policy']!='old_parent']
                decl['policies']=[p for p in decl['policies'] if p!='old_parent']
            else:
                for row in rows:
                    values=row['work'];n=row['n']
                    if mutation=='old-drift' and row['policy']=='old_parent':values['hash_insert_items']+=1
                    elif mutation=='other-field' and row['policy']=='prefix':values['hash_insert_items']+=1
                    elif mutation=='negative' and row['policy']=='prefix':values['initialized_slots']=5*n-1
                    elif mutation=='wrong-charge' and row['policy']=='prefix':values['initialized_slots']+=1
                    elif mutation=='one-charge' and row['policy']=='prefix':values['lca_block_scan_visits']=2*n
                    elif mutation=='all-zero':
                        values['lca_vertices']=values['lca_euler_entries']=0;values['initialized_slots']=5*n;values['lca_block_scan_visits']=2*n
                    elif mutation=='boolean':values['hash_insert_items']=False
                    elif mutation=='schema':values.pop('hash_insert_items')
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):a.work(rows,decl)

    def test_individual_zero_vertices_case_retains_explicit_changed_contract(self):
        rows,declaration=fixture(kind='work');first=a.key(rows[0])
        for row in rows:
            if a.key(row)==first:
                row['work']['lca_vertices']=row['work']['lca_euler_entries']=0
                row['work']['initialized_slots']=5*row['n']
                row['work']['lca_block_scan_visits']=2*row['n']
        tables=a.work(rows,declaration)
        changed=[r for r in tables['work'] if a.key(r)==first and r['counter'] in a.contract.CHANGED_FIELDS]
        self.assertEqual(len(changed),2)
        self.assertTrue(all(r['policies_equal'] and r['common_value']=='' and r['expected_delta']==0 for r in changed))
        self.assertEqual(tables['prefix_totals'][0]['inputs_with_positive_delta'],23)
        for row in tables['prefix_deltas']:
            expected=0 if a.key(row)==first else row['n']
            self.assertEqual(row['expected_initialized_slots_delta'],3*expected)
            self.assertEqual(row['expected_lca_block_scan_visits_delta'],2*expected)
            self.assertEqual(row['initialized_slots_delta'],3*expected)
            self.assertEqual(row['lca_block_scan_visits_delta'],2*expected)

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
        work_rows, work_declaration = fixture(kind='work', policies=('old_parent', 'reference', 'prefix'))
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
