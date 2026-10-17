"""Read-only saved-record audit; no project imports, clocks, or process launches."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = Path('/private/tmp/kkt-continuous-owned-true01')
RECIPE = Path('/private/tmp/kkt-continuous-owned-true-prep01/recipe.json')
SOURCE = Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/continuous_clock_guard')
BOUND = {}


def read(path, digest=None, parse=True):
    path = Path(path)
    value = path.read_bytes()
    actual = hashlib.sha256(value).hexdigest()
    assert digest is None or actual == digest, str(path)
    assert str(path) not in BOUND or BOUND[str(path)] == actual
    BOUND[str(path)] = actual
    return json.loads(value) if parse else value


def main():
    read(__file__, parse=False)
    recipe = read(RECIPE, '7e1345acaed53aa7d6c2baf519252bd2ac808913adcee5002841168201d3403f')
    campaign = read(RUN/'continuous-campaign.json')
    child = read(RUN/'children/trivial_true.json')
    expected = dict(label='trivial_true', argv=['/usr/bin/arch', '-arm64', '/usr/bin/true'],
                    timeout=5, rss_cap=134217728)
    assert recipe['schema'] == 'kkt_continuous_recipe_v1' and recipe['released'] is True
    assert recipe['commands'] == [expected] and recipe['campaign_seconds'] == 30
    context = campaign['recipe_context']
    assert context['recipe_path'] == str(RECIPE) and context['recipe_sha256'] == BOUND[str(RECIPE)]
    for field in ('helper_sha256', 'owner_sha256', 'native_inputs_sha256'):
        for path, digest in context[field].items():
            read(path, digest, parse=False)
    assert context['native_inputs_sha256'] == recipe['native_inputs_sha256']
    assert set(recipe['native_inputs_sha256']) == {'/usr/bin/arch', '/usr/bin/true'}
    assert context['helper_sha256'] == {
        str(SOURCE/'continuous_guard.py'): recipe['guard_sha256'],
        str(SOURCE/'guarded_recipe.py'): recipe['entrypoint_sha256'],
        str(SOURCE/'OWNER_PINS.json'): recipe['owner_pins_sha256']}
    assert read(SOURCE/'OWNER_PINS.json') == context['owner_sha256']
    for name, field in [('continuous_guard.py', 'guard_sha256'), ('guarded_recipe.py', 'entrypoint_sha256')]:
        read(Path('/private/tmp/kkt-continuous-clock-guard-prep')/name, recipe[field], parse=False)
    assert campaign['schema'] == 'kkt_continuous_clock_guard_v1'
    assert campaign['validation'] == 'pass' and campaign['completed_children'] == 1
    assert campaign['campaign_aborted'] is False and campaign['reasons'] == []
    assert campaign['timing_quality'] == 'observations_accepted'
    assert child['schema'] == 'kkt_continuous_owned_v1' and child['validation'] == 'pass'
    assert child['command'] == expected['argv'] and child['cwd'] == str(SOURCE.parents[1])
    assert child['deadline_seconds'] == 5 and child['rss_limit_bytes'] == expected['rss_cap']
    assert child['exit_code'] == 0 and child['group_empty'] is True
    assert child['native_process_may_still_be_running'] is False
    assert child['timing_quality'] == 'observations_accepted' and child['clock_reasons'] == []
    assert type(child['pgid']) is int and child['pgid'] > 1
    cleanup = child['cleanup']
    assert cleanup['process_group'] == child['pgid'] and cleanup['signals'] == []
    assert cleanup['native_exit_known'] is True and cleanup['group_exit_known'] is True
    assert cleanup['returncode'] == 0 and cleanup['native_process_may_still_be_running'] is False
    assert cleanup['group_verification']['validation'] == 'pass' and cleanup['group_verification']['members'] == []
    assert cleanup['group_verification']['process_group'] == child['pgid']
    assert cleanup['started_monotonic_ns'] <= cleanup['group_verification']['monotonic_ns'] <= cleanup['finished_monotonic_ns']
    assert child['observations'] and all(x['validation'] == 'pass' and x['process_group'] == child['pgid'] for x in child['observations'])
    assert child['peak_sampled_group_rss_bytes'] == max(x['rss_kib']*1024 for x in child['observations']) == 0
    assert set(child['environment_policy']['removed']) == {'CPATH', 'LIBRARY_PATH'}
    assert all(x in (None, '') for x in child['environment_policy']['required_empty'].values())
    for stream in ('stdout', 'stderr'):
        assert read(RUN/('children/trivial_true.'+stream), child[stream+'_sha256'], False) == b''
    samples = campaign['samples']
    assert len(samples) == 8 and child['clock_samples'] == samples[1:7]
    assert child['campaign_origin'] == samples[0]
    assert [x['label'] for x in samples] == ['campaign_start', 'trivial_true:before_launch',
        'trivial_true:before_wait', 'trivial_true:after_wait', 'trivial_true:after_resource_sample',
        'trivial_true:observed_exit', 'trivial_true:before_publication', 'campaign_before_publication']
    assert campaign['campaign_budget_ns'] == 30_000_000_000
    assert campaign['suspend_tolerance_ns'] == 1_000_000 and campaign['max_bracket_ns'] == 100_000
    for key in ('backend', 'campaign_budget_ns', 'suspend_tolerance_ns', 'max_bracket_ns'):
        assert child['clock_policy'][key] == campaign[key]
    assert campaign['backend'] == 'Darwin CLOCK_MONOTONIC_RAW=4 / CLOCK_UPTIME_RAW=8'
    origin = samples[0]
    for index, item in enumerate(samples):
        raw = item['raw']; u, c, v = (raw[k] for k in ('uptime_before_ns', 'continuous_ns', 'uptime_after_ns'))
        assert item['index'] == index and item['validation'] == 'pass' and 'error' not in raw
        assert all(type(x) is int and x >= 0 for x in (u, c, v, raw['utc_ns']))
        assert item['bracket_ns'] == v-u and 0 <= v-u <= 100_000
        assert item['offset_lower_ns'] == c-v and item['offset_upper_ns'] == c-u
        assert item['campaign_continuous_elapsed_ns'] == c-origin['raw']['continuous_ns'] < 30_000_000_000
        if index:
            assert u >= samples[index-1]['raw']['uptime_after_ns'] and c >= samples[index-1]['raw']['continuous_ns']
            lo = item['offset_lower_ns']-origin['offset_upper_ns']
            hi = item['offset_upper_ns']-origin['offset_lower_ns']
            assert item['suspend_offset_growth_lower_ns'] == lo
            assert item['suspend_offset_growth_upper_ns'] == hi <= 1_000_000
            assert origin['offset_lower_ns']-item['offset_upper_ns'] <= 1_000_000
        if 2 <= index <= 6:
            assert item['child_continuous_elapsed_ns'] == c-child['started_continuous_ns'] < 5_000_000_000
    assert child['started_continuous_ns'] == samples[1]['raw']['continuous_ns']
    assert child['exit_observed_continuous_ns'] == samples[5]['raw']['continuous_ns']
    assert child['finished_continuous_ns'] == samples[6]['raw']['continuous_ns']
    for path, digest in BOUND.items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    result = dict(schema='kkt_continuous_true_saved_audit_v1', validation='pass', input_sha256=BOUND,
        child_count=1, campaign_samples=8, child_samples=6, cleanup_signals=0,
        child_continuous_elapsed_ns=child['finished_continuous_ns']-child['started_continuous_ns'],
        campaign_continuous_elapsed_ns=samples[-1]['campaign_continuous_elapsed_ns'],
        maximum_bracket_ns=max(x['bracket_ns'] for x in samples),
        maximum_offset_growth_upper_ns=max(x['suspend_offset_growth_upper_ns'] for x in samples[1:]),
        reviewer_native_execution=False, reviewer_project_imports=False, reviewer_clock_probe=False,
        scope='One completed successful trivial-command integration path; no solver, performance, induced-sleep or timeout-enforcement validation.')
    with (HERE/'AUDIT.json').open('x') as output:
        json.dump(result, output, indent=2); output.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'input_sha256'}))


if __name__ == '__main__':
    main()
