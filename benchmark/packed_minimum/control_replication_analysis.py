#!/usr/bin/env python3
"""Analyze the fixed-input, six-permutation control without pooling campaigns."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import statistics


POLICIES = ('old_depth', 'reference', 'packed')
CLOCKS = ('wall_ns', 'cpu_ns')
COMPARISONS = (('old_depth', 'reference'), ('packed', 'reference'), ('packed', 'old_depth'))
IDENTITY = ('family', 'n', 'graph_seed', 'sampling_seed', 'm',
            'input_fingerprint', 'topology_fingerprint')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def describe(values):
    require(bool(values), 'empty summary')
    return dict(observations=len(values), minimum=float(min(values)),
                median=float(statistics.median(values)), maximum=float(max(values)))


def ratios(values):
    return dict(describe(values), wins=sum(x < 1 for x in values),
                ties=sum(x == 1 for x in values), losses=sum(x > 1 for x in values))


def analyze(rows):
    """Use process medians as the repeated units; keep individual calls too."""
    require(len(rows) == 72, 'expected 18 processes with four calls each')
    identities = {tuple(row[k] for k in IDENTITY) for row in rows}
    require(len(identities) == 1, 'input identity changed')
    identity = dict(zip(IDENTITY, next(iter(identities))))
    require((identity['family'], identity['n'], identity['graph_seed'],
             identity['sampling_seed'], identity['m']) ==
            ('leaf_shuffled4', 1048576, 19000013, 3001, 33554432),
            'not the predeclared control input')
    by = {}
    positions = {}
    orders = {}
    for row in rows:
        block, pos, policy, rep = (row[k] for k in ('block', 'position', 'policy', 'repetition'))
        require(type(block) is int and block in range(6), 'invalid block')
        require(type(pos) is int and pos in range(3), 'invalid position')
        require(policy in POLICIES, 'invalid policy')
        require(type(rep) is int and rep in range(4), 'invalid repetition')
        require(row['warmup'] is (rep == 0), 'warmup marker differs')
        require(all(type(row[c]) is int and row[c] > 0 for c in CLOCKS), 'invalid clock')
        key = (block, policy, rep)
        require(key not in by, 'duplicate raw call')
        by[key] = row
        require(positions.setdefault((block, policy), pos) == pos, 'process position changed')
    expected = {(b, p, r) for b in range(6) for p in POLICIES for r in range(4)}
    require(set(by) == expected, 'incomplete control matrix')
    for block in range(6):
        require({positions[(block, p)] for p in POLICIES} == {0, 1, 2}, 'duplicate position')
        orders[block] = tuple(sorted(POLICIES, key=lambda p: positions[(block, p)]))
    require(len(set(orders.values())) == 6, 'not all six policy permutations')

    processes, trials, blocks, summaries, position_summaries = [], [], [], [], []
    medians = {}
    block_ratios = defaultdict(list)
    for block in range(6):
        for clock in CLOCKS:
            durations = {p: [by[(block, p, rep)][clock] for rep in range(1, 4)] for p in POLICIES}
            for policy, values in durations.items():
                median = statistics.median(values)
                medians[(block, policy, clock)] = median
                processes.append(dict(identity, block=block, order='>'.join(orders[block]),
                                      policy=policy, position=positions[(block, policy)], clock=clock,
                                      calls=3, minimum_ns=min(values), median_ns=median,
                                      maximum_ns=max(values)))
            for num, den in COMPARISONS:
                values = []
                common = dict(identity, block=block, order='>'.join(orders[block]), clock=clock,
                              numerator_policy=num, denominator_policy=den,
                              numerator_position=positions[(block, num)],
                              denominator_position=positions[(block, den)])
                for rep, (a, b) in enumerate(zip(durations[num], durations[den]), 1):
                    value = Fraction(a, b)
                    values.append(value)
                    trials.append(dict(common, repetition=rep, numerator_ns=a, denominator_ns=b,
                                       ratio=float(value), exact_numerator=value.numerator,
                                       exact_denominator=value.denominator))
                a, b = medians[(block, num, clock)], medians[(block, den, clock)]
                value = Fraction(a, b)
                block_ratios[(num, den, clock)].append(value)
                blocks.append(dict(common, **ratios(values), numerator_median_ns=a,
                                   denominator_median_ns=b, median_paired_trial_ratio=float(statistics.median(values)),
                                   ratio_of_process_medians=float(value)))

    for clock in CLOCKS:
        for num, den in COMPARISONS:
            values = block_ratios[(num, den, clock)]
            a = statistics.median(medians[(block, num, clock)] for block in range(6))
            b = statistics.median(medians[(block, den, clock)] for block in range(6))
            summaries.append(dict(identity, clock=clock, numerator_policy=num, denominator_policy=den,
                                  **ratios(values), numerator_processes=6, denominator_processes=6,
                                  calls_per_process=3, numerator_median_of_process_medians_ns=a,
                                  denominator_median_of_process_medians_ns=b,
                                  ratio_of_separate_process_medians=a/b,
                                  median_of_block_ratios=float(statistics.median(values))))
        for policy in POLICIES:
            for pos in range(3):
                selected = [medians[(block, policy, clock)] for block in range(6)
                            if positions[(block, policy)] == pos]
                require(len(selected) == 2, 'position imbalance')
                position_summaries.append(dict(identity, clock=clock, policy=policy, position=pos,
                                                **describe(selected), unit='process_median_ns'))
    return dict(processes=processes, trials=trials, blocks=blocks, summary=summaries,
                positions=position_summaries)


def write_csv(path, rows):
    require(bool(rows), 'empty CSV')
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), 'output must be a new directory')
    # The strict driver loader authenticates source, binary, receipt and raw data
    # before this analyzer derives any statistics.
    import control_replication
    info, rows, bound = control_replication.load(args.capture)
    result = analyze(rows)
    args.output.mkdir(parents=True)
    for name, values in result.items():
        write_csv(args.output/(name+'.csv'), values)
    (args.output/'all_raw_rows.json').write_text(json.dumps(rows, indent=2)+'\n')
    hashes = {path.name: sha(path) for path in args.output.iterdir() if path.is_file()}
    metadata = dict(schema='kkt_packed_control_replication_analysis_v1', validation='pass',
                    native_execution=False, capture=str(args.capture.resolve()),
                    input_sha256=bound, analyzer_sha256=sha(__file__),
                    rows=len(rows), warmup_rows=sum(row['warmup'] for row in rows),
                    timed_rows=sum(not row['warmup'] for row in rows),
                    processes=18, processes_per_policy=6,
                    observed_block_orders=[r['order'] for r in result['processes'][::6]],
                    output_sha256=hashes,
                    interpretation='Separate control campaign; no old measurements pooled. '
                    'Matched trial labels are not the same machine state. Repeated units '
                    'are six fresh processes per policy, with three timed calls per process. '
                    'Position summaries have two process medians each. No equivalence test '
                    'or statistical significance is inferred from these descriptive ratios.')
    (args.output/'analysis.json').write_text(json.dumps(metadata, indent=2)+'\n')
    print(json.dumps({k: metadata[k] for k in ('schema', 'validation', 'rows', 'timed_rows', 'processes')}))


if __name__ == '__main__':
    main()
