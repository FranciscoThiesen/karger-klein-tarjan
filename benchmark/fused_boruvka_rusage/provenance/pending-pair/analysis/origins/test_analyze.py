"""Narrow pure arithmetic fixtures; no native loader call."""
from fractions import Fraction as Q
import unittest
import analyze as a


def arithmetic():
    return a.module(a.ARITHMETIC, a.ARITHMETIC_SHA, 'paired_counter_arithmetic_fixture')


def row(policy, n=16384, i=100, c=200):
    r = dict(policy=policy, family=a.FAMILIES[0], n=n, m=n-1, N=2*n-1, graph_seed=a.SEEDS[0],
             sampling_seed=3001, input_fingerprint=1, topology_fingerprint=2, case_index=0, order='AB',
             seed_size_order='ascending', position=0 if policy == 'reference' else 1,
             measured_calls=2, sum_instructions=i, sum_cycles=c, sum_wall_ns=400, sum_cpu_ns=300)
    values = dict(instructions_per_N=Q(i, 2*r['N']), cycles_per_N=Q(c, 2*r['N']),
                  cycles_per_instruction=Q(c,i), p_instruction_share=Q(1), p_cycle_share=Q(1),
                  p_time_share=None, user_tick_share=None, kernel_tick_share=None,
                  kernel_over_user_ticks=None, cpu_over_wall=Q(3,4),
                  wall_ns_per_N=Q(200,r['N']), cpu_ns_per_N=Q(150,r['N']))
    for kind in ('coherent_', 'median_call_'):
        for k,v in values.items():
            r[kind+k+'_exact'] = str(v) if v is not None else None
    return r


class PairedArithmeticTests(unittest.TestCase):
    def test_lower_cpi_with_more_total_cycles_is_retained(self):
        p = a.paired(row('reference', i=100, c=200), row('inplace', i=200, c=240))
        self.assertEqual(Q(p['inplace_over_reference_coherent_instructions_per_N_exact']), 2)
        self.assertEqual(Q(p['inplace_over_reference_coherent_cycles_per_instruction_exact']), Q(3,5))
        self.assertEqual(Q(p['inplace_over_reference_coherent_cycles_per_N_exact']), Q(6,5))
        self.assertIsNone(p['inplace_over_reference_coherent_kernel_tick_share_exact'])
        self.assertEqual(Q(p['inplace_over_reference_coherent_cpu_over_wall_exact']), 1)

    def test_medians_do_not_replace_coherent_factors(self):
        reference, candidate = row('reference'), row('inplace', i=120, c=220)
        reference['median_call_cycles_per_instruction_exact'] = '7/3'
        candidate['median_call_cycles_per_instruction_exact'] = '5/3'
        p = a.paired(reference, candidate)
        self.assertEqual(Q(p['inplace_over_reference_median_call_cycles_per_instruction_exact']), Q(5,7))
        self.assertEqual(Q(p['inplace_over_reference_coherent_cycles_per_instruction_exact']), Q(11,12))
        bad = dict(candidate, topology_fingerprint=3)
        with self.assertRaisesRegex(ValueError, 'paired input/order'):
            a.paired(reference, bad)

    def test_complete_pair_and_scale_matrices(self):
        rows = []
        for index, (f,g,n) in enumerate((f,g,n) for f in a.FAMILIES for g in a.SEEDS for n in a.SIZES):
            for policy in a.POLICIES:
                r = row(policy, n, i=n*(2 if policy == 'inplace' else 1), c=3*n)
                r.update(family=f, graph_seed=g, case_index=index,
                         seed_size_order='ascending' if g == a.SEEDS[0] else 'descending')
                rows.append(r)
        pairs, adjacent, endpoints = a.comparisons(rows, arithmetic())
        self.assertEqual((len(pairs),len(adjacent),len(endpoints)), (24,36,24))
        self.assertEqual({r['policy'] for r in adjacent}, set(a.POLICIES))
        self.assertEqual({r['n_lo'] for r in endpoints}, {1024,16384})
        for altered in (rows[:-1], rows[:-1]+[rows[0]]):
            with self.assertRaisesRegex(ValueError, 'complete 48-policy-case matrix'):
                a.comparisons(altered, arithmetic())


if __name__ == '__main__':
    unittest.main()
