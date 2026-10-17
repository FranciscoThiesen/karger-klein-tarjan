"""Pure mock tests. No test/compiler/native command has been run in preparation."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('working_set_test_runner',HERE/'run.py')
run=importlib.util.module_from_spec(spec); spec.loader.exec_module(run)
p=run.parser


def fixture(specification):
    rows=[]; n=2*(1<<specification['height'])-1; q=1<<specification['qbits']
    for index,wanted in enumerate(p.schedule(specification)):
        width=1<<wanted['width_bits']; unique=2*min(width,q)
        rows.append(dict(schema='kkt_prefix_working_set_row_v1',height=specification['height'],n=n,q=q,
                         seed=specification['seed'],order=specification['order'],rotation=specification['rotation'],
                         **wanted,checksum=q,wall_ns=100,cpu_ns=90,utc_start_ns=1000000+1000*index,
                         utc_end_ns=1000200+1000*index,stream_digest=1000+specification['seed']+wanted['width_bits'],
                         unique_endpoints=unique,touched_label_bytes=16*unique,addressable_label_bytes=32*width,
                         cacheline_bytes=64,page_bytes=16384,touched_cachelines=max(1,(16*unique+63)//64),
                         touched_pages=max(1,(16*unique+16383)//16384),label_base_address=4096,
                         pair_buffer_address=1<<30,full_label_bytes=16*n,pair_buffer_bytes=8*q,
                         coverage_buffer_bytes=2*(1<<specification['high']),coverage_buffer_address=1<<29,
                         maximum_label_bits=2*specification['height']-1,constructor_ns=100,setup_ns=200,validation='pass'))
    return rows


def output(rows): return '\n'.join(json.dumps(row) for row in rows)+'\n'


class WorkingSetTests(unittest.TestCase):
    def test_complete_balanced_schedule(self):
        curves=[fixture(s) for s in p.campaign()]
        self.assertEqual(p.check_campaign(curves)['rows'],480)
        self.assertEqual(sum(r['warmup'] for rows in curves for r in rows),120)
        for width in range(6,21):
            first=[next(r['condition'] for r in rows if r['target_bits']==width) for rows in curves]
            self.assertEqual(first.count('target'),2); self.assertEqual(first.count('anchor'),2)
        self.assertEqual({(s['seed'],s['order']) for s in p.campaign()},
                         {(seed,order) for seed in p.SEEDS for order in ('ascending','descending')})

    def test_small_geometry_and_fixed_anchor(self):
        self.assertEqual([(s['height'],s['qbits']) for s in p.smoke()],[(2,16),(10,12)])
        self.assertTrue(all(s['height']==22 and s['qbits']==20 for s in p.campaign()))
        self.assertEqual([len(p.parse(output(fixture(s)),'',s)) for s in p.smoke()],[4,12])
        rows=fixture(p.campaign()[0])
        anchors=[r for r in rows if r['condition']=='anchor']
        self.assertEqual(len({r['stream_digest'] for r in anchors}),1)
        self.assertEqual(len({r['pair_buffer_address'] for r in rows}),1)

    def test_types_schema_duplicates_and_dimensions(self):
        s=p.smoke()[0]; good=fixture(s)
        for key,value in [('checksum',False),('maximum_label_bits',4),('q',1),('touched_label_bytes',31),
                          ('unique_endpoints',3),('cacheline_bytes',63),('validation','failed')]:
            rows=copy.deepcopy(good); rows[0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): p.parse(output(rows),'',s)
        with self.assertRaises(ValueError): p.parse(output(good[:-1]),'',s)
        with self.assertRaises(ValueError): p.parse(output(good),'unexpected\n',s)
        with self.assertRaises(ValueError): p.strict_json('{"x":1,"x":1}')
        with self.assertRaises(ValueError): p.strict_json('{"x":NaN}')

    def test_schedule_anchor_and_process_drift(self):
        s=p.campaign()[0]; good=fixture(s)
        for key,value,index in [('condition','anchor',0),('stream_digest',5,8),
                                ('pair_buffer_address',1<<31,8),('coverage_buffer_address',1<<28,8),('constructor_ns',99,8),
                                ('utc_start_ns',1,8)]:
            rows=copy.deepcopy(good); rows[index][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): p.parse(output(rows),'',s)
        rows=copy.deepcopy(good); rows[0]['warmup']=1
        with self.assertRaises(ValueError): p.parse(output(rows),'',s)

    def test_cross_order_stream_mismatch(self):
        curves=[fixture(s) for s in p.campaign()]
        # Change every repeated instance coherently inside one process; only
        # the cross-order join can reject it.
        for row in curves[1]: row['stream_digest']+=1
        with self.assertRaisesRegex(ValueError,'across size orders'): p.check_campaign(curves)
        with self.assertRaises(ValueError): p.check_campaign(curves[:3])

    def test_argument_bounds(self):
        good=p.campaign()[0]
        for key,value in [('height',23),('high',21),('qbits',21),('seed',True),('order','random'),('reps',4)]:
            bad=dict(good); bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): p.arguments(bad)
        self.assertEqual(p.arguments(good),['22','20','6','20','19000013','ascending','0','3'])

    def test_build_recipe_preserves_shared_actual_loop(self):
        recipe=run.build_recipe(Path('/tmp/mock-build'),'/mock-sdk')
        self.assertEqual(len(recipe),13)
        compiles=[command for _,command in recipe if '-c' in command]
        self.assertEqual(len(compiles),4)
        for command in compiles:
            self.assertEqual(command[:2],run.ARCH)
            self.assertIn('-UNDEBUG',command); self.assertIn('-fno-lto',command)
            self.assertFalse(any('KKT_ENABLE_' in flag or flag=='-DNDEBUG' for flag in command))
            self.assertIn(command[command.index('-c')+1],[str(HERE/'diagnostic.cpp'),str(HERE/'query_loop.cpp')])
        self.assertEqual(sum('-O3' in c for c in compiles),2)
        self.assertEqual(sum('-fsanitize=address,undefined' in c for c in compiles),2)

    def test_receipt_environment_and_resource_proof(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'child.json'
            for suffix in ('.stdout','.stderr'): path.with_suffix(suffix).write_text('')
            value=dict(environment_policy={'required_empty':dict.fromkeys(run.base.EMPTY_ENVIRONMENT)},
                       rss_limit_bytes=run.RSS,deadline_seconds=300,rss_samples=0,observations=[],
                       peak_sampled_group_rss_bytes=0,started_monotonic_ns=100,finished_monotonic_ns=200,
                       duration_s=1e-7,stdout_sha256=run.sha(path.with_suffix('.stdout')),
                       stderr_sha256=run.sha(path.with_suffix('.stderr')))
            with patch.object(run.candidate,'check_receipt',return_value=value): run.receipt(path,['mock'],{})
            for change in ({'environment_policy':{'required_empty':{}}},
                           {'environment_policy':{'required_empty':dict.fromkeys(run.base.EMPTY_ENVIRONMENT,'dirty')}},
                           {'rss_samples':1},{'peak_sampled_group_rss_bytes':1},{'error':'late'},
                           {'duration_s':1},{'deadline_seconds':True},{'rss_limit_bytes':run.RSS+1}):
                bad=copy.deepcopy(value); bad.update(change)
                with self.subTest(change=change),patch.object(run.candidate,'check_receipt',return_value=bad),self.assertRaises(RuntimeError):
                    run.receipt(path,['mock'],{})

    def test_campaign_intervals_reject_overlap_outside_and_late(self):
        info=dict(started_monotonic_ns=10**9,finished_monotonic_ns=4*10**9,duration_s=3)
        receipts=[dict(started_monotonic_ns=10**9,finished_monotonic_ns=2*10**9,deadline_seconds=300),
                  dict(started_monotonic_ns=2*10**9,finished_monotonic_ns=3*10**9,deadline_seconds=300)]
        run.validate_intervals(info,receipts)
        for start,finish in ((10**9,3*10**9),(2*10**9,5*10**9),(0,3*10**9)):
            bad=copy.deepcopy(receipts); bad[1].update(started_monotonic_ns=start,finished_monotonic_ns=finish)
            with self.assertRaises(RuntimeError): run.validate_intervals(info,bad)
        late=dict(info,finished_monotonic_ns=1802*10**9,duration_s=1801)
        with self.assertRaises(RuntimeError): run.validate_intervals(late,receipts)

    def test_producer_retains_failed_late_finalization(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(run.time,'monotonic_ns',side_effect=[0,1801*10**9,1801*10**9]):
                c=run.Campaign(Path(folder)/'attempt','mock',{}, {})
                with self.assertRaises(RuntimeError): c.finish('record.json',lambda:None)
            saved=json.loads((Path(folder)/'attempt/record.json').read_text())
            self.assertEqual(saved['validation'],'failed'); self.assertIn('error',saved)


if __name__=='__main__': unittest.main()
