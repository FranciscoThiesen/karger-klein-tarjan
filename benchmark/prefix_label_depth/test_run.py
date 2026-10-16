#!/usr/bin/env python3
"""Prepared synthetic gates; install beside run.py in the new worktree before running."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prefix_runner_tested',HERE/'run.py')
run=importlib.util.module_from_spec(spec);spec.loader.exec_module(run)


class PrefixRunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()

    def work(self):
        a=dict.fromkeys(run.base.work_fields(),0)
        a.update(kkt_calls=2,kkt_vertices=1024,hash_insert_items=1023,contraction_calls=2,contraction_vertices=128,
                 contraction_edges=100,contraction_edge_visits=300,contraction_vertex_visits=300,
                 sampling_edge_visits=100,sampled_edges=12,filtered_edges=30,verifier_forest_edges=4,
                 fbt_input_vertices=4,verifier_queries=2,path_query_visits=5,path_binary_search_steps=6,lca_calls=1,lca_vertices=4,lca_euler_entries=7,
                 initialized_slots=200,lca_block_scan_visits=20)
        return a

    def test_screen_and_control_schedule_no_implicit_full_campaign(self):
        for mode,counts in {'smoke':(3,3,1),'work':(24,3,1),'timing':(24,2,3),'phase':(24,2,3),'control':(6,3,3)}.items():
            cases,policies,kind,reps=run.schedule(mode)
            self.assertEqual((len(cases),len(policies),reps),counts)
            self.assertEqual(len({run.identity(c) for c in cases}),len(cases))
        for mode in ('full-work','full-timing'):
            with self.assertRaises(ValueError):run.schedule(mode)
        cases,policies,_,_=run.schedule('timing')
        self.assertEqual({c['n'] for c in cases},{1024,16384,262144,1048576})
        self.assertEqual({c['graph_seed'] for c in cases},{19000013,19000043})
        self.assertEqual({c['sampling_seed'] for c in cases},{3001})
        for policy in policies:
            self.assertEqual([sum(run.policy_order(policies,i)[position]==policy for i in range(24)) for position in range(2)],[12,12])

    def test_exact63_and_three_two_vertex_deltas_and_old_control(self):
        a=self.work();vertices=a['lca_vertices']
        b=dict(a)
        for field in run.contract.CHANGED_FIELDS:b[field]+=run.contract.expected_delta(field,a)
        self.assertEqual(run.equal_work({'old_parent':a,'reference':a,'prefix':b}),vertices)
        for change in ('negative','too-large','one-charge-only','other-field','old-drift','missing-policy','extra-field'):
            values={'old_parent':dict(a),'reference':dict(a),'prefix':dict(b)}
            if change=='negative':values['prefix']['initialized_slots']=a['initialized_slots']-1
            elif change=='too-large':values['prefix']['lca_block_scan_visits']+=1
            elif change=='one-charge-only':values['prefix']['lca_block_scan_visits']=a['lca_block_scan_visits']
            elif change=='other-field':values['prefix']['edge_materializations']+=1
            elif change=='old-drift':values['old_parent']['contraction_vertices']+=1
            elif change=='missing-policy':values.pop('old_parent')
            else:values['prefix']['new_counter']=0
            with self.subTest(change=change),self.assertRaises(RuntimeError):run.equal_work(values)

    def test_macros_pivot_only_verifier_and_parent_policy_is_preserved(self):
        for parent in ('composed',):
            with mock.patch.object(run,'PARENT_POLICY',parent):
                for policy in ('reference','prefix','old_parent'):
                    for kind in run.KINDS:
                        for source in run.base.SOURCES:
                            flags=run.defines(policy,kind,source)
                            self.assertIn('-DKKT_EXPERIMENT_DEPTH_QUERIES',flags)
                            self.assertEqual('-DKKT_EXPERIMENT_PACKED_MINIMUM' in flags,source=='kkt/kkt.cpp')
                            self.assertEqual('-DKKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP' in flags,
                                             source=='kkt/kkt.cpp' and parent=='composed')
                            self.assertEqual('-DKKT_EXPERIMENT_PREFIX_LABEL_DEPTH' in flags,
                                             source=='verifier/verifier_v2.cpp' and policy=='prefix')
        variants={name:{'objects':{name+'/kkt.o':kind,name+'/verifier_v2.o':policy}}
                  for name,(policy,kind) in run.VARIANTS.items()}
        run.paired_objects(variants)
        bad=copy.deepcopy(variants);bad['prefix-work']['objects']['prefix-work/kkt.o']='wrong'
        with self.assertRaises(RuntimeError):run.paired_objects(bad)

    def test_unresolved_parent_is_rejected_before_native_or_git_execution(self):
        with mock.patch.object(run,'REVISION','UNRESOLVED_ACCEPTED_PACKED_COMMIT'),mock.patch.object(run.base,'bounded_output') as command:
            with self.assertRaisesRegex(RuntimeError,'unresolved'):run.require_bound_parent(check_head=True)
            command.assert_not_called()
        with mock.patch.object(run,'REVISION','a'*40),mock.patch.object(run,'PARENT_POLICY','UNRESOLVED'),mock.patch.object(run.base,'bounded_output') as command:
            with self.assertRaisesRegex(RuntimeError,'unresolved accepted parent policy'):run.require_bound_parent(check_head=True)
            command.assert_not_called()
        with mock.patch.object(run,'REVISION','a'*40),mock.patch.object(run,'PARENT_POLICY','composed'),mock.patch.object(run,'ROOT',run.EXPECTED_ROOT), \
             mock.patch.object(run.base,'bounded_output',return_value='b'*40+'\n') as command:
            with self.assertRaisesRegex(RuntimeError,'HEAD differs'):run.require_bound_parent(check_head=True)
            run.require_bound_parent(check_head=False)  # Reload remains valid after committing the completed experiment.
            self.assertEqual(command.call_count,1)

    def test_added_header_is_not_read_from_parent_and_unrelated_drift_rejects(self):
        native=self.root/'native';native.mkdir()
        old_header='verifier/experimental_depth_queries.hpp'
        sources=list(run.base.SOURCES)+[old_header]
        for name in sources:
            path=native/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('parent '+name+'\n')
        (native/'verifier/verifier_v2.cpp').write_text('modified verifier\n')
        added=native/'verifier/experimental_prefix_label_depth.hpp';added.write_text('new private helper\n')
        calls=[]
        def git(command):
            calls.append(command)
            if command[1]=='ls-tree':return ''
            self.assertEqual(command[:2],['/usr/bin/git','show'])
            name=command[2].split(':',1)[1]
            self.assertNotIn(name,run.ADDED)
            return 'parent '+name+'\n'
        with mock.patch.object(run,'ROOT',native),mock.patch.object(run,'EXPECTED_ROOT',native), \
             mock.patch.object(run,'REVISION','a'*40),mock.patch.object(run,'PARENT_POLICY','composed'), \
             mock.patch.object(run.base,'bounded_output',side_effect=git):
            result=run.snapshot(self.root/'snapshot')
            self.assertEqual(result['added_paths'],sorted(run.ADDED))
            self.assertEqual(result['changed_paths'],sorted(run.CHANGED))
            self.assertEqual(len(result['source_sha256']),len(sources))
            self.assertFalse((self.root/'snapshot/parent-source'/str(added.relative_to(native))).exists())
            (native/'kkt/kkt.cpp').write_text('unexpected change\n')
            with self.assertRaisesRegex(RuntimeError,'unexpected production delta'):
                run.snapshot(self.root/'drift')
            with mock.patch.object(run.base,'bounded_output',return_value='verifier/experimental_prefix_label_depth.hpp\n'):
                with self.assertRaisesRegex(RuntimeError,'already exists in parent'):
                    run.snapshot(self.root/'not-new')

    def receipt(self,command):
        return dict(command=command,cwd=str(run.ROOT),validation='pass',exit_code=0,group_empty=True,
                    native_process_may_still_be_running=False,pgid=123,started_monotonic_ns=10,
                    exit_monotonic_ns=20,finished_monotonic_ns=30,deadline_seconds=1,rss_limit_bytes=4096,observations=[],
                    cleanup=dict(native_exit_known=True,group_exit_known=True,native_process_may_still_be_running=False,
                                 returncode=0,process_group=123,group_verification=dict(validation='pass',members=[])))

    def fixture_capture(self,positive=True):
        out=self.root/'capture';out.mkdir();bp=self.root/'build.json';bp.write_text('{}')
        cases,policies,_,_=run.schedule('smoke');build={'variants':{p+'-work':{'binary':'/mock/'+p} for p in policies}}
        declaration=run.declaration_for('smoke');run.write(out/'declaration.json',declaration)
        bound={str(p):run.sha(p) for p in (bp,out/'declaration.json')};bound[str(run.base.GOOGLE_CAPTURE)]=run.base.GOOGLE_SHA
        captures=[];expected={};deltas=[]
        for index,case in enumerate(cases):
            expected[run.identity(case)]=(case['n']*(16 if case['family']=='gnm_random' else 32),index+1,index+10)
            vertices=4 if positive else 0;deltas.append(vertices)
            for policy in run.policy_order(policies,index):
                label=f'{index:03d}-{policy}';raw=out/(label+'.stdout');err=out/(label+'.stderr');rp=out/(label+'.json')
                work=self.work()
                if not positive:work['lca_vertices']=work['lca_euler_entries']=0
                if policy=='prefix':
                    for field in run.contract.CHANGED_FIELDS:work[field]+=run.contract.expected_delta(field,work)
                m,w,t=expected[run.identity(case)];fields=run.base.work_fields()
                rows=[dict(schema='kkt_scaling_diagnostic_v1',**case,m=m,input_fingerprint=w,topology_fingerprint=t,
                    repetition=i,warmup=i==0,wall_ns=100,cpu_ns=90,utc_start_ns=10,utc_end_ns=110,phase_total_ns=0,
                    peak_live_usable_bytes=0,returned_live_usable_bytes=0,phases={p:dict.fromkeys(run.base.PHASE_FIELDS,0) for p in run.base.PHASES},
                    work=work,work_proxy=sum(work[k] for k,v in fields.items() if v),validation='pass') for i in range(2)]
                raw.write_text(''.join(json.dumps(row)+'\n' for row in rows));err.write_text('')
                receipt=self.receipt(run.command_for(build,case,policy,'work',1))
                tick=100*(len(captures)+1)
                receipt.update(started_monotonic_ns=tick,exit_monotonic_ns=tick+10,finished_monotonic_ns=tick+20)
                receipt.update(stdout_sha256=run.sha(raw),stderr_sha256=run.sha(err));run.write(rp,receipt)
                for p in (raw,err,rp):bound[str(p)]=run.sha(p)
                captures.append(dict(case=case,policy=policy,variant=policy+'-work',label=label,rows=2,stdout=str(raw),receipt=str(rp)))
        info=dict(schema='kkt_prefix_capture_v1',validation='pass',native_process_may_still_be_running=False,mode='smoke',
                  build_record=str(bp),build_record_sha256=run.sha(bp),declaration=declaration,captures=captures,gates=[],
                  bound_sha256=bound,duration_s=1e-6,started_monotonic_ns=0,finished_monotonic_ns=1000,prefix_vertex_witnesses=deltas)
        path=out/'capture.json';run.write(path,info);return path,info,build,expected,bp

    def test_complete_raw_reload_and_wrong_dispatch_or_counter_metadata_rejected(self):
        path,info,build,expected,bp=self.fixture_capture()
        with mock.patch.object(run,'check_build',side_effect=lambda p:(build,{str(bp):run.sha(bp)})), \
             mock.patch.object(run.base,'historical_inputs',return_value=expected):
            self.assertEqual(len(run.load(path)[1]),18)
            for change in ('delta-metadata','missing-proof','wrong-order','wrong-limit','pass-with-error','wrong-duration'):
                bad=copy.deepcopy(info);doc=copy.deepcopy(info['declaration'])
                if change=='delta-metadata':bad['prefix_vertex_witnesses'][0]+=1
                elif change=='missing-proof':bad['bound_sha256'].pop(bad['captures'][0]['stdout'])
                elif change=='wrong-order':bad['captures'][0],bad['captures'][1]=bad['captures'][1],bad['captures'][0]
                elif change=='pass-with-error':bad['error']='retained failure cannot pass'
                elif change=='wrong-duration':bad['duration_s']=1
                else:doc['child_limit_seconds']=301;bad['declaration']=doc
                run.write(path.parent/'declaration.json',doc);bad['bound_sha256'][str(path.parent/'declaration.json')]=run.sha(path.parent/'declaration.json')
                run.write(path,bad)
                with self.subTest(change=change),self.assertRaises(RuntimeError):run.load(path)

    def test_receipts_must_be_serial_and_inside_campaign_even_with_updated_hashes(self):
        path,info,build,expected,bp=self.fixture_capture()
        with mock.patch.object(run,'check_build',side_effect=lambda p:(build,{str(bp):run.sha(bp)})), \
             mock.patch.object(run.base,'historical_inputs',return_value=expected):
            for mode in ('overlap','before-campaign','after-campaign'):
                bad=copy.deepcopy(info)
                index=1 if mode=='overlap' else 0 if mode=='before-campaign' else -1
                receipt_path=Path(bad['captures'][index]['receipt']);original=receipt_path.read_bytes()
                receipt=json.loads(original)
                if mode=='overlap':receipt.update(started_monotonic_ns=110,exit_monotonic_ns=130,finished_monotonic_ns=140)
                elif mode=='before-campaign':bad.update(started_monotonic_ns=110,duration_s=(1000-110)/1e9)
                else:receipt.update(started_monotonic_ns=995,exit_monotonic_ns=1005,finished_monotonic_ns=1010)
                run.write(receipt_path,receipt);bad['bound_sha256'][str(receipt_path)]=run.sha(receipt_path);run.write(path,bad)
                with self.subTest(mode=mode),self.assertRaisesRegex(RuntimeError,'out-of-order/outside-campaign'):
                    run.load(path)
                receipt_path.write_bytes(original)

    def test_codegen_gate_cannot_omit_review_or_validator_source(self):
        source=self.root/'correctness.py';source.write_text('# synthetic; never imported\n')
        review=self.root/'review.json';review.write_text('{}')
        gate=dict(bound_sha256={},dispatch_review=dict(record=str(review),sha256=run.sha(review)))
        with mock.patch.object(run,'HERE',self.root):
            with self.assertRaisesRegex(RuntimeError,'validator source not bound'):
                run.validate_codegen_prerequisite(gate,self.root/'build.json',{}, {})
            gate['bound_sha256'][str(source)]=run.sha(source)
            with self.assertRaisesRegex(RuntimeError,'path/hash omitted'):
                run.validate_codegen_prerequisite(gate,self.root/'build.json',{}, {})

    def test_error_bearing_correctness_prerequisite_cannot_pass(self):
        gate=self.root/'gate.json';run.write(gate,dict(validation='pass',error='incomplete earlier attempt'))
        with self.assertRaisesRegex(RuntimeError,'failed correctness prerequisite'):
            run.prerequisites([gate],self.root/'build.json',{}, {},'timing')

    def test_zero_delta_entire_smoke_matrix_rejects_wrong_dispatch(self):
        path,info,build,expected,bp=self.fixture_capture(positive=False)
        with mock.patch.object(run,'check_build',side_effect=lambda p:(build,{str(bp):run.sha(bp)})), \
             mock.patch.object(run.base,'historical_inputs',return_value=expected):
            with self.assertRaisesRegex(RuntimeError,'positive prefix'):run.load(path)


if __name__=='__main__':unittest.main(verbosity=2)
