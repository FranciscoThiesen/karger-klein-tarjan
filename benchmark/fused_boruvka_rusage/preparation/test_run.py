"""Narrow pure fixtures; importing run does not load experiment modules or launch children."""
import copy
from pathlib import Path
from types import SimpleNamespace
import unittest
import sys
import run


def parser():
    cases = [dict(family=f, n=n, graph_seed=g, sampling_seed=3001)
             for j, g in enumerate((19000013, 19000043))
             for n in ((1024, 16384, 262144, 1048576) if j == 0 else (1048576, 262144, 16384, 1024))
             for f in ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')]
    return SimpleNamespace(cases=lambda: cases)


def build():
    return dict(variants={p: dict(binary='/out/'+p+'/diagnostic', binary_sha256=('a' if p == 'reference' else 'b')*64)
                          for p in run.POLICIES})


class PairedTests(unittest.TestCase):
    def test_legacy_import_roots_are_isolated_and_restored(self):
        name = '_paired_rusage_pure_fake_helper'
        self.assertNotIn(name, sys.modules)
        prefix = SimpleNamespace(__file__=str(run.PREFIX_ROOT/'benchmark/fake.py'))
        metadata = SimpleNamespace(__file__=str(run.FUSION_ROOT/'benchmark/fake.py'))
        sys.modules[name] = prefix
        try:
            with run.project_imports():
                self.assertNotIn(name, sys.modules)
                sys.modules[name] = metadata
            self.assertIs(sys.modules[name], prefix)
            with self.assertRaisesRegex(RuntimeError, 'deliberate'):
                with run.project_imports():
                    sys.modules[name] = metadata
                    raise RuntimeError('deliberate')
            self.assertIs(sys.modules[name], prefix)
        finally: sys.modules.pop(name, None)

    def test_fresh_reference_and_exact_seven_shared_objects(self):
        original={'/original/'+name:str(i)*64 for i,name in enumerate(run.OBJECT_NAMES)}
        stage={'generated_sha256':{'/core/native-reference-reference-kkt.o':'a'*64,
                                   '/core/native-reference-fused-kkt.o':'b'*64}}
        result=run.paired_objects(stage,Path('/core'),original)
        self.assertEqual(result['reference']['/core/native-reference-reference-kkt.o'],'a'*64)
        self.assertEqual(result['fused']['/core/native-reference-fused-kkt.o'],'b'*64)
        self.assertEqual(len(set(result['reference'])&set(result['fused'])),7)
        for name in run.OBJECT_NAMES[:-1]:
            self.assertEqual(result['reference']['/original/'+name],original['/original/'+name])
        bad=dict(original);bad.pop('/original/verifier_v2.o')
        with self.assertRaisesRegex(RuntimeError,'exact original eight'):
            run.paired_objects(stage,Path('/core'),bad)
        bad=copy.deepcopy(stage);bad['generated_sha256']['/core/native-reference-fused-kkt.o']='a'*64
        with self.assertRaisesRegex(RuntimeError,'sole KKT object pivot'):
            run.paired_objects(bad,Path('/core'),original)

    def test_complete_balanced_schedule(self):
        schedule = run.schedule(parser()); declared = run.declaration(parser())
        self.assertEqual(len(schedule), 48)
        self.assertEqual(declared['reference_policy'], 'fresh_composed_prefix031')
        self.assertEqual(len({tuple(x['case'].values()) for x in schedule}), 24)
        self.assertEqual((declared['rows'], declared['warmup_rows'], declared['retained_rows']), (144, 48, 96))
        self.assertEqual(sum(x['order'] == 'AB' and x['position'] == 0 for x in schedule), 12)
        self.assertEqual(sum(x['order'] == 'BA' and x['position'] == 0 for x in schedule), 12)
        for i in range(24):
            pair = schedule[2*i:2*i+2]
            self.assertEqual([x['case_index'] for x in pair], [i, i])
            self.assertEqual([x['position'] for x in pair], [0, 1])
            self.assertEqual([x['policy'] for x in pair], ['reference', 'fused'] if i%2 == 0 else ['fused', 'reference'])
            self.assertEqual(pair[0]['case'], pair[1]['case'])
        with self.assertRaises(RuntimeError): run.schedule(SimpleNamespace(cases=lambda: parser().cases()[:-1]))

    def test_policy_binary_and_receipt_binding(self):
        items = run.schedule(parser()); record = build()
        for index, item in enumerate(items):
            command = run.command(record, item)
            saved = run.child_binding(index, item, record, Path('/capture'), 300)
            self.assertEqual(command[2], '/out/'+item['policy']+'/diagnostic')
            self.assertEqual(command[3:], [item['case']['family'], str(item['case']['n']),
                             str(item['case']['graph_seed']), '3001', '2'])
            self.assertEqual(saved['binary'], command[2])
            self.assertEqual(saved['binary_sha256'], record['variants'][item['policy']]['binary_sha256'])
            self.assertEqual(saved['receipt'], f'/capture/{index:03d}-{item["policy"]}.json')
            for field, value in (('policy', 'wrong'), ('index', True), ('binary', '/out/wrong'),
                                 ('binary_sha256', '0'*64), ('order', 'wrong'), ('deadline_seconds', 299)):
                changed = copy.deepcopy(saved); changed[field] = value
                self.assertFalse(run.exact(saved, changed))
        bad = dict(items[0], policy='old_prefix')
        with self.assertRaises(RuntimeError): run.command(record, bad)
        with self.assertRaises(RuntimeError): run.child_binding(0, bad, record, Path('/capture'), 300)

    def test_six_links_profiles_no_compile(self):
        context = dict(selected={'sdk': '/SDK'}, main={'artifacts': {'main_object': '/counter/main.o'}},
                       objects={p: {f'/old/{p}/{name}': 'a'*64 for name in run.OBJECT_NAMES} for p in run.POLICIES})
        recipes = run.recipes(context, Path('/new'))
        self.assertEqual(len(recipes), 6)
        for offset, policy in ((0, 'reference'), (3, 'fused')):
            path, argv, seconds, rss = recipes[offset]
            self.assertEqual(path, Path('/new')/policy/'link.json')
            self.assertEqual([a for a in argv if a.endswith('.o')], list(context['objects'][policy])+['/counter/main.o'])
            self.assertNotIn('-c', argv); self.assertNotIn('-flto', argv)
            self.assertEqual(argv[-3:], ['-Wl,-stack_size,0x20000000', '-o', f'/new/{policy}/diagnostic'])
            self.assertEqual((seconds, rss), (60, 12*1024**3))
            self.assertEqual(recipes[offset+1][1], ['/usr/bin/file', '-b', f'/new/{policy}/diagnostic'])
            self.assertEqual(recipes[offset+2][1], ['/usr/bin/otool', '-l', f'/new/{policy}/diagnostic'])

    def test_effective_assertion_and_main_flags(self):
        def argv(root, extra=()):
            return run.ARCH+['/usr/bin/clang++', '-std=c++17', '-O3', '-march=native', '-I'+str(root)]+list(extra)+['-c', '/source.cpp', '-o', '/main.o']
        old = run.main_flags(argv(Path('/prefix')), Path('/prefix'))
        self.assertEqual(old, run.main_flags(argv(Path('/metadata'), ['-UNDEBUG']), Path('/metadata')))
        self.assertEqual(old, run.main_flags(argv(Path('/metadata'), ['-DNDEBUG=0', '-UNDEBUG']), Path('/metadata')))
        for flags in (['-DNDEBUG'], ['-UNDEBUG', '-DNDEBUG=0'], ['-flto'], ['-fsanitize=address'],
                      ['-DKKT_ENABLE_WORK_STATS'], ['-DKKT_ENABLE_PHASE_STATS'], ['-DKKT_SCALING_ALLOCATIONS']):
            with self.subTest(flags=flags):
                with self.assertRaises(RuntimeError): run.main_flags(argv(Path('/prefix'), flags), Path('/prefix'))
        with self.assertRaises(RuntimeError): run.main_flags(argv(Path('/other')), Path('/prefix'))

    def test_deadline_and_late_failure(self):
        self.assertEqual(run.remaining(10, 10), 300)
        self.assertEqual(run.remaining(10, 10+7199*10**9), 1)
        for start, now in ((10, 9), (10, 10+7200*10**9), (True, 10)):
            with self.assertRaises(RuntimeError): run.remaining(start, now)
        for end, blocked in ((7201*10**9, False), (20, True), (9, False)):
            record = {'validation': 'pass'}; run.finish(record, 10, end, blocked)
            self.assertEqual(record['validation'], 'failed')
            self.assertEqual(record['native_process_may_still_be_running'], blocked)
            self.assertEqual(record['owned_groups_empty'], not blocked)
        record = {'validation': 'failed', 'error': 'original'}
        run.finish(record, 10, 20, False); self.assertEqual(record['error'], 'original')

    def test_pair_identity_without_raw_mutation(self):
        item = run.schedule(parser())[0]
        row = dict(item['case'], m=32768, input_fingerprint=123, topology_fingerprint=456)
        rows = [dict(row, repetition=i) for i in range(3)]; before = copy.deepcopy(rows); ledger = {}
        run.fixture_pair(ledger, item, rows)
        run.fixture_pair(ledger, dict(item, policy='fused'), rows)
        self.assertEqual(rows, before)
        for key in ('m', 'input_fingerprint', 'topology_fingerprint'):
            changed = copy.deepcopy(rows)
            for value in changed: value[key] += 1
            with self.subTest(key=key):
                with self.assertRaises(RuntimeError): run.fixture_pair(ledger, item, changed)
        with self.assertRaises(RuntimeError): run.fixture_pair(ledger, item, rows[:2])


if __name__ == '__main__': unittest.main()
