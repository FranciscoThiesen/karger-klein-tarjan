"""Pure source-prepared matrix/parser/lifecycle tests. No native launches."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('larger_test_contract',HERE/'contract.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
spec=importlib.util.spec_from_file_location('larger_test_run',HERE/'run.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)


def rows(item):
    case=item['case'];m=case['n']*(16 if case['family']=='gnm_random' else 32)
    return [dict(case,m=m,input_fingerprint=7,topology_fingerprint=9,work={'sample':4}) for _ in range(4)]


def good_receipt():
    return dict(validation='pass',command=['solver'],cwd='/root',exit_code=0,group_empty=True,
        native_process_may_still_be_running=False,pgid=42,started_monotonic_ns=100,
        exit_monotonic_ns=1000000100,finished_monotonic_ns=2000000100,
        deadline_seconds=600,rss_limit_bytes=c.RSS,duration_s=2.0,
        environment_policy=dict(removed={'CPATH':None,'LIBRARY_PATH':None},required_empty={k:None for k in c.EMPTY_ENVIRONMENT}),
        cleanup=dict(native_exit_known=True,group_exit_known=True,native_process_may_still_be_running=False,
            returncode=0,process_group=42,group_verification=dict(validation='pass',members=[])),
        observations=[dict(validation='pass',rss_kib=1024)],rss_samples=1,peak_sampled_group_rss_bytes=1024**2)


class MatrixTests(unittest.TestCase):
    def test_complete_schedule_and_two_orders(self):
        matrix=c.schedule();self.assertEqual(len(matrix),54)
        work=matrix[:18];plain=matrix[18:]
        self.assertTrue(all(i['kind']=='work' for i in work))
        self.assertEqual([i['case']['n'] for i in work],[2**21]*6+[2**20]*6+[2**22]*6)
        self.assertEqual(len({c.identity(i['case']) for i in work}),18)
        self.assertEqual(len({(c.identity(i['case']),i['order']) for i in plain}),36)
        for seed in c.SEEDS:
            for order in ('ascending','descending'):
                cases=[i for i in plain if i['case']['graph_seed']==seed and i['order']==order]
                self.assertEqual(len(cases),9)
                self.assertEqual([i['case']['n'] for i in cases],
                    [n for n in (c.SIZES if order=='ascending' else tuple(reversed(c.SIZES))) for _ in c.FAMILIES])
        d=c.declaration();self.assertEqual((d['children'],d['rows'],d['plain_children']), (54,216,36))

    def test_incomplete_duplicate_reordered_and_typed_matrix(self):
        values=[dict(index=i,**item) for i,item in enumerate(c.schedule())]
        c.validate_schedule(values)
        for mutate in (lambda x:x.pop(),lambda x:x.__setitem__(1,copy.deepcopy(x[0])),
                       lambda x:x.reverse(),lambda x:x[0].update(index=False),
                       lambda x:x[18].update(order='descending')):
            changed=copy.deepcopy(values);mutate(changed)
            with self.assertRaises(RuntimeError):c.validate_schedule(changed)

    def test_identity_rejects_types_domains_and_sampler(self):
        item=c.schedule()[0]['case'];self.assertEqual(c.identity(item),(c.FAMILIES[0],2**21,c.SEEDS[0],3001))
        for key,value in [('n',True),('n',2**23),('graph_seed',19000019),('sampling_seed',3002),('family','new')]:
            changed=dict(item);changed[key]=value
            with self.assertRaises(RuntimeError):c.identity(changed)

    def test_all_density_and_n_axes(self):
        for item in c.schedule():
            value=c.fixture(rows(item),item);n=item['case']['n']
            self.assertEqual(value[0],n*(16 if item['case']['family']=='gnm_random' else 32))
            self.assertEqual(n+value[0],n*(17 if item['case']['family']=='gnm_random' else 33))

    def test_fixture_ledger_and_bridge(self):
        item=c.schedule()[6];data=rows(item)
        self.assertEqual(c.fixture(data,item,(32*2**20,7,9),{'sample':4}),(32*2**20,7,9))
        for mutate in (lambda x:x.pop(),lambda x:x[1].update(m=7),lambda x:x[2].update(input_fingerprint=True),
                       lambda x:x[3].update(topology_fingerprint=10),lambda x:x[0].update(graph_seed=c.SEEDS[1])):
            changed=copy.deepcopy(data);mutate(changed)
            with self.assertRaises(RuntimeError):c.fixture(changed,item)
        with self.assertRaises(RuntimeError):c.fixture(data,item,(32*2**20,8,9))
        with self.assertRaises(RuntimeError):c.fixture(data,item,bridge_work={'sample':4.0})
        with self.assertRaises(RuntimeError):c.fixture(data,dict(item,kind='reference'),bridge_work={'sample':4})


class ReceiptTests(unittest.TestCase):
    def test_actual_limits_and_success(self):
        value=good_receipt();self.assertIs(c.receipt(value,['solver'],'/root',600,c.RSS),value)
        value['observations']=[];value['rss_samples']=value['peak_sampled_group_rss_bytes']=0
        c.receipt(value,['solver'],'/root',600,c.RSS) # Very short commands need no invented sample.

    def test_receipt_rejects_exit_cleanup_and_resource_drift(self):
        changes=[('exit_code',False),('group_empty',False),('native_process_may_still_be_running',True),
                 ('error','stored failure'),('cleanup_error','stored cleanup failure'),('deadline_seconds',601),
                 ('rss_limit_bytes',c.RSS+1),('duration_s',1.0),('rss_samples',0),
                 ('peak_sampled_group_rss_bytes',1),('exit_monotonic_ns',601000000101)]
        for key,value in changes:
            with self.subTest(key=key):
                x=good_receipt();x[key]=value
                with self.assertRaises(RuntimeError):c.receipt(x,['solver'],'/root',600,c.RSS)
        x=good_receipt();x['cleanup']['group_verification']['members']=[42]
        with self.assertRaises(RuntimeError):c.receipt(x,['solver'],'/root',600,c.RSS)
        x=good_receipt();x['observations']=[{'validation':'unavailable'}]*3;x['rss_samples']=3
        with self.assertRaises(RuntimeError):c.receipt(x,['solver'],'/root',600,c.RSS)

    def test_complete_clean_environment(self):
        for env in ({},{'CC':None},{**{k:None for k in c.EMPTY_ENVIRONMENT},'CC':'clang'},
                    {**{k:None for k in c.EMPTY_ENVIRONMENT},'UNEXPECTED':None}):
            x=good_receipt();x['environment_policy']['required_empty']=env
            with self.assertRaises(RuntimeError):c.receipt(x,['solver'],'/root',600,c.RSS)
        for removed in (None,{}, {'CPATH':None}, {'CPATH':None,'LIBRARY_PATH':None,'OTHER':None}):
            x=good_receipt()
            if removed is None:x['environment_policy'].pop('removed')
            else:x['environment_policy']['removed']=removed
            with self.assertRaises(RuntimeError):c.receipt(x,['solver'],'/root',600,c.RSS)
        x=good_receipt();x['environment_policy']['required_empty']['DYLD_FOO']=''
        c.receipt(x,['solver'],'/root',600,c.RSS)

    def test_order_and_budget(self):
        x=good_receipt();self.assertEqual(c.serial(x,99,3000000000),2000000100)
        with self.assertRaises(RuntimeError):c.serial(x,101,3000000000)
        with self.assertRaises(RuntimeError):c.serial(x,99,2000000099)
        self.assertEqual(c.remaining_timeout(0,0),600)
        self.assertEqual(c.remaining_timeout(0,14399000000000),1)
        with self.assertRaises(RuntimeError):c.remaining_timeout(0,14400000000000)

    def test_final_failure_retained(self):
        for finish,blocked in ((14400000000001,False),(1,True)):
            x={'validation':'pass'};self.assertFalse(c.final_status(x,0,finish,blocked));self.assertEqual(x['validation'],'failed')
        x={'validation':'failed','error':'original'}
        c.final_status(x,0,14400000000001,True)
        self.assertEqual(x['error'],'original');self.assertTrue(x['native_process_may_still_be_running'])


class DriverRecipeTests(unittest.TestCase):
    def test_exact_driver_edit(self):
        old=(HERE/'before/diagnostic.cpp').read_text();new=(HERE/'diagnostic.cpp').read_text()
        original='require(n>=1024 && n<=(1u<<20) && reps>=1 && reps<=12,"size/repetitions outside diagnostic bounds");'
        replacement='require((n==(1u<<20) || n==(1u<<21) || n==(1u<<22)) && reps==3,"size/repetitions outside larger-prefix bounds");'
        self.assertEqual(new.split('#endif\n',1)[1],old.replace(original,replacement))
        self.assertEqual(old.count(original),1)
        self.assertIn('defined(NDEBUG)',new.split('#endif\n',1)[0])

    def test_newmain_reuses_exact_eight_objects(self):
        import json
        pins=json.loads((HERE/'FROZEN_INPUTS.json').read_text());old=Path(pins['native_build']).parent
        objects={str(Path('prefix-'+kind)/(Path(src).stem+'.o')):'a'*64
            for kind in ('reference','work') for src in ('boruvka','kruskal','prim','lca','union_find','graph_utils','verifier_v2','kkt')}
        parent=dict(base_flags=['-std=c++17','-O3'],sdk='/SDK',variants={
            'prefix-'+kind:dict(objects={p:h for p,h in objects.items() if p.startswith('prefix-'+kind+'/')})
            for kind in ('reference','work')})
        values=list(r.recipes(parent,Path('/build')));self.assertEqual(len(values),2)
        for kind,selected,commands in values:
            self.assertEqual(len(selected),8);self.assertEqual(len(commands),4)
            self.assertTrue(all(str(p).startswith(str(old/('prefix-'+kind))) for p in selected))
            compile_command=commands[0][1]
            self.assertEqual('-DKKT_ENABLE_WORK_STATS' in compile_command,kind=='work')
            self.assertNotIn('-DNDEBUG',compile_command)
            self.assertTrue(all(str(p) in commands[1][1] for p in selected))
            self.assertIn('-Wl,-stack_size,0x20000000',commands[1][1])

    def test_absolute_artifact_paths(self):
        with self.assertRaises(RuntimeError):r.canonical('relative/build.json')
        with tempfile.TemporaryDirectory() as name:
            path=Path(name).resolve()/'build.json';self.assertEqual(r.canonical(path),path)


if __name__=='__main__':unittest.main()
