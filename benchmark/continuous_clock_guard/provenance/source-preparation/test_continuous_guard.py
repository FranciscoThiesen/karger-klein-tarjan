"""Pure fake-clock/process tests. No real clock, child, sampler or platform probe."""
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import continuous_guard as g


def reading(u, c=None, width=100, utc=0):
    return {'uptime_before_ns': u, 'continuous_ns': u if c is None else c,
            'uptime_after_ns': u+width, 'utc_ns': utc}


class Reader:
    def __init__(self, rows):
        self.rows = iter(rows)
    def __call__(self):
        value = next(self.rows)
        if isinstance(value, Exception): raise value
        return value


class FakeProcess:
    pid = 123
    def __init__(self, polls=(0,), returncode=0):
        self.polls = iter(polls); self.returncode = returncode
    def poll(self):
        return next(self.polls, self.returncode)
    def wait(self, timeout):
        return self.returncode


def require(ok, why):
    if not ok: raise RuntimeError(why)


def fake_base(root, known=True):
    sampler = SimpleNamespace(poisoned=False)
    sampler.sample = lambda pid: {'validation': 'pass', 'rss_kib': 1, 'members': []}
    monitor = SimpleNamespace(bounded_terminate=lambda process, guard: {
        'native_exit_known': known, 'group_exit_known': known,
        'native_process_may_still_be_running': not known})
    return SimpleNamespace(ROOT=root, _launch_blocked=False, require=require,
        clean_environment=lambda: ({}, {'fake': True}), sampler=lambda: sampler, monitor=monitor,
        sha=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest(),
        write=lambda p, v: Path(p).write_text(json.dumps(v, indent=2)+'\n'))


class GuardTests(unittest.TestCase):
    def test_normal_continuous_budget_and_utc_adjustment_ignored(self):
        q = g.ClockGuard(10, Reader([reading(0, utc=10**18), reading(2*g.NS, utc=0)]))
        start = q.observe('start'); now = q.observe('later', start, 4*g.NS)
        q.require_ready()
        self.assertEqual(q.remaining_ns(now, start, 4*g.NS), 2*g.NS)
        self.assertEqual(q.summary()['timing_quality'], 'observations_accepted')

    def test_suspend_is_sticky_even_below_deadline(self):
        q = g.ClockGuard(100, Reader([reading(0), reading(g.NS, 3*g.NS), reading(2*g.NS, 4*g.NS)]))
        q.observe('start'); q.observe('wake'); q.observe('later')
        self.assertIn('suspend_detected', q.reasons)
        with self.assertRaises(g.TimingRejected): q.require_ready()
        self.assertEqual(len(q.summary()['samples']), 3)

    def test_bracket_ambiguity_and_excess_width_rejected(self):
        for tail, expected in [(reading(2*g.NS, 2*g.NS+g.SUSPEND_TOLERANCE_NS), 'suspend_classification_unknown'),
                               (reading(2*g.NS, width=g.MAX_BRACKET_NS+1), 'clock_bracket_unknown')]:
            q = g.ClockGuard(10, Reader([reading(0), tail])); q.observe('start'); q.observe('tail')
            self.assertIn(expected, q.reasons)

    def test_unavailable_partial_malformed_and_regression(self):
        tails = [OSError('unavailable'), {'uptime_before_ns': 3, 'error': 'partial'},
                 {'uptime_before_ns': True, 'continuous_ns': 1, 'uptime_after_ns': 2},
                 reading(1, 1), reading(2*g.NS, 0)]
        for tail in tails:
            q = g.ClockGuard(10, Reader([reading(g.NS), tail])); q.observe('start'); q.observe('tail')
            with self.assertRaises(g.TimingRejected): q.require_ready()
            self.assertEqual(len(q.samples), 2)

    def test_child_and_campaign_continuous_deadlines(self):
        q = g.ClockGuard(4, Reader([reading(0), reading(3*g.NS)]))
        q.observe('start'); q.observe('child_end', g.NS, 2*g.NS)
        self.assertIn('child_continuous_deadline', q.reasons)
        q = g.ClockGuard(2, Reader([reading(0), reading(2*g.NS)]))
        q.observe('start'); q.observe('end')
        self.assertIn('campaign_continuous_deadline', q.reasons)

    def test_suspend_between_children_uses_campaign_origin(self):
        q = g.ClockGuard(30, Reader([reading(0), reading(g.NS), reading(2*g.NS, 3*g.NS)]))
        q.observe('campaign'); q.observe('first_end'); q.observe('second_before_launch')
        with self.assertRaises(g.TimingRejected): q.require_ready()


class OwnerTests(unittest.TestCase):
    def invoke(self, path, rows, process=None, known=True):
        base = fake_base(path, known); clock = g.ClockGuard(1000, Reader(rows))
        p = FakeProcess() if process is None else process
        with patch.object(g.subprocess, 'Popen', return_value=p) as launch, \
             patch.object(g.signal, 'signal'), patch.object(g.signal, 'getsignal', return_value=0):
            caught = None
            try: g.run_owned(base, ['fake'], path, 'child', clock, timeout=3)
            except BaseException as error: caught = error
        record = json.loads((path/'child.json').read_text())
        return base, clock, launch, caught, record

    def test_normal_exit_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            base, clock, launch, error, record = self.invoke(Path(d), [reading(0), reading(g.NS), reading(2*g.NS)])
            self.assertIsNone(error); self.assertEqual(record['validation'], 'pass')
            self.assertEqual(record['exit_code'], 0); self.assertTrue(record['group_empty'])
            self.assertEqual(launch.call_args.kwargs['start_new_session'], True)
            self.assertFalse(base._launch_blocked)

    def test_zero_exit_observed_after_deadline_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            base, clock, launch, error, record = self.invoke(Path(d), [reading(0), reading(4*g.NS), reading(5*g.NS)])
            self.assertIsInstance(error, g.TimingRejected)
            self.assertEqual(record['exit_code'], 0); self.assertEqual(record['validation'], 'failed')
            self.assertEqual(record['timing_quality'], 'timing_quality_rejected')
            self.assertFalse(base._launch_blocked); self.assertTrue(clock.aborted)

    def test_post_cleanup_suspend_blocks_success_publication(self):
        with tempfile.TemporaryDirectory() as d:
            _, clock, _, error, record = self.invoke(Path(d), [reading(0), reading(g.NS), reading(2*g.NS, 9*g.NS)])
            self.assertIsInstance(error, g.TimingRejected); self.assertEqual(record['validation'], 'failed')
            self.assertIn('suspend_detected', record['clock_reasons'])

    def test_all_unknown_retains_summary_no_launch(self):
        with tempfile.TemporaryDirectory() as d:
            _, clock, launch, error, record = self.invoke(Path(d), [OSError('clock'), OSError('clock')])
            self.assertIsInstance(error, g.TimingRejected); launch.assert_not_called()
            self.assertEqual(record['exit_code'], None); self.assertTrue(record['group_empty'])
            self.assertEqual(len(record['clock_samples']), 2)
            self.assertEqual(record['timing_quality'], 'timing_quality_rejected')

    def test_unknown_ownership_is_not_called_known_exit(self):
        with tempfile.TemporaryDirectory() as d:
            base, clock, _, error, record = self.invoke(Path(d), [reading(0), reading(g.NS), reading(2*g.NS)], known=False)
            self.assertIsNotNone(error); self.assertTrue(base._launch_blocked)
            self.assertTrue(record['native_process_may_still_be_running']); self.assertFalse(record['group_empty'])

    def test_nonzero_exit_stops_sequence_without_timing_misclassification(self):
        with tempfile.TemporaryDirectory() as d:
            _, clock, _, error, record = self.invoke(Path(d), [reading(0), reading(g.NS), reading(2*g.NS)], FakeProcess((-9,), -9))
            self.assertIsNotNone(error); self.assertTrue(clock.aborted)
            self.assertEqual(record['timing_quality'], 'observations_accepted')
            self.assertEqual(record['exit_code'], -9)

    def test_wait_resume_suspend_uses_owned_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            _, _, _, error, record = self.invoke(Path(d),
                [reading(0), reading(g.NS), reading(2*g.NS, 942*g.NS), reading(3*g.NS, 943*g.NS)],
                FakeProcess((None, 0)))
            self.assertIsInstance(error, g.TimingRejected); self.assertTrue(record['group_empty'])
            self.assertEqual(record['exit_code'], 0); self.assertIn('suspend_detected', record['clock_reasons'])

    def test_sequence_all_unknown_writes_campaign_and_never_launches(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'new'; base = fake_base(Path(d))
            with patch.object(g.subprocess, 'Popen') as launch:
                with self.assertRaises(g.TimingRejected):
                    g.run_sequence(base, [], out, 10, Reader([OSError('clock'), OSError('clock')]))
            launch.assert_not_called()
            summary = json.loads((out/'continuous-campaign.json').read_text())
            self.assertEqual(summary['validation'], 'failed')
            self.assertEqual(summary['timing_quality'], 'timing_quality_rejected')
            self.assertEqual(len(summary['samples']), 2)

    def test_sequence_sleep_between_children_never_launches_second(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); base = fake_base(root)
            commands = [{'label': name, 'argv': ['fake'], 'timeout': 300, 'rss_cap': 1024**3}
                        for name in ('one', 'two')]
            rows = [reading(i*g.NS) for i in range(4)]
            rows += [reading(i*g.NS, (i+2)*g.NS) for i in range(4, 7)]
            with patch.object(g.subprocess, 'Popen', return_value=FakeProcess()) as launch, \
                 patch.object(g.signal, 'signal'), patch.object(g.signal, 'getsignal', return_value=0):
                with self.assertRaises(g.TimingRejected):
                    g.run_sequence(base, commands, root/'new', 1000, Reader(rows))
            self.assertEqual(launch.call_count, 1)
            first = json.loads((root/'new/children/one.json').read_text())
            second = json.loads((root/'new/children/two.json').read_text())
            summary = json.loads((root/'new/continuous-campaign.json').read_text())
            self.assertEqual(first['validation'], 'pass')
            self.assertEqual(second['validation'], 'failed'); self.assertIsNone(second['pgid'])
            self.assertEqual(summary['validation'], 'failed')
            self.assertIn('suspend_detected', summary['reasons'])

    def test_sequence_late_final_publication_rejects_successful_child(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); base = fake_base(root)
            commands = [{'label': 'one', 'argv': ['fake'], 'timeout': 300, 'rss_cap': 1024**3}]
            rows = [reading(i*g.NS) for i in (0, 1, 2, 3, 11)]
            with patch.object(g.subprocess, 'Popen', return_value=FakeProcess()) as launch, \
                 patch.object(g.signal, 'signal'), patch.object(g.signal, 'getsignal', return_value=0):
                with self.assertRaises(g.TimingRejected):
                    g.run_sequence(base, commands, root/'new', 10, Reader(rows))
            self.assertEqual(launch.call_count, 1)
            child = json.loads((root/'new/children/one.json').read_text())
            summary = json.loads((root/'new/continuous-campaign.json').read_text())
            self.assertEqual(child['validation'], 'pass')
            self.assertEqual(summary['validation'], 'failed')
            self.assertEqual(summary['completed_children'], 1)
            self.assertIn('campaign_continuous_deadline', summary['reasons'])


if __name__ == '__main__':
    unittest.main()
