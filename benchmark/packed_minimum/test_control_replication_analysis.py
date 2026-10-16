#!/usr/bin/env python3
"""Synthetic arithmetic tests; never invoke native tools."""
import copy
import itertools
import unittest

import control_replication_analysis as analysis


def fixture():
    rows = []
    for block, order in enumerate(itertools.permutations(analysis.POLICIES)):
        for position, policy in enumerate(order):
            base = {'old_depth': 1000, 'reference': 1100, 'packed': 800}[policy]
            for rep in range(4):
                rows.append(dict(family='leaf_shuffled4', n=1048576, graph_seed=19000013,
                                 sampling_seed=3001, m=33554432, input_fingerprint=123,
                                 topology_fingerprint=456, block=block, position=position,
                                 policy=policy, repetition=rep, warmup=rep == 0,
                                 wall_ns=base+rep+block, cpu_ns=base+2*rep+block))
    return rows


class ReplicationAnalysis(unittest.TestCase):
    def test_full_tables_preserve_units(self):
        result = analysis.analyze(fixture())
        self.assertEqual({key: len(value) for key, value in result.items()},
                         dict(processes=36, trials=108, blocks=36, summary=6, positions=18))
        for row in result['summary']:
            self.assertEqual(row['observations'], 6)
            self.assertEqual(row['numerator_processes'], 6)
            self.assertEqual(row['denominator_processes'], 6)
        self.assertTrue(all(row['observations'] == 2 for row in result['positions']))

    def test_statistics_are_distinct_and_losses_remain(self):
        rows = fixture()
        for row in rows:
            if row['block'] == 0 and row['repetition']:
                rep = row['repetition']-1
                if row['policy'] == 'old_depth':
                    row['wall_ns'] = [1, 100, 101][rep]
                elif row['policy'] == 'reference':
                    row['wall_ns'] = [2, 3, 102][rep]
        result = analysis.analyze(rows)
        block = next(r for r in result['blocks'] if r['block'] == 0 and r['clock'] == 'wall_ns'
                     and r['numerator_policy'] == 'old_depth' and r['denominator_policy'] == 'reference')
        self.assertEqual(block['ratio_of_process_medians'], 100/3)
        self.assertEqual(block['median_paired_trial_ratio'], 101/102)
        self.assertEqual(block['losses'], 1)
        summary = next(r for r in result['summary'] if r['clock'] == 'wall_ns'
                       and r['numerator_policy'] == 'old_depth' and r['denominator_policy'] == 'reference')
        self.assertEqual(summary['losses'], 1)

    def test_warmups_never_change_summaries(self):
        rows = fixture()
        before = analysis.analyze(rows)
        for row in rows:
            if row['warmup']:
                row['wall_ns'] = 10**15
                row['cpu_ns'] = 10**15
        self.assertEqual(before, analysis.analyze(rows))

    def test_bad_matrices_fail_closed(self):
        for mutation in ('missing', 'duplicate', 'identity', 'position', 'warmup', 'clock', 'permutation'):
            with self.subTest(mutation=mutation):
                rows = fixture()
                if mutation == 'missing': rows.pop()
                elif mutation == 'duplicate': rows[-1] = copy.deepcopy(rows[0])
                elif mutation == 'identity': rows[-1]['input_fingerprint'] += 1
                elif mutation == 'position': rows[-1]['position'] = (rows[-1]['position']+1) % 3
                elif mutation == 'warmup': rows[-1]['warmup'] = True
                elif mutation == 'clock': rows[-1]['cpu_ns'] = 0
                elif mutation == 'permutation':
                    first_positions = {r['policy']: r['position'] for r in rows if r['block'] == 0}
                    for row in rows:
                        if row['block'] == 1: row['position'] = first_positions[row['policy']]
                with self.assertRaises(ValueError):
                    analysis.analyze(rows)


if __name__ == '__main__':
    unittest.main()
