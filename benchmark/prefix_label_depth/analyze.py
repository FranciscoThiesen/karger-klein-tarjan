#!/usr/bin/env python3
"""Complete-case prefix-label depth queries screen arithmetic. Reads data; never launches native work."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
_contract_spec=importlib.util.spec_from_file_location('prefix_analysis_contract',HERE/'contract.py')
contract=importlib.util.module_from_spec(_contract_spec);_contract_spec.loader.exec_module(contract)
CASE = ('family', 'n', 'graph_seed', 'sampling_seed')
IDENTITY = (*CASE, 'm', 'input_fingerprint', 'topology_fingerprint')
CLOCKS = ('wall_ns', 'cpu_ns')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def key(row):
    return tuple(row[name] for name in CASE) + (row.get('size_order', ''),)


def ident(row):
    return {**{name: row[name] for name in IDENTITY},
            **({'size_order': row['size_order']} if 'size_order' in row else {})}


def comparisons(policies):
    require('reference' in policies, 'missing reference policy')
    result = [(p, 'reference') for p in policies if p != 'reference']
    if 'old_parent' in policies and 'prefix' in policies:
        result.append(('prefix', 'old_parent'))
    return result


def validate(rows, declaration):
    cases, policies, reps = (declaration[k] for k in ('cases', 'policies', 'repetitions'))
    require(type(reps) is int and reps >= 1, 'invalid repetition count')
    require(len({key(c) for c in cases}) == len(cases), 'duplicate declared input')
    require(len(set(policies)) == len(policies), 'duplicate declared policy')
    expected = {(key(c), p, r) for c in cases for p in policies for r in range(reps + 1)}
    actual = {}
    for row in rows:
        rep = row['repetition']
        require(type(rep) is int and row['warmup'] is (rep == 0), 'invalid repetition/warmup')
        k = (key(row), row['policy'], rep)
        require(k not in actual, 'duplicate native row')
        require(all(type(row[c]) is int and row[c] > 0 for c in CLOCKS), 'invalid elapsed duration')
        require(type(row['m']) is int and row['m'] >= 0 and row['n'] > 0, 'invalid graph size')
        actual[k] = row
    require(set(actual) == expected, 'incomplete or unexpected native matrix')
    for case in cases:
        identities = {tuple(actual[(key(case), p, r)][x] for x in IDENTITY)
                      for p in policies for r in range(reps + 1)}
        require(len(identities) == 1, 'graph fingerprint/size mismatch')
    return actual


def outcomes(values):
    return dict(observations=len(values), wins=sum(v < 1 for v in values),
                ties=sum(v == 1 for v in values), losses=sum(v > 1 for v in values),
                minimum=float(min(values)), median=float(statistics.median(values)),
                maximum=float(max(values)))


def timing(rows, declaration):
    by = validate(rows, declaration)
    reps, policies = declaration['repetitions'], declaration['policies']
    times, pairs, cases = [], [], []
    for case in declaration['cases']:
        identity = ident(by[(key(case), policies[0], 1)])
        N = identity['n'] + identity['m']
        for clock in CLOCKS:
            values = {p: [by[(key(case), p, r)][clock] for r in range(1, reps + 1)]
                      for p in policies}
            for policy, durations in values.items():
                median = statistics.median(durations)
                times.append(dict(identity, N=N, policy=policy, clock=clock,
                                  observations=reps, minimum_ns=min(durations), median_ns=median,
                                  mean_ns=statistics.mean(durations), maximum_ns=max(durations),
                                  median_ns_per_N=median / N))
            for numerator, denominator in comparisons(policies):
                ratios = []
                for rep, (num, den) in enumerate(zip(values[numerator], values[denominator]), 1):
                    ratio = Fraction(num, den)
                    ratios.append(ratio)
                    pairs.append(dict(identity, N=N, clock=clock, numerator_policy=numerator,
                                      denominator_policy=denominator, repetition=rep,
                                      numerator_ns=num, denominator_ns=den, ratio=float(ratio),
                                      exact_numerator=ratio.numerator, exact_denominator=ratio.denominator))
                num_median, den_median = (statistics.median(values[p]) for p in (numerator, denominator))
                cases.append(dict(identity, N=N, clock=clock, numerator_policy=numerator,
                                  denominator_policy=denominator, **outcomes(ratios),
                                  numerator_median_ns=num_median, denominator_median_ns=den_median,
                                  median_paired_ratio=float(statistics.median(ratios)),
                                  ratio_of_separate_medians=num_median / den_median))
    return dict(times=times, pairs=pairs, cases=cases)


def fits(rows, declaration):
    """Zero-intercept least squares on all declared sizes; not library BigO output."""
    validate(rows, declaration)
    groups = defaultdict(list)
    for row in rows:
        if not row['warmup']:
            for clock in CLOCKS:
                groups[(row['family'], row['graph_seed'], row['sampling_seed'], row['policy'], clock,
                        row.get('size_order', ''))].append(row)
    results, residuals, growth = [], [], []
    for (family, graph, seed, policy, clock, order), group in groups.items():
        group.sort(key=lambda r: (r['n'], r['repetition']))
        sizes = sorted({r['n'] for r in group})
        require(len(sizes) >= 2, 'need at least two sizes for fit')
        common = dict(family=family, graph_seed=graph, sampling_seed=seed, policy=policy, clock=clock)
        if order:
            common['size_order'] = order
        points_by_size = {n: [r for r in group if r['n'] == n] for n in sizes}
        require(all(len(v) == declaration['repetitions'] for v in points_by_size.values()), 'fit repetition mismatch')
        low, high = (points_by_size[n] for n in (sizes[0], sizes[-1]))
        low_rate = statistics.median(Fraction(r[clock]) for r in low) / (low[0]['n'] + low[0]['m'])
        high_rate = statistics.median(Fraction(r[clock]) for r in high) / (high[0]['n'] + high[0]['m'])
        growth.append(dict(common, smallest_n=sizes[0], largest_n=sizes[-1],
                           smallest_median_ns_per_N=float(low_rate), largest_median_ns_per_N=float(high_rate),
                           endpoint_time_per_N_ratio=float(high_rate / low_rate)))
        for aggregate in ('all_calls', 'size_means', 'size_medians'):
            if aggregate == 'all_calls':
                points = [(r['n'], r['n'] + r['m'], r['repetition'], Fraction(r[clock])) for r in group]
            else:
                points = []
                for n, values in points_by_size.items():
                    ys = [Fraction(r[clock]) for r in values]
                    y = sum(ys) / len(ys) if aggregate == 'size_means' else statistics.median(ys)
                    points.append((n, values[0]['n'] + values[0]['m'], 0, y))
            scores = []
            for model in ('N', 'NlgN'):
                basis = [N if model == 'N' else N * math.log2(N) for _, N, _, _ in points]
                scale = max(basis)
                xs, ys = [x / scale for x in basis], [float(p[3]) for p in points]
                coefficient = math.fsum(x * y for x, y in zip(xs, ys)) / math.fsum(x * x for x in xs)
                errors = [y - coefficient * x for x, y in zip(xs, ys)]
                rms = math.sqrt(math.fsum(e * e for e in errors) / len(errors)) / statistics.mean(ys)
                entry = dict(common, aggregation=aggregate, model=model, distinct_sizes=len(sizes),
                             observations=len(points), coefficient_ns=coefficient / scale, normalized_rms=rms)
                scores.append(entry)
                for (n, N, rep, y), x, error in zip(points, xs, errors):
                    residuals.append(dict(entry, n=n, N=N, repetition=rep, observed_ns=float(y),
                                          observed_exact_numerator=y.numerator, observed_exact_denominator=y.denominator,
                                          predicted_ns=coefficient * x, residual_ns=error))
            best = min(scores, key=lambda r: r['normalized_rms'])['model']
            for entry in scores:
                entry['selected_between_two'] = entry['model'] == best
            results.extend(scores)
    return dict(fits=results, residuals=residuals, endpoint_growth=growth)


def work(rows, declaration):
    """63 exact fields, +3V initialized scalar slots and +2V traversal visits."""
    by=validate(rows,declaration)
    require(set(declaration['policies'])=={'old_parent','reference','prefix'},'all three work policies required')
    result,deltas,eligibility=[],[],[]
    for case in declaration['cases']:
        reference=by[(key(case),'reference',1)];values={}
        for policy in declaration['policies']:
            first=by[(key(case),policy,1)]['work']
            require(all(by[(key(case),policy,rep)]['work']==first for rep in range(declaration['repetitions']+1)),
                    'work differs between repetitions of one policy')
            values[policy]=first
        try:vertices=contract.equal_work(values)
        except RuntimeError as error:raise ValueError(str(error)) from error
        old,baseline,candidate=(values[p] for p in ('old_parent','reference','prefix'))
        N=reference['n']+reference['m'];identity=dict(ident(reference),N=N)
        bound=(reference['n']-1).bit_length()+2*baseline['path_max_height']
        has_helpers=baseline['lca_calls']>0
        eligibility.append(dict(identity,lca_calls=baseline['lca_calls'],path_max_height=baseline['path_max_height'],
            sufficient_label_bit_bound=bound,sufficient_word_path_guarantee=has_helpers and bound<=64,
            status='guaranteed_by_bound' if has_helpers and bound<=64 else 'bound_inconclusive' if has_helpers else 'no_helpers',
            interpretation='sufficient source-derived guarantee; not measured label width or fallback frequency'))
        deltas.append(dict(identity,reference_lca_vertices=vertices,
            expected_initialized_slots_delta=3*vertices,expected_lca_block_scan_visits_delta=2*vertices,
            initialized_slots_delta=candidate['initialized_slots']-baseline['initialized_slots'],
            lca_block_scan_visits_delta=candidate['lca_block_scan_visits']-baseline['lca_block_scan_visits'],
            expected_initialized_slots_delta_per_N=3*vertices/N,
            expected_lca_block_scan_visits_delta_per_N=2*vertices/N,positive_dispatch_witness=vertices>0))
        for name in contract.WORK_FIELDS:
            value=baseline[name];special=name in contract.CHANGED_FIELDS
            rule = ('exact_plus_three_lca_vertices' if name=='initialized_slots' else
                    'exact_plus_two_lca_vertices' if name=='lca_block_scan_visits' else 'exact_across_all_policies')
            result.append(dict(identity,counter=name,counter_contract=rule,
                reference_value=value,prefix_value=candidate[name],old_parent_value=old[name],
                reference_value_per_N=value/N,prefix_value_per_N=candidate[name]/N,old_parent_value_per_N=old[name]/N,
                common_value='' if special else value,value_per_N='' if special else value/N,
                prefix_minus_reference=candidate[name]-value,expected_delta=contract.expected_delta(name,baseline),
                policies_equal=value==candidate[name],old_parent_reference_equal=True,all_repetitions_equal=True))
    require(any(r['positive_dispatch_witness'] for r in deltas),'no positive prefix dispatch witness')
    totals=[dict(inputs=len(deltas),inputs_with_positive_delta=sum(r['positive_dispatch_witness'] for r in deltas),
                 added_initialized_slots=sum(r['initialized_slots_delta'] for r in deltas),
                 added_lca_block_scan_visits=sum(r['lca_block_scan_visits_delta'] for r in deltas),
                 expected_initialized_slots_delta=sum(r['expected_initialized_slots_delta'] for r in deltas),
                 expected_lca_block_scan_visits_delta=sum(r['expected_lca_block_scan_visits_delta'] for r in deltas),
                 reference_lca_vertices=sum(r['reference_lca_vertices'] for r in deltas),
                 old_parent_reference_exact_fields=65,prefix_reference_exact_fields=63,
                 exact_delta_fields='initialized_slots,lca_block_scan_visits',
                 rule='initialized_slots += 3*reference.lca_vertices; lca_block_scan_visits += 2*reference.lca_vertices')]
    return dict(work=result,prefix_deltas=deltas,prefix_totals=totals,word_path_bound=eligibility)


def phase(rows, declaration):
    by = validate(rows, declaration)
    reps, policies = declaration['repetitions'], declaration['policies']
    times, deltas = [], []
    for case in declaration['cases']:
        example = by[(key(case), policies[0], 1)]
        identity = ident(example)
        N = example['n'] + example['m']
        names = tuple(example['phases'])
        values = {}
        for policy in policies:
            for rep in range(reps + 1):
                row = by[(key(case), policy, rep)]
                require(set(row['phases']) == set(names), 'phase inventory mismatch')
                require(sum(x['wall_ns'] for x in row['phases'].values()) == row['phase_total_ns'], 'phase sum mismatch')
                require(row['wall_ns'] >= row['phase_total_ns'], 'negative phase residual')
            for name in (*names, 'outside_collector', 'total'):
                durations = []
                for rep in range(1, reps + 1):
                    row = by[(key(case), policy, rep)]
                    durations.append(row['wall_ns'] if name == 'total' else
                                     row['wall_ns'] - row['phase_total_ns'] if name == 'outside_collector' else
                                     row['phases'][name]['wall_ns'])
                values[(policy, name)] = durations
                times.append(dict(identity, N=N, policy=policy, phase=name, observations=reps,
                                  minimum_ns=min(durations), median_ns=statistics.median(durations),
                                  mean_ns=statistics.mean(durations), maximum_ns=max(durations),
                                  mean_ns_per_N=float(Fraction(sum(durations), reps * N))))
        for numerator, denominator in comparisons(policies):
            parts = {}
            for name in (*names, 'outside_collector', 'total'):
                num, den = (sum(values[(p, name)]) for p in (numerator, denominator))
                delta = Fraction(num - den, reps * N)
                parts[name] = delta
                deltas.append(dict(identity, N=N, phase=name, numerator_policy=numerator,
                                   denominator_policy=denominator, mean_delta_ns_per_N=float(delta),
                                   exact_numerator=delta.numerator, exact_denominator=delta.denominator,
                                   ratio_of_means=num / den if den else '',
                                   ratio_status='defined' if den else 'both_zero' if not num else 'zero_denominator'))
            require(sum(v for k, v in parts.items() if k != 'total') == parts['total'], 'phase differences not additive')
    return dict(phase_times=times, phase_deltas=deltas)


def minimum_scan_per_edge(rows, declaration, work_rows, work_declaration):
    """Normalize by actual minimum-scan iterations, not all contraction passes."""
    by = validate(rows, declaration)
    work_by = validate(work_rows, work_declaration)
    work(work_rows, work_declaration)
    result = []
    for case in declaration['cases']:
        counts = work_by[(key(case), 'reference', 1)]
        edges = counts['work']['contraction_edges']
        require(edges > 0, 'missing minimum-scan loop events')
        for policy in declaration['policies']:
            durations = []
            for rep in range(1, declaration['repetitions'] + 1):
                row = by[(key(case), policy, rep)]
                require(ident(row) == ident(counts), 'phase/work input identity mismatch')
                durations.append(row['phases']['minimum_scan']['wall_ns'])
            result.append(dict(ident(counts), policy=policy,
                               counter='contraction_edges', events=edges, observations=len(durations),
                               minimum_ns_per_edge=min(durations) / edges,
                               median_ns_per_edge=statistics.median(durations) / edges,
                               mean_ns_per_edge=float(Fraction(sum(durations), len(durations) * edges)),
                               maximum_ns_per_edge=max(durations) / edges))
    return result


def write_csv(path, rows):
    require(rows, 'empty output table')
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--work', type=Path, help='Matched work capture for phase ns/minimum-edge diagnostics')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    # Runner.load performs immutable input/build/receipt/raw-row validation.
    spec = importlib.util.spec_from_file_location('prefix_capture_validator', HERE / 'run.py')
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    info, rows, bound = runner.load(args.capture.resolve())
    for artifact in (Path(__file__).resolve(), HERE/'test_analyze.py', HERE/'ANALYSIS.md', HERE/'contract.py'):
        digest = sha(artifact)
        require(str(artifact) not in bound or bound[str(artifact)] == digest, 'analysis source provenance conflict')
        bound[str(artifact)] = digest
    declaration = info['declaration']
    validate(rows, declaration)
    work_info, work_rows = None, None
    if args.work:
        require(declaration['instrumentation'] == 'phase', '--work is only for phase analysis')
        work_info, work_rows, work_bound = runner.load(args.work.resolve())
        require(work_info['build_record_sha256'] == info['build_record_sha256'], 'phase/work builds differ')
        require(work_info['declaration']['instrumentation'] == 'work', 'not a work capture')
        for path, digest in work_bound.items():
            require(path not in bound or bound[path] == digest, 'conflicting phase/work provenance')
            bound[path] = digest
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='kkt_prefix_analysis_v1', validation='running', native_execution=False,
                  capture=str(args.capture.resolve()), input_sha256=bound, invocation=sys.argv,
                  rows_removed=0, rows_adjusted=0, warmups_in_fit=False,
                  pairing='Same graph and repetition labels in separate policy processes; not simultaneous trials.',
                  model_note='Independent two-model zero-intercept least squares on all declared screen sizes; not actual Google Benchmark output.',
                  reference_policy='Explicitly bound accepted parent policy; old_parent is its unchanged-source control.',
                  work_note='63 exact fields; initialized_slots increases by 3*reference.lca_vertices and lca_block_scan_visits by 2*reference.lca_vertices.',
                  scope='Declared smoke/work/timing/phase/control screen only; no automatic expansion.')
    try:
        kind = declaration['instrumentation']
        if kind == 'work':
            tables = work(rows, declaration)
        elif kind == 'phase':
            tables = phase(rows, declaration)
            if work_rows is not None:
                tables['minimum_scan_per_edge'] = minimum_scan_per_edge(rows, declaration, work_rows, work_info['declaration'])
        else:
            require(kind == 'reference', 'unsupported capture kind')
            tables = timing(rows, declaration)
            tables.update(fits(rows, declaration))
        for name, table in tables.items():
            write_csv(out / (name + '.csv'), table)
        (out / 'all_raw_rows.json').write_text(json.dumps(rows, indent=2, allow_nan=False) + '\n')
        runner.base.recheck(bound)
        result.update(validation='pass', raw_rows=len(rows), warmup_rows=sum(r['warmup'] for r in rows),
                      tables={name: len(table) for name, table in tables.items()})
    except BaseException as error:
        result.update(validation='failed', error=repr(error))
        raise
    finally:
        result['output_sha256'] = {p.name: sha(p) for p in out.iterdir() if p.is_file()}
        (out / 'analysis.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: result[k] for k in ('validation', 'raw_rows', 'warmup_rows', 'tables')}))


if __name__ == '__main__':
    main()
