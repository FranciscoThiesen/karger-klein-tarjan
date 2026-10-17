"""Opt-in Darwin continuous deadlines. Importing this module reads no clocks."""
import copy
import json
from pathlib import Path
import signal
import subprocess
import sys
import time

NS = 1_000_000_000
SUSPEND_TOLERANCE_NS = 1_000_000       # operational acceptance tolerance, not zero-sleep proof
MAX_BRACKET_NS = 100_000         # otherwise clock-offset classification is unknown
CLOCK_MONOTONIC_RAW = 4             # Darwin SDK time.h: sleep-inclusive
CLOCK_UPTIME_RAW = 8                # Darwin SDK time.h: excludes sleep


class TimingRejected(RuntimeError):
    pass


def darwin_sample():
    """Retain partial reads; never silently substitute Python monotonic or UTC."""
    raw = {}
    try:
        if sys.platform != 'darwin':
            raise RuntimeError('Darwin clock backend required')
        if (getattr(time, 'CLOCK_MONOTONIC_RAW', CLOCK_MONOTONIC_RAW) != CLOCK_MONOTONIC_RAW or
                getattr(time, 'CLOCK_UPTIME_RAW', CLOCK_UPTIME_RAW) != CLOCK_UPTIME_RAW):
            raise RuntimeError('unexpected Darwin RAW clock identifier')
        raw['uptime_before_ns'] = time.clock_gettime_ns(CLOCK_UPTIME_RAW)
        raw['continuous_ns'] = time.clock_gettime_ns(CLOCK_MONOTONIC_RAW)
        raw['uptime_after_ns'] = time.clock_gettime_ns(CLOCK_UPTIME_RAW)
        raw['utc_ns'] = time.time_ns()  # context only; never a deadline or suspend decision
    except Exception as error:
        raw['error'] = repr(error)
    return raw


class ClockGuard:
    """One instance spans the whole new campaign, including gaps between children."""
    def __init__(self, campaign_seconds, reader=None):
        if type(campaign_seconds) is not int or campaign_seconds <= 0:
            raise ValueError('positive integer campaign_seconds required')
        self.budget_ns = campaign_seconds * NS
        self.reader = darwin_sample if reader is None else reader
        self.samples = []
        self.reasons = []
        self.origin = None
        self.previous = None
        self.aborted = False

    def reject(self, reason):
        if reason not in self.reasons:
            self.reasons.append(reason)

    def observe(self, label, child_start=None, child_budget_ns=None):
        try:
            raw = self.reader()
        except Exception as error:
            raw = {'error': repr(error)}
        item = {'index': len(self.samples), 'label': label, 'raw': raw, 'validation': 'failed'}
        self.samples.append(item)
        fields = ('uptime_before_ns', 'continuous_ns', 'uptime_after_ns')
        if (type(raw) is not dict or 'error' in raw or
                any(type(raw.get(k)) is not int or raw[k] < 0 for k in fields)):
            self.reject('clock_unavailable_or_malformed')
            return None
        before, now, after = (raw[k] for k in fields)
        width = after-before
        item.update(bracket_ns=width, offset_lower_ns=now-after, offset_upper_ns=now-before)
        if width < 0 or width > MAX_BRACKET_NS:
            self.reject('clock_bracket_unknown')
            return None
        if self.previous is not None:
            p = self.previous['raw']
            if now < p['continuous_ns'] or before < p['uptime_after_ns']:
                self.reject('clock_regression')
                return None
        if self.origin is None:
            self.origin = item
        else:
            # The two intervals bound read scheduling without treating it as sleep.
            lower_growth = item['offset_lower_ns']-self.origin['offset_upper_ns']
            lower_decrease = self.origin['offset_lower_ns']-item['offset_upper_ns']
            item['suspend_offset_growth_lower_ns'] = lower_growth
            upper_growth = item['offset_upper_ns']-self.origin['offset_lower_ns']
            item['suspend_offset_growth_upper_ns'] = upper_growth
            if lower_growth > SUSPEND_TOLERANCE_NS:
                self.reject('suspend_detected')
            elif lower_decrease > SUSPEND_TOLERANCE_NS:
                self.reject('clock_offset_regression')
            elif upper_growth > SUSPEND_TOLERANCE_NS:
                self.reject('suspend_classification_unknown')
        self.previous = item
        elapsed = now-self.origin['raw']['continuous_ns']
        item['campaign_continuous_elapsed_ns'] = elapsed
        if elapsed >= self.budget_ns:
            self.reject('campaign_continuous_deadline')
        if child_start is not None:
            if (type(child_start) is not int or type(child_budget_ns) is not int or
                    child_start < 0 or child_budget_ns <= 0 or now < child_start):
                self.reject('invalid_child_clock_boundary')
            else:
                item['child_continuous_elapsed_ns'] = now-child_start
                if now-child_start >= child_budget_ns:
                    self.reject('child_continuous_deadline')
        item['validation'] = 'pass' if not self.reasons else 'failed'
        return now

    def require_ready(self):
        if self.aborted or self.reasons or self.origin is None:
            raise TimingRejected('continuous guard rejected: '+','.join(self.reasons or ['campaign_aborted']))

    def remaining_ns(self, now, child_start, child_budget_ns):
        self.require_ready()
        return min(self.origin['raw']['continuous_ns']+self.budget_ns-now,
                   child_start+child_budget_ns-now)

    def summary(self):
        return copy.deepcopy({
            'schema': 'kkt_continuous_clock_guard_v1',
            'backend': 'Darwin CLOCK_MONOTONIC_RAW=4 / CLOCK_UPTIME_RAW=8',
            'campaign_budget_ns': self.budget_ns,
            'suspend_tolerance_ns': SUSPEND_TOLERANCE_NS,
            'max_bracket_ns': MAX_BRACKET_NS,
            'timing_quality': 'timing_quality_rejected' if self.reasons else
                              ('observations_accepted' if self.origin is not None else 'unobserved'),
            'campaign_aborted': self.aborted, 'reasons': self.reasons, 'samples': self.samples})


def run_owned(base, command, directory, label, clock, timeout=300, rss_cap=12*1024**3):
    """New receipt schema; old base owner and every historical receipt stay unchanged.

    Reuses only its environment, sampler and owned-session cleanup primitives.
    No imported module or global clock is patched. No launch after any failure.
    """
    base.require(type(timeout) is int and timeout > 0, 'positive integer timeout')
    base.require(type(rss_cap) is int and rss_cap > 0, 'positive integer RSS cap')
    base.require(not base._launch_blocked, 'prior unknown ownership forbids launch')
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    out, err, receipt = [directory/(label+suffix) for suffix in ('.stdout', '.stderr', '.json')]
    base.require(not any(p.exists() for p in (out, err, receipt)), 'output collision')
    first = len(clock.samples)
    process = None; error = None; guard = None; attempted = False; unavailable = 0
    start = None; budget = timeout*NS
    record = {'schema': 'kkt_continuous_owned_v1', 'command': command, 'cwd': str(base.ROOT),
              'pgid': None, 'exit_code': None, 'validation': 'running', 'group_empty': False,
              'native_process_may_still_be_running': True, 'deadline_seconds': timeout,
              'rss_limit_bytes': rss_cap, 'observations': [], 'peak_sampled_group_rss_bytes': 0}
    previous = signal.getsignal(signal.SIGTERM)
    def terminated(signum, frame):
        raise KeyboardInterrupt('owned continuous diagnostic received SIGTERM')
    signal.signal(signal.SIGTERM, terminated)
    try:
        with out.open('xb') as stdout, err.open('xb') as stderr:
            try:
                environment, policy = base.clean_environment(); record['environment_policy'] = policy
                guard = base.sampler(); base.require(not guard.poisoned, 'poisoned sampler')
                start = clock.observe(label+':before_launch'); clock.require_ready()
                record['started_continuous_ns'] = start
                attempted = True
                process = subprocess.Popen(command, cwd=base.ROOT, stdout=stdout, stderr=stderr,
                                           start_new_session=True, env=environment)
                record['pgid'] = process.pid
                while process.poll() is None:
                    now = clock.observe(label+':before_wait', start, budget); clock.require_ready()
                    remaining = clock.remaining_ns(now, start, budget)
                    base.require(remaining > 0, 'continuous budget exhausted')
                    try:
                        process.wait(timeout=min(2.0, remaining/NS))
                    except subprocess.TimeoutExpired:
                        pass
                    clock.observe(label+':after_wait', start, budget); clock.require_ready()
                    observation = guard.sample(process.pid); record['observations'].append(observation)
                    clock.observe(label+':after_resource_sample', start, budget); clock.require_ready()
                    unavailable = unavailable+1 if observation['validation'] != 'pass' else 0
                    base.require(not guard.poisoned and unavailable < 3, 'resource observations unavailable')
                    if observation['validation'] == 'pass':
                        rss = observation['rss_kib']*1024
                        record['peak_sampled_group_rss_bytes'] = max(record['peak_sampled_group_rss_bytes'], rss)
                        base.require(rss <= rss_cap, 'sampled RSS limit')
                record['exit_code'] = process.returncode
                record['exit_observed_continuous_ns'] = clock.observe(label+':observed_exit', start, budget)
                clock.require_ready()  # catches a late exit even when the loop was never entered
                base.require(type(process.returncode) is int and process.returncode == 0, 'nonzero native exit')
            except BaseException as caught:
                error = caught
            finally:
                signal.signal(signal.SIGTERM, signal.SIG_IGN)
                try:
                    if guard is None:
                        cleanup = {'native_exit_known': not attempted, 'group_exit_known': not attempted,
                                   'native_process_may_still_be_running': attempted}
                    else:
                        cleanup = base.monitor.bounded_terminate(process, guard)
                    record['cleanup'] = cleanup
                    known = ((process is not None or not attempted) and
                             cleanup.get('native_exit_known') is True and
                             cleanup.get('group_exit_known') is True and
                             cleanup.get('native_process_may_still_be_running') is False)
                    record['native_process_may_still_be_running'] = not known
                    record['group_empty'] = known
                    if process is not None:
                        record['exit_code'] = process.poll()
                    if not known or (guard is not None and guard.poisoned):
                        base._launch_blocked = True
                        if error is None: error = RuntimeError('owned exit unknown or sampler poisoned')
                except BaseException as caught:
                    base._launch_blocked = True; record['cleanup_error'] = repr(caught)
                    if error is None: error = caught
    except BaseException as caught:
        if error is None: error = caught
    finally:
        record['finished_continuous_ns'] = clock.observe(label+':before_publication', start, budget if start is not None else None)
        try:
            clock.require_ready()
        except BaseException as caught:
            if error is None: error = caught
        if error is not None:
            clock.aborted = True; record['error'] = repr(error)
        summary = clock.summary()
        record.update(timing_quality=summary['timing_quality'], clock_reasons=summary['reasons'],
                      clock_policy={k: summary[k] for k in ('backend', 'campaign_budget_ns', 'suspend_tolerance_ns', 'max_bracket_ns')},
                      campaign_origin=copy.deepcopy(clock.origin), clock_samples=copy.deepcopy(clock.samples[first:]))
        record['validation'] = 'pass' if error is None and record['group_empty'] else 'failed'
        record['stdout_sha256'] = base.sha(out) if out.exists() else None
        record['stderr_sha256'] = base.sha(err) if err.exists() else None
        try:
            base.write(receipt, record)
        finally:
            signal.signal(signal.SIGTERM, previous)
    if error is not None:
        raise error
    base.require(record['validation'] == 'pass', 'continuous owned command failed')
    return record


def run_sequence(base, commands, output, campaign_seconds, reader=None, context=None):
    """Small explicit integration seam for a separately reviewed future recipe.

    Each command is {label, argv, timeout, rss_cap}; the caller binds its binaries,
    source inventory, schedule and output semantics. This function does not do so.
    """
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    clock = ClockGuard(campaign_seconds, reader); records = []; error = None
    try:
        clock.observe('campaign_start'); clock.require_ready()
        for item in commands:
            records.append(run_owned(base, item['argv'], output/'children', item['label'], clock,
                                     item['timeout'], item['rss_cap']))
    except BaseException as caught:
        error = caught; clock.aborted = True
    finally:
        clock.observe('campaign_before_publication')
        try: clock.require_ready()
        except BaseException as caught:
            if error is None: error = caught
        summary = clock.summary()
        summary['validation'] = 'pass' if error is None else 'failed'
        summary['completed_children'] = len(records)
        summary['recipe_context'] = context
        if error is not None: summary['error'] = repr(error)
        base.write(output/'continuous-campaign.json', summary)
    if error is not None: raise error
    return records, summary
