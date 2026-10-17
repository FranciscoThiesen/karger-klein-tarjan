#!/usr/bin/env python3
"""Small paired extension of reviewed counter arithmetic; no native launches."""
import argparse
from fractions import Fraction as Q
import hashlib
import importlib.util
import json
from pathlib import Path

ADAPTER = Path('/private/tmp/kkt-fused-boruvka-rusage-prep/run.py')
ADAPTER_SHA = 'a4d72884a869d1d40c5e611813216c7a3b287da71eb2003b1acd0f237fd024ce'
ARITHMETIC = Path('/private/tmp/kkt-prefix-rusage-analysis-prep/analyze.py')
ARITHMETIC_SHA = '85e844084119074000792a703fca0afc796bc0450fc070d750b1f4fbee56d639'
POLICIES = ('reference', 'fused')
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (1024, 16384, 262144, 1048576)
IDENTITY = ('family', 'n', 'm', 'graph_seed', 'sampling_seed', 'input_fingerprint', 'topology_fingerprint')
METRICS = ('instructions_per_N', 'cycles_per_N', 'cycles_per_instruction',
           'p_instruction_share', 'p_cycle_share', 'p_time_share', 'user_tick_share',
           'kernel_tick_share', 'kernel_over_user_ticks', 'cpu_over_wall', 'wall_ns_per_N', 'cpu_ns_per_N')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def module(path, digest, name):
    need(type(digest) is str and len(digest) == 64, 'pending final dependency binding')
    need(sha(path) == digest, 'reviewed dependency drift: '+str(path))
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    need(sha(path) == digest, 'dependency changed during import')
    return value


def fraction(value):
    return Q(value) if value is not None else None


def put(row, key, value):
    row[key+'_exact'] = str(value) if value is not None else None
    row[key+'_decimal'] = float(value) if value is not None else None


def paired(reference, candidate):
    need(all(type(reference[k]) is type(candidate[k]) and reference[k] == candidate[k]
             for k in IDENTITY+('N', 'case_index', 'order')), 'paired input/order differs')
    need(reference['policy'] == 'reference' and candidate['policy'] == 'fused'
         and reference['measured_calls'] == candidate['measured_calls'] == 2
         and {reference['position'], candidate['position']} == {0, 1}, 'paired policy/call count')
    row = {k: reference[k] for k in ('case_index',)+IDENTITY+('N', 'order', 'seed_size_order')}
    row.update(reference_position=reference['position'], fused_position=candidate['position'],
               measured_calls_per_policy=2, excluded_warmup_calls_per_policy=1)
    for name in ('instructions', 'cycles', 'wall_ns', 'cpu_ns'):
        row['reference_sum_'+name] = reference['sum_'+name]
        row['fused_sum_'+name] = candidate['sum_'+name]
    growth = {}
    for kind in ('coherent_', 'median_call_'):
        for metric in METRICS:
            key = kind+metric
            a, b = fraction(reference[key+'_exact']), fraction(candidate[key+'_exact'])
            r = b/a if a is not None and b is not None and a != 0 else None
            delta = b-a if a is not None and b is not None else None
            put(row, 'reference_'+key, a)
            put(row, 'fused_'+key, b)
            put(row, 'fused_over_reference_'+key, r)
            put(row, 'fused_minus_reference_'+key, delta)
            growth[key] = r
    need(growth['coherent_cycles_per_N'] == growth['coherent_instructions_per_N'] *
         growth['coherent_cycles_per_instruction'], 'paired coherent factor identity')
    row['factor_identity_scope'] = 'coherent two-call totals only; not products of separate medians'
    return row


def comparisons(cases, arithmetic):
    keys = [(r['policy'], r['family'], r['graph_seed'], r['n']) for r in cases]
    wanted = {(p, f, g, n) for p in POLICIES for f in FAMILIES for g in SEEDS for n in SIZES}
    need(len(keys) == len(set(keys)) == 48 and set(keys) == wanted, 'complete 48-policy-case matrix')
    lookup = dict(zip(keys, cases))
    pairs = [paired(lookup['reference', f, g, n], lookup['fused', f, g, n])
             for f in FAMILIES for g in SEEDS for n in SIZES]
    adjacent, endpoints = [], []
    for policy in POLICIES:
        selected = [r for r in cases if r['policy'] == policy]
        adjacent.extend(dict(policy=policy, **r) for r in arithmetic.changes(selected, False))
        endpoints.extend(dict(policy=policy, **r) for r in arithmetic.changes(selected, True))
    need((len(pairs), len(adjacent), len(endpoints)) == (24, 36, 24), 'comparison row counts')
    return pairs, adjacent, endpoints


def tables(info, validated, receipts, arithmetic):
    need(arithmetic.METRICS == METRICS and arithmetic.IDENTITY == IDENTITY, 'arithmetic interface drift')
    need(len(validated) == 144 and len(info['captures']) == 48, 'complete paired capture required')
    children = {(item['case_index'], item['policy']): item for item in info['captures']}
    need(len(children) == 48 and len(receipts) == 48, 'duplicate/missing child binding')
    grouped = {key: [] for key in children}
    for item in validated:
        key = (item['case_index'], item['policy'])
        need(key in children and item['order'] == children[key]['order'], 'outer call binding')
        grouped[key].append(item['row'])
    all_calls, cases = [], []
    for key, child in children.items():
        raw_rows = grouped[key]
        need(len(raw_rows) == 3, 'each policy/input requires original three calls')
        previous, calls = None, []
        for rep, raw in enumerate(raw_rows):
            row = arithmetic.call_record(raw, child['case'], child['case_index'], rep, receipts[key], previous)
            previous = raw['rusage']
            calls.append(row)
            all_calls.append(dict(policy=child['policy'], order=child['order'], position=child['position'],
                                  launch_index=child['index'], **row))
        cases.append(dict(policy=child['policy'], order=child['order'], position=child['position'],
                          launch_index=child['index'], **arithmetic.aggregate(calls)))
    pairs, adjacent, endpoints = comparisons(cases, arithmetic)
    need(len(all_calls) == 144 and sum(r['warmup'] for r in all_calls) == 48, 'all warmups/calls retained')
    return dict(calls=all_calls, cases=cases, pairs=pairs, adjacent=adjacent, endpoints=endpoints)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--capture', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    need(type(ADAPTER_SHA) is str and len(ADAPTER_SHA) == 64, 'pending final adapter binding')
    arithmetic = module(ARITHMETIC, ARITHMETIC_SHA, 'fused_boruvka_rusage_reviewed_arithmetic')
    inputs = arithmetic.Inputs()
    for name in ('analyze.py', 'test_analyze.py', 'README.md'):
        inputs.read(Path(__file__).resolve().parent/name)
    inputs.read(ARITHMETIC, ARITHMETIC_SHA)
    inputs.read(ADAPTER, ADAPTER_SHA)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    status = dict(schema='kkt_fused_boruvka_rusage_arithmetic_v1', validation='running',
                  capture=str(args.capture.resolve()), input_sha256=inputs.bound, native_execution=False,
                  reference_policy='fresh_composed_prefix031', candidate_policy='fused',
                  comparison_scope='fresh selected031 composed/prefix control versus fused two retained-parallel rounds')
    try:
        adapter = module(ADAPTER, ADAPTER_SHA, 'fused_boruvka_rusage_strict_adapter')
        # Mandatory unchanged completed replay. This validates actual builds,
        # policies, native receipts, original rows and V6 scope; launches nothing.
        info, validated, proof, _ = adapter.load(args.capture.resolve())
        status['upstream_strict_replay_sha256'] = proof
        status['upstream_proof_scope'] = 'Full native graph replayed at entry; small direct inputs rechecked at completion.'
        inputs.read(args.capture, proof[str(args.capture.resolve())])
        declaration = args.capture.resolve().parent/'declaration.json'
        inputs.read(declaration, proof[str(declaration)])
        inputs.read(info['build_record'], info['build_record_sha256'])
        receipts = {}
        for child in info['captures']:
            path = Path(child['receipt'])
            receipts[child['case_index'], child['policy']] = inputs.json(path, proof[str(path)])
            for suffix in ('.stdout', '.stderr'):
                stream = path.with_suffix(suffix)
                inputs.read(stream, proof[str(stream)])
        result = tables(info, validated, receipts, arithmetic)
        for name, rows in result.items():
            arithmetic.write_csv(output/(name+'.csv'), rows)
        inputs.recheck()
        status.update(validation='pass', table_rows={k: len(v) for k,v in result.items()},
                      output_sha256={name+'.csv': sha(output/(name+'.csv')) for name in result},
                      warmup_rows=48, measured_rows=96, rows_removed=0, rows_adjusted=0,
                      exact_identity='per-call, coherent policy totals and coherent fused/reference ratios only',
                      classifications='diagnostic only; no CI, complexity fit, timing certification or CPI-only win',
                      counter_caveat='A lower C/I can result from more instructions; assess I/N and total C/N together.',
                      host_quietness='unverified', overhead_subtracted=False,
                      replication='Two calls share each process. AB/BA controls one order effect, not host state.')
    except BaseException as error:
        status.update(validation='failed', error=repr(error))
        raise
    finally:
        with (output/'analysis.json').open('x') as f:
            json.dump(status, f, indent=2)
            f.write('\n')
    print(json.dumps({'validation': status['validation'], 'table_rows': status['table_rows']}))


if __name__ == '__main__':
    main()
