#!/usr/bin/env python3
"""Prospective parser/provenance/failure tests; never launch native children.

Prepared during the parent Google capture. These tests have not been executed.
Run only after root installs the package and releases validation in its new
worktree. All process-control calls in these tests are mocks.
"""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('compose_correctness_tested', HERE/'correctness.py')
correct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(correct)


class ComposeCorrectnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def focused(self, **changes):
        values = dict(graphs=13011, rounds=14000, calls=84000, pairs=784, vertices=45000, fields=65)
        values.update(changes)
        return ('PASS compose_quotient_map graph_cases={graphs} kernel_calls={calls} '
                'key_pairs={pairs} compose_calls={rounds} compose_vertices={vertices} '
                'all_fields={fields}\n').format(**values)

    def test_focused_six_kernels_and_declared_round_bound(self):
        result = correct.check_focused(self.focused(), '')
        self.assertEqual(result['source_maximum_rounds'], 101481)
        self.assertEqual(result['composition_vertices'], 45000)
        for change in ({'graphs': 13010}, {'rounds': 13010, 'calls': 78060},
                       {'rounds': 101482, 'calls': 608892}, {'calls': 84001},
                       {'pairs': 783}, {'vertices': 0}, {'vertices': 504001}, {'fields': 64}):
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                correct.check_focused(self.focused(**change), '')
        for stdout, stderr in ((self.focused().rstrip(), ''), (self.focused(), 'diagnostic'),
                               (self.focused()+self.focused(), ''), ('PASS\n', '')):
            with self.assertRaises(RuntimeError):
                correct.check_focused(stdout, stderr)

    def full_rows(self):
        rows = []
        for fixture in range(56):
            for order in range(3):
                for seed in (0, 1, 2, 17, 401, 809, 65537, 2**32-1):
                    stats = dict.fromkeys(correct.base.work_fields(), 0)
                    stats.update(contraction_vertices=4+fixture%7, contraction_vertex_visits=20)
                    rows.append(dict(fixture=fixture, order=order, seed=seed,
                                     fingerprint=fixture*3+order, ids=[-3, 0, 7], stats=stats))
        return rows

    def full_output(self, rows):
        return (''.join(json.dumps(row)+'\n' for row in rows),
                'PASS 1248 positional oracle cases; 1344 independently checked full KKT records\n')

    def test_full64_exact_with_only_a_bounded_65th(self):
        reference = self.full_rows()
        composed = copy.deepcopy(reference)
        for row in composed:
            row['stats']['contraction_vertex_visits'] += row['fixture']%4
        summary = correct.compare_full_records(self.full_output(reference), self.full_output(composed))
        self.assertEqual(summary['records'], 1344)
        self.assertEqual(summary['exact_fields'], 64)
        self.assertGreater(summary['additional_vertex_visits'], 0)
        self.assertLessEqual(summary['additional_vertex_visits'], summary['additional_visits_upper_bound'])
        # Zero is intentionally valid here. Dispatch needs the separate review,
        # not a made-up counter increase in terminal calls.
        summary = correct.compare_full_records(self.full_output(reference), self.full_output(reference))
        self.assertEqual(summary['additional_vertex_visits'], 0)
        for change in ('negative', 'excess', 'other-counter', 'fingerprint', 'ids'):
            altered = copy.deepcopy(composed)
            row = altered[0]
            if change == 'negative': row['stats']['contraction_vertex_visits'] = 19
            elif change == 'excess': row['stats']['contraction_vertex_visits'] = 25
            elif change == 'other-counter': row['stats']['initialized_slots'] += 1
            elif change == 'fingerprint': row['fingerprint'] += 1
            else: row['ids'] = [-3, 1, 7]
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                correct.compare_full_records(self.full_output(reference), self.full_output(altered))

    def test_full_record_coverage_types_order_and_duplicates(self):
        good = self.full_rows()
        self.assertEqual(len(correct.full_records(*self.full_output(good))), 1344)
        for change in ('missing', 'order', 'bool-identity', 'bool-stat', 'missing-stat',
                       'extra-stat', 'duplicate-id', 'unsorted-id', 'extra-row-field'):
            rows = copy.deepcopy(good)
            if change == 'missing': rows.pop()
            elif change == 'order': rows[0], rows[1] = rows[1], rows[0]
            elif change == 'bool-identity': rows[0]['fixture'] = False
            elif change == 'bool-stat': rows[0]['stats']['kkt_calls'] = True
            elif change == 'missing-stat': rows[0]['stats'].pop('kkt_calls')
            elif change == 'extra-stat': rows[0]['stats']['unexpected'] = 0
            elif change == 'duplicate-id': rows[0]['ids'] = [0, 0]
            elif change == 'unsorted-id': rows[0]['ids'] = [7, 0]
            else: rows[0]['unexpected'] = True
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                correct.full_records(*self.full_output(rows))
        out, err = self.full_output(good)
        duplicate = out.replace('"fixture": 0', '"fixture": 0, "fixture": 0', 1)
        with self.assertRaises((RuntimeError, ValueError)):
            correct.full_records(duplicate, err)
        for text, diagnostic in ((out.rstrip(), err), (out, err.replace('1248', '1247'))):
            with self.assertRaises(RuntimeError): correct.full_records(text, diagnostic)

    def test_retention_exact_coverage_and_two_topology_diagnostics(self):
        text = ('PASS simple_cases=28 solver_outputs=819 raw_cases=35 exhaustive_cases=35 '
                'rejected_trees=140 rejected_options=10\n')
        correct.check_suite('retention_control_test', text, correct.RETENTION_STDERR)
        for stdout, stderr in ((text.replace('819', '818'), correct.RETENTION_STDERR),
                               (text, ''), (text, correct.RETENTION_STDERR*2),
                               (text+'extra\n', correct.RETENTION_STDERR)):
            with self.assertRaises(RuntimeError):
                correct.check_suite('retention_control_test', stdout, stderr)

    def receipt(self, command, stdout, stderr):
        return dict(command=command, cwd=str(correct.ROOT), validation='pass', exit_code=0,
                    group_empty=True, native_process_may_still_be_running=False, pgid=123,
                    started_monotonic_ns=10, exit_monotonic_ns=20, finished_monotonic_ns=30,
                    deadline_seconds=60, rss_limit_bytes=correct.RSS_BYTES,
                    observations=[dict(validation='pass', rss_kib=1)],
                    stdout_sha256=correct.sha(stdout), stderr_sha256=correct.sha(stderr),
                    environment_policy=dict(removed={'CPATH': None, 'LIBRARY_PATH': None},
                                            required_empty={'CC': None}),
                    cleanup=dict(native_exit_known=True, group_exit_known=True,
                                 native_process_may_still_be_running=False, returncode=0,
                                 process_group=123, group_verification={'validation': 'pass', 'members': []}))

    def review_fixture(self):
        folder = self.root/'review'; folder.mkdir()
        build_path = self.root/'build.json'
        tool = self.root/'objdump'; tool.write_text('mock tool bytes\n')
        source = self.root/'source.cpp'; source.write_text('mock source bytes\n')
        build = dict(parent={'revision': 'a'*40}, source_sha256={str(source): correct.sha(source)}, variants={})
        record = dict(schema='kkt_composed_codegen_review_v1', validation='pass',
                      build_record=str(build_path), parent_revision='a'*40,
                      source_sha256=build['source_sha256'],
                      checks={key: 'Archived observation for '+key+': both source and emitted paths inspected.'
                              for key in correct.DISPATCH_CHECKS}, variants={}, bound_sha256={})
        files = [build_path, tool]
        for field, reviewer in (('notes', '/root'), ('independent_review', '/root/packed_review')):
            note = folder/(field+'.md')
            note.write_text(('This is a mocked substantive independent source/codegen review observation.\n')*3)
            record[field] = dict(path=str(note), sha256=correct.sha(note), reviewer=reviewer)
            files.append(note)
        for name in correct.CODEGEN_VARIANTS:
            target = self.root/name; target.mkdir()
            obj, binary = target/'kkt.o', target/'diagnostic'
            obj.write_text('mock object '+name); binary.write_text('mock binary '+name)
            build['variants'][name] = dict(binary=str(binary), sha256=correct.sha(binary),
                                           objects={name+'/kkt.o': correct.sha(obj)})
            receipt_path = folder/(name+'.json')
            stdout, stderr = receipt_path.with_suffix('.stdout'), receipt_path.with_suffix('.stderr')
            stdout.write_text('mock archived disassembly '+name+'\n'); stderr.write_text('')
            command = correct.ARCH+[str(tool)]+correct.CODEGEN_FLAGS+[str(obj)]
            correct.write(receipt_path, self.receipt(command, stdout, stderr))
            record['variants'][name] = dict(object=str(obj), object_sha256=correct.sha(obj),
                                            binary=str(binary), binary_sha256=correct.sha(binary),
                                            receipt=str(receipt_path))
            files.extend((obj, binary, receipt_path, stdout, stderr))
        correct.write(build_path, build)
        record['build_record_sha256'] = correct.sha(build_path)
        record['bound_sha256'] = {str(p): correct.sha(p) for p in files}
        path = folder/'review.json'; correct.write(path, record)
        return path, record, build_path, build, tool

    def review(self, path, build_path, build, tool, bound=None):
        with mock.patch.object(correct.runner, 'REVISION', 'a'*40), \
             mock.patch.object(correct.runner, 'require_bound_parent'), \
             mock.patch.object(correct, 'OBJDUMP', str(tool)):
            return correct.check_dispatch_review(path, build_path, build, {} if bound is None else bound)

    def test_dispatch_requires_archived_exact_review_not_a_boolean(self):
        path, record, build_path, build, tool = self.review_fixture()
        bound = {}
        result = self.review(path, build_path, build, tool, bound)
        self.assertEqual(result['sha256'], correct.sha(path))
        self.assertEqual(bound[str(path)], correct.sha(path))
        self.assertTrue(set(record['bound_sha256']) <= set(bound))
        for change in ('pending', 'parent', 'build', 'source', 'missing-variant', 'wrong-object',
                       'boolean-check', 'missing-check', 'no-notes', 'same-reviewer', 'missing-binding'):
            bad = copy.deepcopy(record)
            if change == 'pending': bad['validation'] = 'pending'
            elif change == 'parent': bad['parent_revision'] = 'b'*40
            elif change == 'build': bad['build_record_sha256'] = '0'*64
            elif change == 'source': bad['source_sha256'] = {}
            elif change == 'missing-variant': bad['variants'].pop('old_packed-reference')
            elif change == 'wrong-object': bad['variants']['composed-reference']['object_sha256'] = '0'*64
            elif change == 'boolean-check': bad['checks'][correct.DISPATCH_CHECKS[0]] = True
            elif change == 'missing-check': bad['checks'].pop(correct.DISPATCH_CHECKS[0])
            elif change == 'no-notes': bad['notes']['sha256'] = '0'*64
            elif change == 'same-reviewer': bad['independent_review']['reviewer'] = bad['notes']['reviewer']
            else: bad['bound_sha256'].pop(str(tool))
            correct.write(path, bad)
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                self.review(path, build_path, build, tool)

    def test_dispatch_fails_on_artifact_drift_wrong_command_and_nonzero_exit(self):
        path, record, build_path, build, tool = self.review_fixture()
        receipt_path = Path(record['variants']['composed-reference']['receipt'])
        receipt, _ = correct.read(receipt_path)
        for change in ('object-drift', 'output-drift', 'receipt-command', 'receipt-exit', 'unknown-group'):
            changed_path = None
            previous = None
            if change == 'object-drift':
                changed_path = Path(record['variants']['composed-reference']['object'])
            elif change == 'output-drift': changed_path = receipt_path.with_suffix('.stdout')
            if changed_path is not None:
                previous = changed_path.read_bytes(); changed_path.write_bytes(previous+b'drift')
            else:
                bad_receipt = copy.deepcopy(receipt)
                if change == 'receipt-command': bad_receipt['command'] = ['wrong']
                elif change == 'receipt-exit': bad_receipt['exit_code'] = 1
                else: bad_receipt['cleanup']['group_exit_known'] = False
                correct.write(receipt_path, bad_receipt)
            try:
                with self.subTest(change=change), self.assertRaises(RuntimeError):
                    self.review(path, build_path, build, tool)
            finally:
                if changed_path is not None: changed_path.write_bytes(previous)
                correct.write(receipt_path, receipt)

    def test_child_uses_remaining_campaign_budget_and_requires_clean_environment(self):
        gate = correct.Gate.__new__(correct.Gate)
        gate.bound, gate.commands, gate.started = {}, [], 0
        folder = self.root/'child'; folder.mkdir()
        command = ['mock-child']
        observed = {}
        dirty = False
        def owned(argv, output, label, *, timeout, rss_cap):
            observed.update(timeout=timeout, rss_cap=rss_cap)
            stdout, stderr = output/(label+'.stdout'), output/(label+'.stderr')
            stdout.write_text(''); stderr.write_text('')
            receipt = self.receipt(argv, stdout, stderr)
            receipt['deadline_seconds'] = timeout
            receipt['rss_limit_bytes'] = rss_cap
            if dirty:
                receipt['environment_policy']['required_empty']['CC'] = 'injected-compiler'
            correct.write(output/(label+'.json'), receipt)
        with mock.patch.object(correct.base, 'run_owned', side_effect=owned), \
             mock.patch.object(correct.base, 'sampler', return_value=mock.Mock(poisoned=False)), \
             mock.patch.object(correct.base, '_launch_blocked', False), \
             mock.patch.object(correct.time, 'monotonic_ns', side_effect=[3599*10**9, 3599500000000]):
            self.assertEqual(gate.child(folder, 'bounded', command), ('', ''))
        self.assertEqual(observed['timeout'], 1)
        self.assertEqual(len(gate.commands), 1)
        dirty = True
        with mock.patch.object(correct.base, 'run_owned', side_effect=owned), \
             mock.patch.object(correct.base, 'sampler', return_value=mock.Mock(poisoned=False)), \
             mock.patch.object(correct.base, '_launch_blocked', False), \
             mock.patch.object(correct.time, 'monotonic_ns', side_effect=[3599*10**9, 3599500000000]), \
             self.assertRaisesRegex(RuntimeError, 'unclean child toolchain environment'):
            gate.child(folder, 'dirty-environment', command)
        self.assertEqual(len(gate.commands), 1)

    def test_partial_execution_never_leaves_a_pass_gate(self):
        output = self.root/'failed-campaign'
        fake = mock.Mock()
        fake.build = dict(source_sha256={}, sdk='/mock-sdk', parent={'revision': 'a'*40})
        fake.bound, fake.commands, fake.executions = {}, [], []
        fake.started = time.monotonic_ns()
        fake.dispatch_review = {'record': '/mock-review', 'sha256': '0'*64}
        fake.child.side_effect = RuntimeError('mock child failed before completion')
        build_path = self.root/'build.json'; build_path.write_text('{}')
        with mock.patch.object(correct, 'Gate', return_value=fake), \
             self.assertRaisesRegex(RuntimeError, 'mock child failed'):
            correct.run(output, build_path, self.root/'review.json')
        status, _ = correct.read(output/'gate.json')
        self.assertEqual(status['validation'], 'failed')
        self.assertFalse(status['native_pass'])
        self.assertFalse(status['sanitizers_pass'])
        self.assertFalse(status['focused_n_or_zero_pass'])
        self.assertFalse(status['owned_groups_empty'])
        self.assertTrue(status['native_process_may_still_be_running'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
