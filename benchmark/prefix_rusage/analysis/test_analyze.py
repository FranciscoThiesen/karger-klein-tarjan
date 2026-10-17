"""Small arithmetic fixtures; prepared only, not executed during source preparation."""
from fractions import Fraction as Q
import unittest
import analyze as a


def call(n, repetition, i=10, c=20):
    row = dict(case_index=0, family=a.FAMILIES[0], n=n, m=n-1, graph_seed=a.SEEDS[0], sampling_seed=3001,
               input_fingerprint=7, topology_fingerprint=8, N=2*n-1, repetition=repetition,
               warmup=repetition == 0, pid=42, instructions=i, cycles=c, pinstructions=i,
               pcycles=c, user_time_mach=2, system_time_mach=0, user_ptime_mach=2,
               system_ptime_mach=0, wall_ns=100, cpu_ns=80)
    a.put_ratios(row, a.metrics(row, row['N']))
    return row


class ArithmeticTests(unittest.TestCase):
    def test_noncommuting_medians_and_coherent_identity(self):
        rows = [call(1024, 0, 999, 999), call(1024, 1, 10, 10), call(1024, 2, 30, 90)]
        result = a.aggregate(rows)
        self.assertEqual(Q(result['median_call_cycles_per_instruction_exact']), 2)
        self.assertEqual(Q(result['coherent_cycles_per_instruction_exact']), Q(5,2))
        self.assertEqual(result['sum_instructions'], 40)
        self.assertEqual(result['instructions_repeat_range'], 20)
        self.assertEqual(Q(result['instructions_repeat_range_over_mean_exact']), 1)
        self.assertEqual(Q(result['coherent_cycles_per_N_exact']),
                         Q(result['coherent_instructions_per_N_exact']) * Q(result['coherent_cycles_per_instruction_exact']))
        self.assertNotEqual(Q(result['median_call_cycles_per_N_exact']),
                            Q(result['median_call_instructions_per_N_exact']) * Q(result['median_call_cycles_per_instruction_exact']))

    def test_zero_tick_shares_remain_undefined(self):
        d = call(1024, 1)
        for k in ('user_time_mach', 'system_time_mach', 'user_ptime_mach', 'system_ptime_mach'):
            d[k] = 0
        values = a.metrics(d, d['N'])
        self.assertIsNone(values['p_time_share'])
        self.assertIsNone(values['kernel_tick_share'])
        self.assertIsNone(values['kernel_over_user_ticks'])
        self.assertEqual(values['p_instruction_share'], 1)
        self.assertIsNone(a.median([None, Q(1)]))

    def test_full_comparison_matrix_and_missing_case(self):
        rows = []
        for index, case in enumerate(a.cases()):
            group = []
            for rep in range(3):
                row = call(case['n'], rep, i=2*case['n']-1, c=(2*case['n']-1)*(index+1))
                row.update(case, case_index=index)
                group.append(row)
            rows.append(a.aggregate(group))
        adjacent = a.changes(rows, False)
        endpoints = a.changes(rows, True)
        self.assertEqual(len(adjacent), 18)
        self.assertEqual(len(endpoints), 12)
        self.assertEqual({r['n_lo'] for r in endpoints}, {1024, 16384})
        for row in adjacent+endpoints:
            self.assertEqual(Q(row['coherent_cycles_per_N_growth_exact']),
                             Q(row['coherent_instructions_per_N_growth_exact']) *
                             Q(row['coherent_cycles_per_instruction_growth_exact']))
        with self.assertRaisesRegex(ValueError, 'complete comparison matrix'):
            a.changes(rows[:-1], True)
        with self.assertRaisesRegex(ValueError, 'complete comparison matrix'):
            a.changes(rows[:-1]+[rows[0]], False)


if __name__ == '__main__':
    unittest.main()
