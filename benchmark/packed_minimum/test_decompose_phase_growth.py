#!/usr/bin/env python3
"""Small synthetic arithmetic checks; no experiment imports or native jobs."""
import copy
from fractions import Fraction
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('decomposition', Path(__file__).with_name('decompose_phase_growth.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def fixture(noise=True):
    raw = []; exported = []; work = []
    for f_index, family in enumerate(module.FAMILIES):
        for n in module.SIZES:
            for graph in module.GRAPHS:
                m = n*(16 if family == 'gnm_random' else 32)
                common = dict(family=family, n=n, m=m, N=n+m, graph_seed=graph, sampling_seed=3001,
                              input_fingerprint=f_index+n+graph, topology_fingerprint=n+graph)
                for counter in ('contraction_edges', 'lca_queries', *(f'unused_{i}' for i in range(63))):
                    work.append(dict(common, counter=counter, common_value=2*n,
                                     policies_equal='True', all_repetitions_equal='True'))
                for policy in module.POLICIES:
                    for rep in range(4):
                        phases = {p: {'wall_ns': n*(i+1)+(rep if noise else 0)}
                                  for i, p in enumerate(module.PHASES)}
                        phase_sum = sum(p['wall_ns'] for p in phases.values())
                        outside = n+(2*rep if noise else 0)
                        raw.append(dict(common, policy=policy, repetition=rep, warmup=rep == 0,
                                        phases=phases, phase_total_ns=phase_sum, wall_ns=phase_sum+outside))
                    for phase in module.ALL_PHASES:
                        if phase in module.PHASES:
                            fixed = n*(module.PHASES.index(phase)+1); coefficient = 1
                        elif phase == 'outside_collector':
                            fixed = n; coefficient = 2
                        else:
                            fixed = n*(sum(range(1, 21))+1); coefficient = 22
                        if not noise:
                            coefficient = 0
                        exported.append(dict(common, policy=policy, phase=phase, observations=3,
                                             minimum_ns=fixed+coefficient, median_ns=fixed+2*coefficient,
                                             mean_ns=fixed+2*coefficient, maximum_ns=fixed+3*coefficient,
                                             mean_ns_per_N=float(Fraction(fixed+2*coefficient, n+m))))
    return raw, exported, work


class DecompositionTests(unittest.TestCase):
    def test_exact_two_factor_identity_and_reversal(self):
        w0, r0, w1, r1 = map(Fraction, ('1/3', '7/5', '4/7', '9/11'))
        work, rate, delta = module.symmetric(w0, r0, w1, r1)
        self.assertEqual(work+rate, w1*r1-w0*r0)
        self.assertEqual(module.symmetric(w1, r1, w0, r0), (-work, -rate, -delta))
        self.assertEqual(module.symmetric(2, 3, 2, 5), (0, 4, 4))
        self.assertEqual(module.symmetric(2, 3, 4, 3), (6, 0, 6))

    def test_complete_matrix_and_exact_sum_with_negative_growth(self):
        tables = module.build_tables(*fixture())
        self.assertEqual({k: len(v) for k, v in tables.items()},
                         {'points': 1056, 'decomposition': 96, 'remaining': 408, 'totals': 24})
        self.assertEqual({r['n'] for r in tables['points']}, set(module.SIZES))
        self.assertEqual({r['first_n'] for r in tables['totals']}, {1024, 16384})
        self.assertEqual({r['policy'] for r in tables['totals']}, set(module.POLICIES))
        for row in tables['totals']:
            self.assertLess(row['total_delta_ns_per_N'], 0)
            self.assertEqual(sum(Fraction(row[k+'_exact']) for k in
                                 ('four_phase_work_ns_per_N', 'four_phase_rate_ns_per_N', 'remaining_ns_per_N')),
                             Fraction(row['total_delta_ns_per_N_exact']))

    def test_zero_growth_is_undefined_share(self):
        tables = module.build_tables(*fixture(noise=False))
        for row in tables['totals']:
            self.assertEqual(row['total_delta_ns_per_N_exact'], '0')
            self.assertFalse(row['total_delta_fraction_defined'])
            self.assertIsNone(row['four_phase_work_fraction'])
        for row in (*tables['decomposition'], *tables['remaining']):
            self.assertIsNone(row['fraction_of_total_delta'])

    def test_reject_incomplete_identity_phase_and_work_mutations(self):
        original = fixture()
        for mutation in ('missing-call', 'nonadditive', 'fingerprint', 'mean', 'work-duplicate',
                         'missing-identity', 'bool-identity', 'empty-events'):
            raw, exported, work = copy.deepcopy(original)
            if mutation == 'missing-call': raw.pop()
            elif mutation == 'nonadditive': raw[0]['phase_total_ns'] += 1
            elif mutation == 'fingerprint': work[0]['input_fingerprint'] += 1
            elif mutation == 'mean': exported[0]['mean_ns'] += 1
            elif mutation == 'work-duplicate': work.append(copy.deepcopy(work[0]))
            elif mutation == 'missing-identity': raw[0].pop('topology_fingerprint')
            elif mutation == 'bool-identity': raw[0]['topology_fingerprint'] = True
            else: work[0]['common_value'] = 0
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                module.build_tables(raw, exported, work)


if __name__ == '__main__':
    unittest.main(verbosity=2)
