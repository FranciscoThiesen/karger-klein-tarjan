"""Prepared pure fixtures. No subprocess or native API is used by these tests."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock
import parse
import run


def snap(at, value=100):
    return dict(result=0, errno=0, clock_ok=True, before_ns=at, after_ns=at+1,
                proc_start_abstime=9, proc_exit_abstime=0, uuid_hex='ab'*16,
                **{key: value if index < 4 else 0 for index, key in enumerate(parse.COUNTERS)})


def observation(at=10):
    return dict(schema='kkt_prefix_rusage_observation_v1', flavor=6, pid=123,
                timebase_result=0, timebase_numer=125, timebase_denom=3,
                before=snap(at), after=snap(at+10, 200), validation='pass')


class ParserTests(unittest.TestCase):
    def test_fixed_complete_schedule(self):
        cases = parse.cases()
        self.assertEqual(len(cases), 24)
        self.assertEqual(len({tuple(x.values()) for x in cases}), 24)
        self.assertEqual({x['n'] for x in cases}, {1024, 16384, 262144, 1048576})
        self.assertEqual([x['n'] for x in cases[:12:3]], list(parse.SIZES))
        self.assertEqual([x['n'] for x in cases[12::3]], list(reversed(parse.SIZES)))
        self.assertTrue(all(x['sampling_seed'] == 3001 for x in cases))

    def test_strict_json_and_scalar_types(self):
        for text in ('{"a":1,"a":1}', '{"a":NaN}', '{"a":Infinity}'):
            with self.assertRaises(ValueError): parse.strict(text)
        for key, value in (('flavor', True), ('pid', True), ('timebase_numer', 0),
                           ('timebase_denom', 1.5), ('validation', 'failed')):
            x = observation(); x[key] = value
            with self.assertRaises(ValueError): parse.observation(x)
        for key, value in (('instructions', True), ('cycles', -1), ('before_ns', 0),
                           ('proc_exit_abstime', 1), ('clock_ok', 1), ('result', -1),
                           ('errno', 5), ('uuid_hex', 'z'*32)):
            x = observation(); x['before'][key] = value
            with self.assertRaises(ValueError): parse.observation(x)

    def test_monotone_and_p_subset(self):
        self.assertEqual(parse.observation(observation())['instructions'], 100)
        for key, value in (('instructions', 99), ('cycles', 100), ('pinstructions', 101),
                           ('proc_start_abstime', 10), ('uuid_hex', 'cd'*16), ('before_ns', 5)):
            x = observation(); x['after'][key] = value
            with self.assertRaises(ValueError): parse.observation(x)
        x = observation(); x['before']['pinstructions'] = 101
        with self.assertRaises(ValueError): parse.observation(x)

    def test_zero_p_kernel_and_exact_arithmetic(self):
        x = observation()
        x['after']['system_time_mach'] = x['before']['system_time_mach']
        row = dict(n=2, m=3, rusage=x)
        d = parse.derived(row)
        self.assertEqual(d['instructions_per_N_exact'], '20')
        self.assertEqual(d['cycles_per_instruction_exact'], '1')
        self.assertEqual(d['cycles_per_N_exact'], '20')
        self.assertEqual(d['user_time_ns_exact'], '12500/3')
        self.assertEqual(d['system_time_ns_exact'], '0')
        self.assertEqual(d['p_time_share_exact'], '0')
        x['after']['user_time_mach'] = x['before']['user_time_mach']
        self.assertIsNone(parse.derived(row)['p_time_share_exact'])

    def test_cross_call_identity_and_monotonicity(self):
        first = observation(); second = observation(30)
        second['before'] = snap(30, 300); second['after'] = snap(40, 400)
        parse.observation(second, first)
        for key, value in (('pid', 124), ('timebase_numer', 126)):
            x = copy.deepcopy(second); x[key] = value
            with self.assertRaises(ValueError): parse.observation(x, first)
        x = copy.deepcopy(second); x['before']['instructions'] = 199
        with self.assertRaises(ValueError): parse.observation(x, first)

    def test_projection_preserves_original_rows(self):
        # The frozen validator itself is not reimplemented here; this test checks
        # the new boundary passes original fields, identities and rows untouched.
        base = Mock(); base.ROW_FIELDS = {'repetition', 'payload'}
        records = []
        for rep in range(3):
            x = observation(10+30*rep)
            x['before'] = snap(10+30*rep, 100+200*rep)
            x['after'] = snap(20+30*rep, 200+200*rep)
            records.append(dict(repetition=rep, payload={'unchanged': True}, rusage=x))
        text = '\n'.join(json.dumps(r) for r in records)
        result = parse.rows(text, {'case': 'sentinel'}, base, {'field': False}, (1, 2, 3))
        self.assertEqual(result, records)
        parse.require_owned(result, 123)
        for pgid in (124, True, 1):
            with self.assertRaises(ValueError): parse.require_owned(result, pgid)
        bad_pid = copy.deepcopy(result); bad_pid[1]['rusage']['pid'] = 124
        with self.assertRaises(ValueError): parse.require_owned(bad_pid, 123)
        base.validate_rows.assert_called_once_with(
            [{'repetition': r['repetition'], 'payload': r['payload']} for r in records],
            {'case': 'sentinel'}, 'reference', 2, {'field': False}, (1, 2, 3))
        with self.assertRaises(ValueError): parse.rows(text+'\n'+json.dumps(records[-1]), {}, base, {}, ())
        changed = copy.deepcopy(records); changed[0]['extra'] = 1
        with self.assertRaises(ValueError): parse.rows('\n'.join(map(json.dumps, changed)), {}, base, {}, ())
        base.validate_rows.side_effect = ValueError('original guard rejected')
        with self.assertRaisesRegex(ValueError, 'original guard'): parse.rows(text, {}, base, {}, ())

    def test_deadline_and_final_unknown_exit(self):
        self.assertEqual(run.remaining(10, 10), 300)
        self.assertEqual(run.remaining(10, 10+7199*10**9), 1)
        with self.assertRaises(RuntimeError): run.remaining(10, 10+7200*10**9)
        for end, blocked in ((7201*10**9, False), (20, True)):
            record = {'validation': 'pass'}; run.finish(record, 10, end, blocked)
            self.assertEqual(record['validation'], 'failed')
            self.assertEqual(record['native_process_may_still_be_running'], blocked)
        failed = {'validation': 'failed', 'error': 'original'}
        run.finish(failed, 10, 20, False); self.assertEqual(failed['error'], 'original')

    def test_recipe_reuses_all_eight_objects_only_main_changes(self):
        larger = Mock(); larger.HERE = Path('/frozen/benchmark/larger_prefix')
        larger.tool_recipes.return_value = [(Path('/out/compiler.json'), ['clang', '--version'], 30, 1),
                                             (Path('/out/sdk.json'), ['xcrun'], 30, 1)]
        objects = [Path(f'/frozen/{i}.o') for i in range(8)]
        cmds = [(Path('/out/reference/'+name+'.json'), command, 30, 1) for name, command in (
            ('compile', ['clang', '-O3', '-c', str(larger.HERE/'diagnostic.cpp'), '-o', '/out/main.o']),
            ('link', ['clang']+[str(x) for x in objects]+['/out/main.o']),
            ('file', ['file', '/out/diagnostic']), ('otool', ['otool', '/out/diagnostic']))]
        larger.recipes.return_value = [('reference', objects, cmds), ('work', [], [])]
        actual, recipes = run.recipes(larger, {}, Path('/out'))
        self.assertEqual(actual, objects); self.assertEqual(len(recipes), 6)
        self.assertEqual(recipes[2][1], ['clang', '-O3', '-c', str(run.HERE/'diagnostic.cpp'), '-o', '/out/main.o'])
        self.assertEqual(recipes[3][1], cmds[1][1])


if __name__ == '__main__': unittest.main()
