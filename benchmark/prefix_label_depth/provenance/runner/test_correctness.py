#!/usr/bin/env python3
"""Prospective parser/provenance/failure tests; never launch native children.

Prepared source only. These tests have not been executed.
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
spec = importlib.util.spec_from_file_location('prefix_correctness_tested', HERE/'correctness.py')
correct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(correct)


class PrefixCorrectnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def focused(self, **changes):
        values = dict(policies=3, trees=504, queries=6276084, widths=201, masks=66, appends=84,
                      scalar=4289, word_trees=490, fallback_trees=14, word_queries=6000000,
                      fallback_queries=276084, labels=10000, equal=1000, depth=2047)
        values.update(changes)
        return ('prefix_label_depth_test pass policies={policies} trees={trees} queries={queries} '
                'width_checks={widths} mask_checks={masks} append_checks={appends} scalar_queries={scalar} '
                'word_trees={word_trees} fallback_trees={fallback_trees} word_queries={word_queries} '
                'fallback_queries={fallback_queries} label_checks={labels} '
                'equal_code_distinct_pairs={equal} maximum_depth={depth}\n').format(**values)

    def test_focused_three_helpers_declared_coverage_and_both_query_modes(self):
        result = correct.check_focused(self.focused(), '')
        self.assertEqual(result['queries_per_policy'], 6276084)
        self.assertEqual(result['scalar_queries'], 4289)
        self.assertEqual(result['word_queries']+result['fallback_queries'], 6276084)
        for change in ({'policies': 4}, {'trees': 503}, {'queries': 6276083}, {'widths': 200},
                       {'masks': 65}, {'appends': 83}, {'scalar': 4288}, {'depth': 2046},
                       {'word_trees': 0}, {'fallback_trees': 0}, {'word_trees': 491},
                       {'word_queries': 0}, {'fallback_queries': 0}, {'word_queries': 6000001},
                       {'labels': 0}, {'labels': 6000001}, {'equal': 0}, {'equal': 6000001}):
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                correct.check_focused(self.focused(**change), '')
        for stdout, stderr in ((self.focused().rstrip(), ''), (self.focused(), 'diagnostic'),
                               (self.focused()+self.focused(), ''), ('PASS\n', '')):
            with self.assertRaises(RuntimeError): correct.check_focused(stdout, stderr)

    def full_rows(self):
        rows = []
        for fixture in range(56):
            for order in range(3):
                for seed in (0, 1, 2, 17, 401, 809, 65537, 2**32-1):
                    stats = dict.fromkeys(correct.base.work_fields(), 0)
                    stats.update(lca_vertices=fixture%7, lca_euler_entries=max(0,2*(fixture%7)-1), initialized_slots=100,
                                 lca_block_scan_visits=20)
                    rows.append(dict(fixture=fixture, order=order, seed=seed,
                                     fingerprint=fixture*3+order, ids=[-3, 0, 7], stats=stats))
        return rows

    def full_output(self, rows):
        return (''.join(json.dumps(row)+'\n' for row in rows),
                'PASS 1248 positional oracle cases; 1344 independently checked full KKT records\n')

    def test_full63_unchanged_and_three_to_two_exact_vertex_deltas(self):
        reference = self.full_rows()
        records = copy.deepcopy(reference)
        for row in records:
            row['stats']['initialized_slots'] += 3*row['stats']['lca_vertices']
            row['stats']['lca_block_scan_visits'] += 2*row['stats']['lca_vertices']
        summary = correct.compare_full_records(self.full_output(reference), self.full_output(records))
        self.assertEqual(summary['records'], 1344)
        self.assertEqual(summary['unchanged_fields'], 63)
        self.assertGreater(summary['additional_initialized_slots'], 0)
        self.assertEqual(summary['additional_initialized_slots'], 3*summary['reference_lca_vertices'])
        self.assertEqual(2*summary['additional_initialized_slots'], 3*summary['additional_block_scan_visits'])
        with self.assertRaises(RuntimeError):
            correct.compare_full_records(self.full_output(reference), self.full_output(reference))
        # A record with no LCA construction has exactly zero delta, not extra work.
        empty = copy.deepcopy(reference)
        for row in empty: row['stats']['lca_vertices'] = row['stats']['lca_euler_entries'] = 0
        summary = correct.compare_full_records(self.full_output(empty), self.full_output(empty))
        self.assertEqual(summary['additional_initialized_slots'], 0)
        for change in ('missing-initialization', 'extra-scan', 'wrong-vertices', 'other-counter', 'fingerprint', 'ids'):
            altered = copy.deepcopy(records)
            row = altered[24]
            if change == 'missing-initialization': row['stats']['initialized_slots'] -= 1
            elif change == 'extra-scan': row['stats']['lca_block_scan_visits'] += 1
            elif change == 'wrong-vertices': row['stats']['lca_vertices'] += 1
            elif change == 'other-counter': row['stats']['contraction_vertex_visits'] += 1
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
                    duration_s=20/1e9, rss_samples=1, peak_sampled_group_rss_bytes=1024,
                    deadline_seconds=60, rss_limit_bytes=correct.RSS_BYTES,
                    observations=[dict(validation='pass', rss_kib=1)],
                    stdout_sha256=correct.sha(stdout), stderr_sha256=correct.sha(stderr),
                    environment_policy=dict(removed={'CPATH': None, 'LIBRARY_PATH': None},
                                            required_empty=dict.fromkeys(correct.base.EMPTY_ENVIRONMENT)),
                    cleanup=dict(native_exit_known=True, group_exit_known=True,
                                 native_process_may_still_be_running=False, returncode=0,
                                 process_group=123, group_verification={'validation': 'pass', 'members': []}))

    def review_fixture(self):
        folder = self.root/'review'; folder.mkdir()
        build_path = self.root/'build.json'
        tool = self.root/'objdump'; tool.write_text('mock tool bytes\n')
        source = self.root/'source.cpp'; source.write_text('mock source bytes\n')
        build = dict(parent={'revision': 'a'*40, 'policy': 'composed'},
                     source_sha256={str(source): correct.sha(source)}, variants={})
        record = dict(schema='kkt_prefix_codegen_review_v1', validation='pass',
                      build_record=str(build_path), parent_revision='a'*40, parent_policy='composed',
                      source_sha256=build['source_sha256'],
                      checks={key: 'Archived observation for '+key+': both source and emitted paths inspected.'
                              for key in correct.DISPATCH_CHECKS}, variants={}, bound_sha256={})
        files = [build_path, tool]
        for field, reviewer in (('notes', '/root'), ('independent_review', '/root/packed_review')):
            note = folder/(field+'.md')
            note.write_text(('This is a mocked substantive independent source/codegen review observation.\n')*3)
            record[field] = dict(path=str(note), sha256=correct.sha(note), reviewer=reviewer)
            files.append(note)
        sequence = 0
        for name in correct.CODEGEN_VARIANTS:
            target = self.root/name; target.mkdir()
            obj, binary = target/'verifier_v2.o', target/'diagnostic'
            obj.write_text('mock object '+name); binary.write_text('mock binary '+name)
            build['variants'][name] = dict(binary=str(binary), sha256=correct.sha(binary),
                                           objects={name+'/verifier_v2.o': correct.sha(obj)})
            record['variants'][name] = dict(object=str(obj), object_sha256=correct.sha(obj),
                                            binary=str(binary), binary_sha256=correct.sha(binary))
            files.extend((obj, binary))
            for artifact, receipt_key in ((obj, 'object_receipt'), (binary, 'binary_receipt')):
                receipt_path = folder/(name+'-'+receipt_key+'.json')
                stdout, stderr = receipt_path.with_suffix('.stdout'), receipt_path.with_suffix('.stderr')
                stdout.write_text('mock archived disassembly '+str(artifact)+'\n'); stderr.write_text('')
                command = correct.ARCH+[str(tool)]+correct.CODEGEN_FLAGS+[str(artifact)]
                receipt = self.receipt(command, stdout, stderr)
                receipt.update(started_monotonic_ns=100*sequence+10,
                               exit_monotonic_ns=100*sequence+20,
                               finished_monotonic_ns=100*sequence+30)
                sequence += 1
                correct.write(receipt_path, receipt)
                record['variants'][name][receipt_key] = str(receipt_path)
                files.extend((receipt_path, stdout, stderr))
        correct.write(build_path, build)
        record['build_record_sha256'] = correct.sha(build_path)
        record['bound_sha256'] = {str(p): correct.sha(p) for p in files}
        path = folder/'review.json'; correct.write(path, record)
        return path, record, build_path, build, tool

    def review(self, path, build_path, build, tool, bound=None):
        with mock.patch.object(correct.runner, 'REVISION', 'a'*40), \
             mock.patch.object(correct.runner, 'PARENT_POLICY', 'composed'), \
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
        for change in ('pending', 'parent', 'parent-policy', 'build', 'source', 'missing-variant', 'wrong-object',
                       'wrong-binary', 'missing-binary-receipt', 'boolean-check', 'missing-check',
                       'no-notes', 'same-reviewer', 'missing-binding'):
            bad = copy.deepcopy(record)
            if change == 'pending': bad['validation'] = 'pending'
            elif change == 'parent': bad['parent_revision'] = 'b'*40
            elif change == 'parent-policy': bad['parent_policy'] = 'packed'
            elif change == 'build': bad['build_record_sha256'] = '0'*64
            elif change == 'source': bad['source_sha256'] = {}
            elif change == 'missing-variant': bad['variants'].pop('old_parent-reference')
            elif change == 'wrong-object': bad['variants']['prefix-reference']['object_sha256'] = '0'*64
            elif change == 'wrong-binary': bad['variants']['prefix-reference']['binary_sha256'] = '0'*64
            elif change == 'missing-binary-receipt': bad['variants']['prefix-reference'].pop('binary_receipt')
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
        receipt_path = Path(record['variants']['prefix-reference']['binary_receipt'])
        receipt, _ = correct.read(receipt_path)
        for change in ('object-drift', 'output-drift', 'receipt-command', 'receipt-exit', 'unknown-group'):
            changed_path = None
            previous = None
            if change == 'object-drift':
                changed_path = Path(record['variants']['prefix-reference']['object'])
            elif change == 'output-drift': changed_path = receipt_path.with_suffix('.stdout')
            if changed_path is not None:
                previous = changed_path.read_bytes(); changed_path.write_bytes(previous+b'drift')
            else:
                bad_receipt = copy.deepcopy(receipt)
                if change == 'receipt-command': bad_receipt['command'] = ['wrong']
                elif change == 'receipt-exit': bad_receipt['exit_code'] = 1
                else: bad_receipt['cleanup']['group_exit_known'] = False
                correct.write(receipt_path, bad_receipt)
                updated = copy.deepcopy(record)
                updated['bound_sha256'][str(receipt_path)] = correct.sha(receipt_path)
                correct.write(path, updated)
            try:
                with self.subTest(change=change), self.assertRaises(RuntimeError):
                    self.review(path, build_path, build, tool)
            finally:
                if changed_path is not None: changed_path.write_bytes(previous)
                correct.write(receipt_path, receipt)
                correct.write(path, record)

    def test_dispatch_rejects_hash_bound_overlapping_codegen_receipts(self):
        path, record, build_path, build, tool = self.review_fixture()
        name = correct.CODEGEN_VARIANTS[0]
        first_path = Path(record['variants'][name]['object_receipt'])
        second_path = Path(record['variants'][name]['binary_receipt'])
        first, _ = correct.read(first_path)
        second, _ = correct.read(second_path)
        second['started_monotonic_ns'] = first['finished_monotonic_ns']-1
        correct.write(second_path, second)
        record['bound_sha256'][str(second_path)] = correct.sha(second_path)
        correct.write(path, record)
        with self.assertRaisesRegex(RuntimeError, 'overlapping or unordered codegen receipts'):
            self.review(path, build_path, build, tool)

    def test_child_uses_remaining_campaign_budget_and_requires_clean_environment(self):
        gate = correct.Gate.__new__(correct.Gate)
        gate.bound, gate.commands, gate.started = {}, [], 0
        folder = self.root/'child'; folder.mkdir()
        command = ['mock-child']
        observed = {}
        dirty = None
        def owned(argv, output, label, *, timeout, rss_cap):
            observed.update(timeout=timeout, rss_cap=rss_cap)
            stdout, stderr = output/(label+'.stdout'), output/(label+'.stderr')
            stdout.write_text(''); stderr.write_text('')
            receipt = self.receipt(argv, stdout, stderr)
            receipt['deadline_seconds'] = timeout
            receipt['rss_limit_bytes'] = rss_cap
            if dirty == 'value':
                receipt['environment_policy']['required_empty']['CC'] = 'injected-compiler'
            elif dirty == 'empty':
                receipt['environment_policy']['required_empty'] = {}
            correct.write(output/(label+'.json'), receipt)
        with mock.patch.object(correct.base, 'run_owned', side_effect=owned), \
             mock.patch.object(correct.base, 'sampler', return_value=mock.Mock(poisoned=False)), \
             mock.patch.object(correct.base, '_launch_blocked', False), \
             mock.patch.object(correct.time, 'monotonic_ns', side_effect=[3599*10**9, 3599500000000]):
            self.assertEqual(gate.child(folder, 'bounded', command), ('', ''))
        self.assertEqual(observed['timeout'], 1)
        self.assertEqual(len(gate.commands), 1)
        for dirty in ('value', 'empty'):
            with mock.patch.object(correct.base, 'run_owned', side_effect=owned), \
                 mock.patch.object(correct.base, 'sampler', return_value=mock.Mock(poisoned=False)), \
                 mock.patch.object(correct.base, '_launch_blocked', False), \
                 mock.patch.object(correct.time, 'monotonic_ns', side_effect=[3599*10**9, 3599500000000]), \
                 self.assertRaisesRegex(RuntimeError, 'unclean child toolchain environment'):
                gate.child(folder, 'dirty-environment-'+dirty, command)
        self.assertEqual(len(gate.commands), 1)

    def macro_fixture(self):
        folder = self.root/'native'; folder.mkdir()
        source = self.root/'verifier/verifier_v2.cpp'; source.parent.mkdir(); source.write_text('mock bound verifier source\n')
        compiler = self.root/'clang++'; compiler.write_text('mock compiler bytes\n')
        build = dict(base_flags=['-O3', correct.COMPRESSED], source_sha256={str(source): correct.sha(source)})
        build_path = self.root/'build.json'; correct.write(build_path, build)
        gate = dict(macro_prerequisites_pass=True, build_record=str(build_path),
                    build_record_sha256=correct.sha(build_path), commands=[], macro_negative_executions=[])
        # COMPRESSED is a base flag; DEPTH/PREFIX are TU-specific.
        full = [correct.PREFIX, correct.DEPTH]
        for index, missing in enumerate(correct.PREREQUISITES):
            path = folder/('reject-prerequisite-'+str(index)+'.json')
            stdout, stderr = path.with_suffix('.stdout'), path.with_suffix('.stderr')
            stdout.write_text(''); stderr.write_text('verifier_v2.cpp:1:1: error: '+correct.PREREQUISITE_ERROR+'\n')
            command = correct.ARCH+[str(compiler)]+[x for x in build['base_flags']+full if x != missing]
            command += ['-fsyntax-only', str(source)]
            receipt = self.receipt(command, stdout, stderr)
            receipt.update(cwd=str(self.root), validation='failed', exit_code=1,
                           error="RuntimeError('nonzero native exit')", deadline_seconds=180,
                           rss_limit_bytes=4*1024**3, started_monotonic_ns=100*index+10,
                           exit_monotonic_ns=100*index+20, finished_monotonic_ns=100*index+30)
            receipt['cleanup']['returncode'] = 1
            correct.write(path, receipt)
            gate['commands'].append(dict(receipt=str(path), command=command, validation='expected-rejection',
                expected_exit=1, timeout=180, rss_cap=4*1024**3))
            gate['macro_negative_executions'].append(dict(missing_prerequisite=missing, receipt=str(path), actual_exit=1))
        return gate, build_path, build, compiler, full

    def test_prerequisite_diagnostic_requires_the_exact_quoted_or_bare_guard(self):
        for message in (correct.PREREQUISITE_ERROR, '"'+correct.PREREQUISITE_ERROR+'"'):
            correct.check_prerequisite_diagnostic('', 'verifier_v2.cpp:1:1: error: '+message+'\n')
        for message in ('unexpected '+correct.PREREQUISITE_ERROR, correct.PREREQUISITE_ERROR+' extra',
                        '"'+correct.PREREQUISITE_ERROR, correct.PREREQUISITE_ERROR+'"'):
            with self.subTest(message=message), self.assertRaises(RuntimeError):
                correct.check_prerequisite_diagnostic('', 'verifier_v2.cpp:1:1: error: '+message+'\n')

    def macro_review(self, gate, build_path, build, compiler, full, bound=None):
        with mock.patch.object(correct, 'ROOT', self.root), \
             mock.patch.object(correct, 'NATIVE', str(compiler)), \
             mock.patch.object(correct.runner, 'require_bound_parent'), \
             mock.patch.object(correct.runner, 'defines', return_value=full):
            return correct.check_macro_prerequisites(gate, build_path, build, {} if bound is None else bound)

    def test_macro_prerequisites_replay_failed_receipts_and_exact_commands(self):
        gate, path, build, compiler, full = self.macro_fixture()
        bound = {}
        self.assertEqual(self.macro_review(gate, path, build, compiler, full, bound)['rejections'], 2)
        self.assertIn(str(compiler), bound)
        receipt_path = Path(gate['macro_negative_executions'][0]['receipt'])
        original, _ = correct.read(receipt_path)
        for mutation in ('pass-flag', 'missing', 'wrong-exit', 'wrong-error', 'cleanup', 'environment', 'command', 'diagnostic'):
            changed = copy.deepcopy(gate)
            receipt = copy.deepcopy(original)
            if mutation == 'pass-flag': changed['macro_prerequisites_pass'] = False
            elif mutation == 'missing': changed['macro_negative_executions'].pop()
            elif mutation == 'wrong-exit': receipt['exit_code'] = 0
            elif mutation == 'wrong-error': receipt['error'] = "RuntimeError('native deadline')"
            elif mutation == 'cleanup': receipt['cleanup']['group_exit_known'] = False
            elif mutation == 'environment': receipt['environment_policy']['required_empty'] = {}
            elif mutation == 'command': receipt['command'] = ['wrong']
            else:
                receipt_path.with_suffix('.stderr').write_text('unrelated compiler failure\n')
                receipt['stderr_sha256'] = correct.sha(receipt_path.with_suffix('.stderr'))
            correct.write(receipt_path, receipt)
            try:
                with self.subTest(mutation=mutation), self.assertRaises(RuntimeError):
                    self.macro_review(changed, path, build, compiler, full)
            finally:
                receipt_path.with_suffix('.stderr').write_text('verifier_v2.cpp:1:1: error: '+correct.PREREQUISITE_ERROR+'\n')
                correct.write(receipt_path, original)

    def test_expected_compiler_rejection_does_not_relabel_the_owned_receipt(self):
        gate = correct.Gate.__new__(correct.Gate)
        gate.bound, gate.commands, gate.started = {}, [], 0
        folder = self.root/'negative-child'; folder.mkdir()
        command = ['mock-compiler', '-fsyntax-only']
        def owned(argv, output, label, *, timeout, rss_cap):
            stdout, stderr = output/(label+'.stdout'), output/(label+'.stderr')
            stdout.write_text(''); stderr.write_text('error: '+correct.PREREQUISITE_ERROR+'\n')
            receipt = self.receipt(argv, stdout, stderr)
            receipt.update(validation='failed', exit_code=1, error="RuntimeError('nonzero native exit')",
                           deadline_seconds=timeout, rss_limit_bytes=rss_cap)
            receipt['cleanup']['returncode'] = 1
            correct.write(output/(label+'.json'), receipt)
            raise RuntimeError('nonzero native exit')
        with mock.patch.object(correct.base, 'run_owned', side_effect=owned), \
             mock.patch.object(correct.base, 'sampler', return_value=mock.Mock(poisoned=False)), \
             mock.patch.object(correct.base, '_launch_blocked', False), \
             mock.patch.object(correct.time, 'monotonic_ns', side_effect=[3599*10**9, 3599500000000]):
            output = gate.child(folder, 'expected', command, expected_exit=1)
        correct.check_prerequisite_diagnostic(*output)
        receipt, _ = correct.read(folder/'expected.json')
        self.assertEqual((receipt['validation'], receipt['exit_code']), ('failed', 1))
        self.assertEqual(gate.commands[0]['validation'], 'expected-rejection')
        self.assertEqual(gate.commands[0]['timeout'], 1)

    def test_partial_execution_never_leaves_a_pass_gate(self):
        output = self.root/'failed-campaign'
        fake = mock.Mock()
        fake.build = dict(source_sha256={}, sdk='/mock-sdk', parent={'revision': 'a'*40, 'policy': 'composed'})
        fake.bound, fake.commands, fake.executions, fake.macro_negative_executions = {}, [], [], []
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
        self.assertFalse(status['focused_exact_prefix_pass'])
        self.assertFalse(status['macro_prerequisites_pass'])
        self.assertEqual(status['macro_negative_executions'], [])
        self.assertFalse(status['owned_groups_empty'])
        self.assertTrue(status['native_process_may_still_be_running'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
