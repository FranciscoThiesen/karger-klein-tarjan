#!/usr/bin/env python3
"""Whole-call accounting from raw observations; no fitting or sample trimming.

The independent checker does not import this module. Exact rational exports are
the authority for derived quantities; decimal columns are for reading/plotting.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[2]
COUNTERS = ('user_time_mach', 'system_time_mach', 'instructions', 'cycles',
            'user_ptime_mach', 'system_ptime_mach', 'pinstructions', 'pcycles')
CLOCKS = ('cpu_ns', 'wall_ns', 'continuous_ns')
FACTORS = ('instructions_per_item', 'cycles_per_instruction', 'cycles_per_item',
           'cpu_ns_per_item', 'wall_ns_per_item', 'cycles_per_cpu_ns')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rational(value):
    value = Fraction(value)
    return dict(numerator=value.numerator, denominator=value.denominator, value=float(value))


def decode(value):
    return Fraction(value['numerator'], value['denominator'])


def numbers(values):
    return {key: rational(value) for key, value in values.items()}


def counter_delta(row):
    observation = row['observation']
    assert observation['validation'] == 'pass'
    delta = {name: observation['after'][name] - observation['before'][name]
             for name in COUNTERS}
    assert min(delta.values()) >= 0
    scale = Fraction(observation['timebase_numer'], observation['timebase_denom'])
    delta['counter_cpu_ns'] = (delta['user_time_mach'] + delta['system_time_mach']) * scale
    delta['counter_pcpu_ns'] = (delta['user_ptime_mach'] + delta['system_ptime_mach']) * scale
    delta['counter_kernel_ns'] = delta['system_time_mach'] * scale
    return delta


def ratios(sums, count, nitems, observed):
    result = {name + '_per_item': Fraction(sums[name], count*nitems)
              for name in ('cpu_ns', 'wall_ns')}
    if observed:
        result.update(instructions_per_item=Fraction(sums['instructions'], count*nitems),
                      cycles_per_item=Fraction(sums['cycles'], count*nitems),
                      cycles_per_instruction=Fraction(sums['cycles'], sums['instructions']),
                      cycles_per_cpu_ns=Fraction(sums['cycles'], sums['cpu_ns']),
                      p_instruction_share=Fraction(sums['pinstructions'], sums['instructions']),
                      p_cycle_share=Fraction(sums['pcycles'], sums['cycles']),
                      p_counter_cpu_share=sums['counter_pcpu_ns']/sums['counter_cpu_ns'],
                      kernel_counter_cpu_share=sums['counter_kernel_ns']/sums['counter_cpu_ns'],
                      counter_cpu_to_inner_cpu=sums['counter_cpu_ns']/sums['cpu_ns'])
        assert (result['instructions_per_item'] * result['cycles_per_instruction'] /
                result['cycles_per_cpu_ns'] == result['cpu_ns_per_item'])
    return result


def distribution(values):
    # These descriptive values are never substituted into the coherent identity.
    return dict(min=float(min(values)), max=float(max(values)),
                median=float(statistics.median(values)), values=[float(v) for v in values])


def summarize_calls(rows, nitems, observed):
    assert len(rows) == 6
    measurements = []
    for row in rows:
        assert row['clock_guard'] == row['oracle'] == 'pass' and row['input_unchanged']
        assert not row['warmup']
        values = {key: row[key] for key in CLOCKS}
        if observed:
            values.update(counter_delta(row))
        measurements.append(values)
    sums = {key: sum(item[key] for item in measurements) for key in measurements[0]}
    result = dict(calls=len(rows), call_indices=[r['call'] for r in rows],
                  sums={key: rational(value) if isinstance(value, Fraction) else value
                        for key, value in sums.items()},
                  ranges={key: distribution([item[key] for item in measurements]) for key in sums},
                  metrics=numbers(ratios(sums, len(rows), nitems, observed)),
                  load1=distribution([r['load1'] for r in rows]))
    if observed:
        result['counter_envelope_ns'] = distribution([
            r['observation']['after']['after_ns'] - r['observation']['before']['before_ns'] for r in rows])
        result['snapshot_call_ns'] = distribution([
            r['observation'][side]['after_ns'] - r['observation'][side]['before_ns']
            for r in rows for side in ('before', 'after')])
    return result


def case_key(facts, order):
    return {**{key: facts[key] for key in ('family','n','m','N','graph_seed','solver_seed')},
            'order': order}


def summarize_case(facts, rows, order):
    assert len(rows) == 16
    calls = [row for row in rows if row['type'] == 'call' and not row['warmup']]
    result = dict(key=case_key(facts, order), facts=facts, modes={})
    for mode in ('observed', 'plain'):
        result['modes'][mode] = summarize_calls([row for row in calls if row['mode'] == mode],
                                               facts['N'], mode == 'observed')
    observed, plain = (result['modes'][mode] for mode in ('observed', 'plain'))
    result['observer_ratios'] = numbers({key: Fraction(observed['sums'][key], plain['sums'][key])
                                         for key in ('cpu_ns', 'wall_ns')})
    result['noops'] = []
    for row in rows:
        if row['type'] != 'noop':
            continue
        observation = row['observation']
        result['noops'].append(dict(position=row['position'],
            clocks={key: row[key] for key in CLOCKS}, deltas=numbers(counter_delta(row)),
            envelope_ns=observation['after']['after_ns']-observation['before']['before_ns'],
            snapshot_call_ns=[observation[side]['after_ns']-observation[side]['before_ns']
                              for side in ('before','after')]))
    return result


def growth(cases, order):
    result = []
    groups = sorted({(c['key']['family'], c['key']['graph_seed']) for c in cases})
    for family, seed in groups:
        group = sorted([c for c in cases if c['key']['family'] == family and c['key']['graph_seed'] == seed],
                       key=lambda case: case['key']['n'])
        assert len(group) == 4
        pairs = [(group[i], group[i+1], 'adjacent') for i in range(3)] + [(group[0], group[-1], 'endpoint')]
        for low, high, kind in pairs:
            a, b = (c['modes']['observed']['metrics'] for c in (low, high))
            values = {key: decode(b[key])/decode(a[key]) for key in FACTORS}
            reconstructed = values['instructions_per_item']*values['cycles_per_instruction']/values['cycles_per_cpu_ns']
            assert reconstructed == values['cpu_ns_per_item']
            values['cpu_growth_reconstructed'] = reconstructed
            values['cpu_growth_identity_residual'] = Fraction(0)
            plain = {key: decode(high['modes']['plain']['metrics'][key])/decode(low['modes']['plain']['metrics'][key])
                     for key in ('cpu_ns_per_item','wall_ns_per_item')}
            result.append(dict(family=family,graph_seed=seed,order=order,low_n=low['key']['n'],
                               high_n=high['key']['n'],kind=kind,metrics=numbers(values),
                               plain_metrics=numbers(plain)))
    return result


def capture(path):
    path = path.resolve()
    manifest = json.loads(path.read_text())
    assert manifest['status'] == 'pass' and len(manifest['cases']) == 24
    study = dict(order=manifest['order'],capture=str(path.relative_to(ROOT)),
                 capture_sha256=sha(path),build_sha256=manifest['build_sha256'],
                 binary_sha256=manifest['binary_sha256'],cases=[])
    for case in manifest['cases']:
        assert case['status'] == 'pass'
        stdout = path.parent/case['stdout']
        assert sha(stdout) == case['stdout_sha256']
        rows = [json.loads(line) for line in stdout.read_text().splitlines()]
        facts = rows[0]
        if manifest['kind'] == 'native':
            summary = summarize_case(facts, rows[1:-1], manifest['order'])
        else:
            assert len(rows) == 3 and rows[1]['type'] == 'work'
            summary = dict(key=case_key(facts, manifest['order']),facts=facts,
                           fields=rows[1]['fields'],work_proxy=rows[1]['work_proxy'],
                           work_proxy_per_item=rational(Fraction(rows[1]['work_proxy'], facts['N'])),
                           normalized_fields=numbers({key: Fraction(value, facts['N'])
                                                     for key,value in rows[1]['fields'].items()}))
        summary.update(stdout=case['stdout'],stdout_sha256=case['stdout_sha256'])
        study['cases'].append(summary)
    if manifest['kind'] == 'native':
        study['growth'] = growth(study['cases'], study['order'])
        study['host_load_before'] = manifest['host_before']['load_average']
        study['host_load_after'] = manifest['host_after']['load_average']
    return manifest['kind'], study


def write_csv(path, rows):
    with path.open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--captures',type=Path,nargs=3,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    result = dict(schema='kkt_hardware_refresh_analysis_v1',status='pass',
                  analyzer_sha256=sha(__file__),campaigns=[],work=None,
                  normalization='N=m+n; sums of six measured calls; no warmups or no-op subtraction')
    for path in args.captures:
        kind, study = capture(path)
        if kind == 'native':
            result['campaigns'].append(study)
        else:
            assert result['work'] is None
            result['work'] = study
    assert {s['order'] for s in result['campaigns']} == {'forward','reverse'}
    assert result['work'] is not None
    result['campaigns'].sort(key=lambda study: study['order'])
    endpoints = {(row['family'],row['graph_seed'],study['order']): row
                 for study in result['campaigns'] for row in study['growth'] if row['kind']=='endpoint'}
    screen = []
    for family, seed in sorted({(f,s) for f,s,o in endpoints}):
        values = {order: endpoints[family,seed,order]['metrics']['instructions_per_item']
                  for order in ('forward','reverse')}
        screen.append(dict(family=family,graph_seed=seed,**values,
                           triggered=all(decode(value)>Fraction(105,100) for value in values.values())))
    result['instruction_growth_screen'] = screen
    (args.output/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
    rows = []
    for study in result['campaigns']:
        for case in study['cases']:
            for mode, summary in case['modes'].items():
                for metric, value in summary['metrics'].items():
                    rows.append(dict(**case['key'],mode=mode,metric=metric,**value))
    write_csv(args.output/'metrics.csv',rows)
    rows = []
    for study in result['campaigns']:
        for item in study['growth']:
            key = {k:item[k] for k in ('family','graph_seed','order','low_n','high_n','kind')}
            for mode, values in [('observed',item['metrics']),('plain',item['plain_metrics'])]:
                for metric,value in values.items():
                    rows.append(dict(**key,mode=mode,metric=metric,**value))
    write_csv(args.output/'growth.csv',rows)
    work = result['work']['cases']
    write_csv(args.output/'work.csv',[dict(**case['key'],work_proxy=case['work_proxy'],**case['fields']) for case in work])
    print(json.dumps(dict(status='pass',native_cases=sum(len(s['cases']) for s in result['campaigns']),
                          work_cases=len(work),instruction_growth_triggers=sum(r['triggered'] for r in screen))))


if __name__ == '__main__':
    main()
