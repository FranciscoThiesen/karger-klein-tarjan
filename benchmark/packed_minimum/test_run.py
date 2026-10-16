#!/usr/bin/env python3
"""Schedule, provenance, exact-work and malformed-capture gates without native launches."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('packed_runner_tested',HERE/'run.py')
run=importlib.util.module_from_spec(spec);spec.loader.exec_module(run)


class PackedRunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()

    def test_fixed_schedules_order_and_full_seed_crossing(self):
        expected={'smoke':(3,3,1),'work':(24,3,1),'timing':(24,2,3),'phase':(24,2,3),
                  'control':(6,3,3),'full-work':(132,2,1),'full-timing':(132,2,3)}
        for mode,(cases,policies,reps) in expected.items():
            matrix,p,_,r=run.schedule(mode)
            self.assertEqual((len(matrix),len(p),r),(cases,policies,reps))
            self.assertEqual(len({json.dumps(c,sort_keys=True) for c in matrix}),cases)
        screen,p,_,_=run.schedule('timing')
        self.assertEqual({x['n'] for x in screen},{1024,16384,262144,1048576})
        self.assertEqual({x['sampling_seed'] for x in screen},{3001})
        for policy in p:
            self.assertEqual([sum(run.policy_order(p,i)[j]==policy for i in range(24)) for j in range(2)],[12,12])
        full,_,_,_=run.schedule('full-timing')
        for seed in run.GRAPH_SEEDS:
            for family in run.FAMILIES:
                for order in ('ascending','descending'):
                    sizes=[c['n'] for c in full if c['graph_seed']==seed and c['family']==family and c['size_order']==order]
                    self.assertEqual(sizes,sorted([2**i for i in range(10,21)],reverse=order=='descending'))
        _,p,_,_=run.schedule('control')
        for policy in p:
            self.assertEqual([sum(run.policy_order(p,i)[j]==policy for i in range(6)) for j in range(3)],[2,2,2])

    def test_packed_dispatch_only_kkt_object_and_control_sharing(self):
        for kind in run.KINDS:
            for source in run.base.SOURCES+['benchmark/scaling_investigation/diagnostic.cpp']:
                a,b=[run.defines(p,kind,source) for p in run.POLICIES]
                self.assertIn('-DKKT_EXPERIMENT_DEPTH_QUERIES',a)
                self.assertEqual(b,a+(['-DKKT_EXPERIMENT_PACKED_MINIMUM'] if source=='kkt/kkt.cpp' else []))
        variants={name:{'objects':{name+'/kkt.o':policy,name+'/verifier_v2.o':kind}}
                  for name,(policy,kind) in run.VARIANTS.items()}
        run.paired_objects(variants)
        for name in ('packed-phase','old_depth-work'):
            bad=copy.deepcopy(variants);bad[name]['objects'][name+'/verifier_v2.o']='unexpected'
            with self.assertRaisesRegex(RuntimeError,'object'):run.paired_objects(bad)

    def test_all65_exact_work_including_zero_and_bad_schema(self):
        a=dict.fromkeys(run.base.work_fields(),0);a.update(contraction_edges=12,contraction_calls=2)
        run.equal_work([a,a,a])
        for change in ('extra','omit','changed','empty-work'):
            b=dict(a)
            if change=='extra':b['unexpected']=0
            elif change=='omit':b.pop('current_depth')
            elif change=='changed':b['path_query_visits']+=1
            else:b=dict.fromkeys(b,0)
            with self.subTest(change=change),self.assertRaises(RuntimeError):run.equal_work([a,b])

    def receipt(self):
        return dict(command=['mock'],cwd=str(run.ROOT),validation='pass',exit_code=0,group_empty=True,
                    native_process_may_still_be_running=False,pgid=123,started_monotonic_ns=10,
                    exit_monotonic_ns=20,finished_monotonic_ns=30,deadline_seconds=1,rss_limit_bytes=4096,
                    observations=[{'validation':'pass','rss_kib':1}],
                    cleanup=dict(native_exit_known=True,group_exit_known=True,native_process_may_still_be_running=False,
                                 returncode=0,process_group=123,group_verification={'validation':'pass','members':[]}))

    def test_receipt_rejects_late_nonzero_unknown_and_memory_limit(self):
        path=self.root/'receipt.json';good=self.receipt();run.write(path,good)
        run.check_receipt(path,['mock'],{})
        for change in ('late','nonzero','unknown','rss','bool-pgid','unavailable'):
            bad=copy.deepcopy(good)
            if change=='late':bad.update(exit_monotonic_ns=1000000011,finished_monotonic_ns=1000000020)
            elif change=='nonzero':bad['exit_code']=1
            elif change=='unknown':bad['cleanup']['group_exit_known']=False
            elif change=='rss':bad['observations'][0]['rss_kib']=5
            elif change=='bool-pgid':bad['pgid']=True
            else:bad['observations']=[{'validation':'unavailable'}]*3
            run.write(path,bad)
            with self.subTest(change=change),self.assertRaises(RuntimeError):run.check_receipt(path,['mock'],{})

    def fixture_capture(self):
        out=self.root/'capture';out.mkdir();build_path=self.root/'build.json';build_path.write_text('{}')
        fields=run.base.work_fields();work=dict.fromkeys(fields,0)
        work.update(kkt_calls=2,kkt_vertices=1024,hash_insert_items=1023,contraction_calls=2,contraction_edges=100,
                    contraction_edge_visits=300,sampling_edge_visits=100,sampled_edges=12,filtered_edges=30,
                    verifier_forest_edges=4,fbt_input_vertices=4,verifier_queries=2,path_query_visits=5,path_binary_search_steps=6)
        cases,policies,_,_=run.schedule('smoke')
        build={'variants':{p+'-work':{'binary':'/mock/'+p} for p in policies}}
        declaration=run.declaration_for('smoke');run.write(out/'declaration.json',declaration)
        bound={str(p):run.sha(p) for p in (build_path,out/'declaration.json')}
        bound[str(run.base.GOOGLE_CAPTURE)]=run.base.GOOGLE_SHA
        expected={};captures=[]
        for index,case in enumerate(cases):
            expected[run.identity(case)]=(case['n']*(16 if case['family']=='gnm_random' else 32),index+1,index+10)
            for policy in run.policy_order(policies,index):
                label=f'{index:03d}-{policy}';raw=out/(label+'.stdout');err=out/(label+'.stderr');rp=out/(label+'.json')
                m,weighted,topology=expected[run.identity(case)]
                rows=[dict(schema='kkt_scaling_diagnostic_v1',**case,m=m,input_fingerprint=weighted,
                           topology_fingerprint=topology,repetition=i,warmup=i==0,wall_ns=100,cpu_ns=90,
                           utc_start_ns=10,utc_end_ns=110,phase_total_ns=0,peak_live_usable_bytes=0,returned_live_usable_bytes=0,
                           phases={name:dict.fromkeys(run.base.PHASE_FIELDS,0) for name in run.base.PHASES},
                           work=work,work_proxy=sum(work[k] for k,v in fields.items() if v),validation='pass') for i in range(2)]
                raw.write_text(''.join(json.dumps(row)+'\n' for row in rows));err.write_text('')
                receipt=self.receipt();receipt['command']=run.command_for(build,case,policy,'work',1)
                receipt.update(stdout_sha256=run.sha(raw),stderr_sha256=run.sha(err));run.write(rp,receipt)
                for p in (raw,err,rp):bound[str(p)]=run.sha(p)
                captures.append(dict(case=case,policy=policy,variant=policy+'-work',label=label,rows=2,stdout=str(raw),receipt=str(rp)))
        info=dict(schema='kkt_packed_capture_v1',validation='pass',native_process_may_still_be_running=False,
                  mode='smoke',build_record=str(build_path),build_record_sha256=run.sha(build_path),declaration=declaration,
                  captures=captures,bound_sha256=bound,duration_s=1,gates=[])
        path=out/'capture.json';run.write(path,info)
        return path,info,build,expected,build_path

    def test_complete_reload_and_self_consistent_metadata_mutations(self):
        path,info,build,expected,bp=self.fixture_capture()
        with mock.patch.object(run,'check_build',side_effect=lambda p:(build,{str(bp):run.sha(bp)})), \
             mock.patch.object(run.base,'historical_inputs',return_value=expected):
            self.assertEqual(len(run.load(path)[1]),18)
            for change in ('missing-raw','missing-declaration','wrong-order','relaxed-limit','typed-warmups','short-capture'):
                bad=copy.deepcopy(info);doc=copy.deepcopy(info['declaration'])
                if change=='missing-raw':bad['bound_sha256'].pop(bad['captures'][0]['stdout'])
                elif change=='missing-declaration':bad['bound_sha256'].pop(str(path.parent/'declaration.json'))
                elif change=='wrong-order':bad['captures'][0],bad['captures'][1]=bad['captures'][1],bad['captures'][0]
                elif change=='relaxed-limit':doc['child_limit_seconds']=301;bad['declaration']=doc
                elif change=='typed-warmups':doc['warmups']=True;bad['declaration']=doc
                else:bad['captures'].pop()
                run.write(path.parent/'declaration.json',doc)
                if str(path.parent/'declaration.json') in bad['bound_sha256']:
                    bad['bound_sha256'][str(path.parent/'declaration.json')]=run.sha(path.parent/'declaration.json')
                run.write(path,bad)
                with self.subTest(change=change),self.assertRaises(RuntimeError):run.load(path)

    def test_duplicate_json_keys_nonfinite_and_wrong_raw_row_types(self):
        for text in ('{"a":1,"a":2}','{"a":NaN}','{"a":Infinity}'):
            with self.assertRaises((RuntimeError,ValueError)):run.base.strict_json(text)
        path,info,build,expected,bp=self.fixture_capture();raw=Path(info['captures'][0]['stdout'])
        rows=[run.base.strict_json(line) for line in raw.read_text().splitlines()]
        for change in ('wrong-fingerprint','bool-size','extra-field','work-drift','missing-row'):
            bad=copy.deepcopy(rows)
            if change=='wrong-fingerprint':bad[0]['input_fingerprint']+=1
            elif change=='bool-size':bad[0]['n']=True
            elif change=='extra-field':bad[0]['unexpected']=1
            elif change=='work-drift':bad[1]['work']['path_query_visits']+=1
            else:bad.pop()
            case=info['captures'][0]['case']
            with self.subTest(change=change),self.assertRaises(RuntimeError):
                run.base.validate_rows(bad,case,'work',1,run.base.work_fields(),expected[run.identity(case)])

    def test_missing_correctness_gate_and_conflicting_provenance(self):
        path=self.root/'file';path.write_text('one');bound={};run.add(bound,path);path.write_text('two')
        with self.assertRaisesRegex(RuntimeError,'conflicting'):run.add(bound,path)
        with self.assertRaisesRegex(RuntimeError,'correctness gates'):run.prerequisites([],self.root/'build.json',{}, {},'timing')


if __name__=='__main__': unittest.main(verbosity=2)
