"""Pure matrix, identity and receipt rules for the declared larger-prefix study."""
import json
import math

FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
SEEDS = (19000013, 19000043)
SIZES = (2**20, 2**21, 2**22)
REPETITIONS = 3
CHILD_SECONDS, CAMPAIGN_SECONDS, RSS = 600, 14400, 40*1024**3
IDENTITY = ('family', 'n', 'graph_seed', 'sampling_seed')
EMPTY_ENVIRONMENT = ('CPLUS_INCLUDE_PATH', 'C_INCLUDE_PATH', 'CFLAGS', 'CXXFLAGS', 'CPPFLAGS', 'LDFLAGS',
                     'CC', 'CXX', 'CMAKE_GENERATOR', 'CMAKE_TOOLCHAIN_FILE', 'CMAKE_POLICY_VERSION_MINIMUM',
                     'CMAKE_OSX_ARCHITECTURES', 'MACOSX_DEPLOYMENT_TARGET', 'APPVEYOR')


def require(ok, message):
    if not ok: raise RuntimeError(message)


def uint(x): return type(x) is int and 0 <= x < 2**64


def exact(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def identity(case):
    require(type(case) is dict and all(k in case for k in IDENTITY), 'missing input identity')
    require(type(case['family']) is str and case['family'] in FAMILIES
            and type(case['n']) is int and case['n'] in SIZES
            and type(case['graph_seed']) is int and case['graph_seed'] in SEEDS
            and type(case['sampling_seed']) is int and case['sampling_seed'] == 3001, 'input domain')
    return tuple(case[k] for k in IDENTITY)


def case(family, n, seed):
    return dict(family=family, n=n, graph_seed=seed, sampling_seed=3001)


def schedule():
    result = []
    for n in (2**21, 2**20, 2**22):
        for seed in SEEDS:
            for family in FAMILIES:
                result.append(dict(kind='work', order='feasibility', case=case(family, n, seed)))
    for seed, order in ((SEEDS[0], 'ascending'), (SEEDS[1], 'descending'),
                        (SEEDS[0], 'descending'), (SEEDS[1], 'ascending')):
        for n in (SIZES if order == 'ascending' else tuple(reversed(SIZES))):
            for family in FAMILIES:
                result.append(dict(kind='reference', order=order, case=case(family, n, seed)))
    return result


def validate_schedule(items):
    require(type(items) is list and len(items)==54, 'incomplete declared child matrix')
    for index,(saved,expected) in enumerate(zip(items,schedule())):
        require(type(saved) is dict and exact({k:saved.get(k) for k in ('kind','order','case')},expected)
                and type(saved.get('index')) is int and saved['index']==index,
                'child order/case/typed index differs')


def declaration():
    return dict(schedule=schedule(), children=54, work_children=18, plain_children=36,
                rows=216, warmups=1, repetitions=3, selected_policy='prefix', assertions='enabled',
                child_seconds=CHILD_SECONDS, campaign_seconds=CAMPAIGN_SECONDS, rss_bytes=RSS,
                feasibility='all six 2M work children pass before any 4M; then 1M and 4M work; then plain',
                measurement='unchanged tuple conversion + KKT + temporary input destruction',
                uncertainty='both size orders per seed; serial history and within-process repetition remain')


def fixture(rows, item, expected=None, bridge_work=None):
    """Local checks precede the unchanged frozen 65-field/raw validator."""
    key = identity(item['case'])
    require(type(rows) is list and len(rows) == 4 and all(type(r) is dict for r in rows), 'four raw rows required')
    target = item['case']['n']*(16 if item['case']['family'] == 'gnm_random' else 32)
    values = []
    for row in rows:
        require(identity(row) == key, 'raw identity mismatch')
        require(all(uint(row.get(k)) for k in ('m', 'input_fingerprint', 'topology_fingerprint')), 'fixture uint domain')
        value = tuple(row[k] for k in ('m', 'input_fingerprint', 'topology_fingerprint'))
        require(value[0] == target, 'wrong unchanged density')
        values.append(value)
    require(all(x == values[0] for x in values), 'fixture changes across calls')
    require(expected is None or values[0] == tuple(expected), 'fixture ledger mismatch')
    if bridge_work is not None:
        require(item['kind'] == 'work' and item['case']['n'] == SIZES[0], 'invalid bridge comparison')
        require(all(exact(row.get('work'), bridge_work) for row in rows), '1M bridge work differs')
    return values[0]


def receipt(value, command, cwd, seconds, rss):
    require(type(value) is dict and value.get('validation') == 'pass'
            and 'error' not in value and 'cleanup_error' not in value, 'failed child receipt')
    require(exact(value.get('command'), command) and value.get('cwd') == cwd, 'child recipe mismatch')
    require(type(value.get('exit_code')) is int and value['exit_code'] == 0
            and value.get('group_empty') is True and value.get('native_process_may_still_be_running') is False,
            'unknown child exit/group')
    require(type(value.get('pgid')) is int and value['pgid'] > 0, 'invalid process group')
    start, exited, finish = [value.get(k) for k in ('started_monotonic_ns', 'exit_monotonic_ns', 'finished_monotonic_ns')]
    require(all(uint(x) for x in (start, exited, finish)) and start <= exited <= finish, 'child clock domain')
    require(type(value.get('deadline_seconds')) in (int, float) and math.isfinite(value['deadline_seconds'])
            and value['deadline_seconds'] == seconds and 0 < seconds <= CHILD_SECONDS
            and exited-start <= seconds*10**9, 'child deadline')
    require(type(value.get('rss_limit_bytes')) is int and value['rss_limit_bytes'] == rss and 0 < rss <= RSS,
            'child resource recipe')
    require(type(value.get('duration_s')) in (int, float) and value['duration_s'] == (finish-start)/1e9, 'child duration')
    policy=value.get('environment_policy')
    require(type(policy) is dict and type(policy.get('removed')) is dict
            and set(policy['removed'])=={'CPATH','LIBRARY_PATH'}, 'missing removed environment proof')
    env = policy.get('required_empty')
    require(type(env) is dict and set(EMPTY_ENVIRONMENT) <= set(env)
            and all(k in EMPTY_ENVIRONMENT or k.startswith('DYLD_') for k in env)
            and all(x in (None, '') for x in env.values()), 'missing/dirty environment proof')
    cleanup = value.get('cleanup', {})
    require(cleanup.get('native_exit_known') is True and cleanup.get('group_exit_known') is True
            and cleanup.get('native_process_may_still_be_running') is False
            and type(cleanup.get('returncode')) is int and cleanup['returncode'] == 0
            and cleanup.get('process_group') == value['pgid'], 'cleanup identity/exit')
    proof = cleanup.get('group_verification', {})
    require(proof.get('validation') == 'pass' and proof.get('members') == [], 'group not verified empty')
    observations = value.get('observations'); require(type(observations) is list, 'missing observations')
    unavailable = peak = 0
    for observation in observations:
        require(type(observation) is dict and observation.get('validation') in ('pass', 'unavailable'), 'poisoned observation')
        unavailable = unavailable+1 if observation['validation'] == 'unavailable' else 0
        require(unavailable < 3, 'three unavailable observations')
        if observation['validation'] == 'pass':
            require(uint(observation.get('rss_kib')), 'invalid RSS sample')
            peak = max(peak, observation['rss_kib']*1024)
    require(type(value.get('rss_samples')) is int and value['rss_samples'] == len(observations)
            and uint(value.get('peak_sampled_group_rss_bytes'))
            and value['peak_sampled_group_rss_bytes'] == peak <= rss, 'RSS summary/ceiling')
    return value


def serial(value, previous, finish):
    require(previous <= value['started_monotonic_ns'] <= value['finished_monotonic_ns'] <= finish,
            'overlapping/out-of-campaign child')
    return value['finished_monotonic_ns']


def remaining_timeout(start, now):
    require(uint(start) and uint(now) and now >= start, 'campaign monotonic clock')
    remaining = CAMPAIGN_SECONDS-(now-start)/1e9
    require(remaining > 0, 'campaign deadline')
    return min(CHILD_SECONDS, remaining)


def final_status(record, start, finish, blocked):
    late = finish-start > CAMPAIGN_SECONDS*10**9
    record.update(finished_monotonic_ns=finish, duration_s=(finish-start)/1e9,
                  native_process_may_still_be_running=blocked, owned_groups_empty=not blocked)
    if record.get('validation') == 'pass' and (late or blocked):
        record.update(validation='failed', error='campaign deadline or unknown child exit')
        return False
    return True
