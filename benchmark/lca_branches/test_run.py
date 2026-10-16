"""Pure mock gates; prepared but unexecuted during the Google campaign."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('branch_runner_under_test',HERE/'run.py')
run=importlib.util.module_from_spec(spec);spec.loader.exec_module(run)
import parser
from test_parser import fixture,encode


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text()),sha(path)
def add(bound,path,digest=None):
    key=str(path);value=digest or sha(path)
    if key in bound and bound[key]!=value:raise RuntimeError('conflicting hash')
    bound[key]=value
def recheck(bound):
    for path,digest in bound.items():
        if sha(path)!=digest:raise RuntimeError('hash drift')
def exact(a,b):return json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
def identity(case):return tuple(case[k] for k in ('family','n','graph_seed','sampling_seed'))


class RunnerTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.out=Path(temporary.name).resolve()
        self.parent=SimpleNamespace(sha=sha,read=read,add=add,exact=exact,identity=identity)
        self.base=SimpleNamespace(uint=lambda x:type(x) is int and 0<=x<2**64,
            EMPTY_ENVIRONMENT=('CXX','CXXFLAGS'),recheck=recheck,_launch_blocked=False,
            sampler=lambda:SimpleNamespace(poisoned=False))
        self.context=dict(parent=self.parent,base=self.base,bound={},parser=parser,expected={})
        self.context['diagnostic_build']={'variants':{profile+'-'+label:{'binary':'/mock/'+profile+'-'+label}
            for profile in run.PROFILES for label in ('off','on','focused-assertions','focused-ndebug')}}

    def receipt(self,command,start=110,exit_code=0):
        value=dict(command=command,cwd=str(run.ROOT),validation='pass' if not exit_code else 'failed',
            exit_code=exit_code,group_empty=True,native_process_may_still_be_running=False,pgid=123,
            started_monotonic_ns=start,exit_monotonic_ns=start+10,finished_monotonic_ns=start+20,
            duration_s=20/1e9,deadline_seconds=300,rss_limit_bytes=run.RSS,observations=[],rss_samples=0,
            peak_sampled_group_rss_bytes=0,environment_policy=dict(removed=dict(CPATH=None,LIBRARY_PATH=None),
                required_empty=dict(CXX=None,CXXFLAGS='')),
            cleanup=dict(native_exit_known=True,group_exit_known=True,native_process_may_still_be_running=False,
                returncode=exit_code,process_group=123,group_verification=dict(validation='pass',members=[])))
        if exit_code:value['error']="RuntimeError('nonzero native exit')"
        return value

    def save_receipt(self,path,value,stdout='',stderr=''):
        path.parent.mkdir(parents=True,exist_ok=True)
        for suffix,text in (('.stdout',stdout),('.stderr',stderr)):path.with_suffix(suffix).write_text(text)
        value['stdout_sha256']=sha(path.with_suffix('.stdout'));value['stderr_sha256']=sha(path.with_suffix('.stderr'))
        path.write_text(json.dumps(value));return value

    def raw_fixture(self,case,on):
        rows,expected=fixture(on)
        for row in rows[:2]+expected:
            row.update(case);row['m']=case['n']*(16 if case['family']=='gnm_random' else 32)
        rows[2].update(case)
        self.context['expected'][identity(case)]=expected
        return rows

    def test_fixed_schedules_and_negative_argv(self):
        self.assertEqual(len(run.cases()),24);self.assertEqual(len(run.cases(True)),6)
        self.assertEqual(len({identity(c) for c in run.cases()}),24)
        self.assertEqual([c['n'] for c in run.cases()[::3]],[1024,16384,262144,1048576,1048576,262144,16384,1024])
        steps=run.correctness_plan(self.context)
        self.assertEqual(len(steps),40)
        self.assertEqual({kind:sum(s['kind']==kind for s in steps) for kind in ('focused','wrapper','negative')},
                         {'focused':4,'wrapper':24,'negative':12})
        for s in steps:
            if s['kind']=='negative' and s['label'].endswith('family'):
                self.assertEqual(s['command'][3],'unsupported');self.assertEqual(s['expected_exit'],1)
        self.assertEqual(len(run.capture_plan(self.context)),24)
        self.assertFalse(run.declaration()['timing_usable'])

    def test_recipe_native_reuse_sanitized_full_rebuild_and_macro_scope(self):
        sources=('boruvka/boruvka.cpp','kruskal/kruskal.cpp','prim/prim.cpp','lca/lca.cpp',
                 'union_find/union_find.cpp','graph_utils/graph_utils.cpp','verifier/verifier_v2.cpp','kkt/kkt.cpp')
        self.base.SOURCES=sources
        self.parent.defines=lambda p,k,s:['-DKKT_ENABLE_WORK_STATS','-DKKT_EXPERIMENT_DEPTH_QUERIES']+(
            ['-DKKT_EXPERIMENT_PACKED_MINIMUM'] if s=='kkt/kkt.cpp' else [])
        self.context.update(build_path=self.out/'accepted/build.json',build={'sdk':'/SDK',
                            'base_flags':['-std=c++17','-O3','-I'+str(run.ROOT)]})
        steps,variants=run.recipe(self.context,self.out/'build')
        compilations=[s for s in steps if s['label'].startswith('compile-')]
        self.assertEqual(sum(s['profile']=='native' for s in compilations),4)
        self.assertEqual(sum(s['profile']=='sanitizer' for s in compilations),12)
        self.assertEqual(sum(run.OBSERVER in s['command'] for s in compilations),2)
        for s in compilations:
            self.assertEqual(run.OBSERVER in s['command'],s['label']=='compile-verifier-on')
            self.assertEqual('-DNDEBUG' in s['command'],s['label']=='compile-focused-ndebug')
        self.assertEqual(variants['native-on']['kkt'],variants['native-off']['kkt'])
        self.assertTrue(variants['native-on']['kkt'].endswith('/accepted/packed-work/kkt.o'))
        self.assertNotEqual(variants['native-on']['verifier'],variants['native-off']['verifier'])
        self.assertEqual(variants['native-on']['wrapper'],variants['native-off']['wrapper'])
        self.assertEqual(set(variants['native-on']['objects'])^set(variants['native-off']['objects']),
                         {variants['native-on']['verifier'],variants['native-off']['verifier']})

    def test_positive_and_expected_negative_owned_receipts(self):
        command=run.ARCH+['/mock/program']
        for code in (0,1,2):
            path=self.out/(str(code)+'.json');self.save_receipt(path,self.receipt(command,exit_code=code))
            bound={};run.check_receipt(self.context,path,command,bound,expected_exit=code);recheck(bound)
            self.assertEqual(read(path)[0]['validation'],'pass' if code==0 else 'failed')
        changes=(lambda r:r.update(error='timeout'),lambda r:r.update(exit_code=9),
                 lambda r:r.update(native_process_may_still_be_running=True),
                 lambda r:r['cleanup'].update(group_exit_known=False),
                 lambda r:r['cleanup']['group_verification'].update(members=[123]),
                 lambda r:r.update(duration_s=0),lambda r:r.update(rss_samples=1),
                 lambda r:r.update(peak_sampled_group_rss_bytes=1),
                 lambda r:r['environment_policy'].update(required_empty={}),
                 lambda r:r['environment_policy']['required_empty'].update(CXX='bad'),
                 lambda r:r.update(observations=[{'validation':'unavailable'}]*3,rss_samples=3),
                 lambda r:r.update(deadline_seconds=301))
        for index,change in enumerate(changes):
            value=self.receipt(command,exit_code=2);change(value);path=self.out/(f'bad-{index}.json')
            self.save_receipt(path,value)
            with self.subTest(index=index),self.assertRaises(RuntimeError):
                run.check_receipt(self.context,path,command,{},expected_exit=2)

    def test_campaign_rejects_overlap_outside_order_and_unbound_logs(self):
        steps=[run.execution_step('native','a',['a']),run.execution_step('native','b',['b'])]
        commands=[]
        for index,step in enumerate(steps):
            path=self.out/'native'/(step['label']+'.json');self.save_receipt(path,self.receipt(step['command'],110+40*index))
            commands.append(dict(profile='native',label=step['label'],command=step['command'],expected_exit=0,
                max_seconds=300,rss_bytes=run.RSS,receipt=str(path),sanitizer_environment=dict.fromkeys(run.SAN_ENV)))
        info=dict(started_monotonic_ns=100,finished_monotonic_ns=200,commands=commands)
        run.validate_campaign(self.context,info,self.out,3600,steps);recheck(self.context['bound'])
        for start in (120,90,201):
            self.context['bound']={};path=Path(commands[1]['receipt'])
            self.save_receipt(path,self.receipt(['b'],start))
            with self.subTest(start=start),self.assertRaises(RuntimeError):run.validate_campaign(self.context,info,self.out,3600,steps)
        self.context['bound']={};self.save_receipt(Path(commands[1]['receipt']),self.receipt(['b'],150))
        bad=copy.deepcopy(info);bad['commands'].reverse()
        with self.assertRaises(RuntimeError):run.validate_campaign(self.context,bad,self.out,3600,steps)
        self.context['bound']={};run.validate_campaign(self.context,info,self.out,3600,steps)
        Path(commands[0]['receipt']).with_suffix('.stdout').write_text('changed')
        with self.assertRaises(RuntimeError):recheck(self.context['bound'])

    def test_expected_negative_continues_only_for_exact_owned_nonzero(self):
        command=['mock'];folder=self.out/'native';label='negative'
        def child(argv,directory,label,timeout,rss_cap):
            self.save_receipt(Path(directory)/(label+'.json'),self.receipt(argv,exit_code=2))
            raise RuntimeError('nonzero native exit')
        self.base.run_owned=child
        with mock.patch.dict(os.environ,{},clear=True),mock.patch.object(run.time,'monotonic_ns',return_value=100):
            campaign=run.Campaign(self.context,self.out,3600)
        with mock.patch.dict(os.environ,{},clear=True),mock.patch.object(run.time,'monotonic_ns',side_effect=[100,150]):
            campaign.child('native',label,command,expected_exit=2)
        self.assertEqual(len(campaign.commands),1)
        self.base.run_owned=mock.Mock(side_effect=RuntimeError('native deadline'))
        with mock.patch.dict(os.environ,{},clear=True),mock.patch.object(run.time,'monotonic_ns',return_value=150),self.assertRaisesRegex(RuntimeError,'native deadline'):
            campaign.child('native','bad',command,expected_exit=2)
        self.base._launch_blocked=True;self.base.run_owned=child
        with mock.patch.dict(os.environ,{},clear=True),mock.patch.object(run.time,'monotonic_ns',return_value=150),self.assertRaisesRegex(RuntimeError,'unsafe continuation'):
            campaign.child('native','poison',command,expected_exit=2)

    def test_correctness_reparse_and_dispatch_witness(self):
        steps=run.correctness_plan(self.context);outputs={}
        focused='PASS lca_branch_focused trees=300 empty_query_cases=2 pairs_per_policy=740040 policies=3 negatives=42 levels_mask=511 same=740038 adjacent=1 middle=1 partial_tail=1\n'
        for step in steps:
            (self.out/step['profile']).mkdir(exist_ok=True)
            if step['kind']=='focused':value=(focused,'')
            elif step['kind']=='negative':value=('',step['expected_stderr'])
            else:value=(encode(self.raw_fixture(step['case'],step['policy']=='on')),'')
            outputs[(step['profile'],step['label'])]=value
        result=run.validate_executions(self.context,steps,self.out,create=True,outputs=outputs)
        self.assertEqual(result['positive_wrapper_executions'],24);self.assertTrue(result['original_work65_exact'])
        self.assertEqual(run.validate_executions(self.context,steps,self.out,outputs=outputs),result)
        bad=copy.deepcopy(outputs);bad[('native','focused-assertions')]=(focused.replace('740038','740037'),'')
        with self.assertRaises(ValueError):run.validate_executions(self.context,steps,self.out,outputs=bad)
        # All schemas, original counters, and on/off sanitizer joins remain valid;
        # only the full-solver dispatch witness is deliberately removed.
        no_middle=self.out/'no-middle';no_middle.mkdir()
        for step in steps:
            (no_middle/step['profile']).mkdir(exist_ok=True)
            if step['kind']=='wrapper' and step['policy']=='on':
                rows=self.raw_fixture(step['case'],True);b=rows[2]['buckets'][1]
                b.update(queries=[4,2,0],query_weighted_vertices=[12,6,0],query_weighted_euler_entries=[20,10,0],
                         query_weighted_sparse_cells=[60,30,0],middle_levels=[0]*32)
                bad[(step['profile'],step['label'])]=(encode(rows),'')
        bad[('native','focused-assertions')]=(focused,'')
        with self.assertRaisesRegex(RuntimeError,'all three query paths'):
            run.validate_executions(self.context,steps,no_middle,create=True,outputs=bad)

    def test_count_matrix_retains_both_calls_sidecar_and_exact_archive_join(self):
        steps=run.capture_plan(self.context)
        for step in steps:
            rows=self.raw_fixture(step['case'],True);folder=self.out/step['profile'];folder.mkdir(exist_ok=True)
            prefix=folder/step['label'];prefix.with_suffix('.stdout').write_text(encode(rows));prefix.with_suffix('.stderr').write_text('')
        captures,sidecars=run.validate_capture_rows(self.context,steps,self.out,create=True)
        self.assertEqual(len(captures),24);self.assertEqual(len(sidecars),24)
        self.assertTrue(all(c['summary']['solver_calls']==2 and not c['summary']['timing_usable'] for c in captures))
        self.assertEqual(run.validate_capture_rows(self.context,steps,self.out),(captures,sidecars))
        sidecar=Path(captures[0]['sidecar']);sidecar.write_text(sidecar.read_text().replace('"observed"','"pass"'))
        with self.assertRaisesRegex(RuntimeError,'exact third stdout line'):run.validate_capture_rows(self.context,steps,self.out)

    def test_record_identity_does_not_accept_same_source_other_build_or_error(self):
        path=self.out/'build.json';path.write_text('{}');accepted=self.out/'accepted.json';accepted.write_text('{}')
        self.context.update(diagnostic_build_path=path,build_path=accepted)
        with mock.patch.object(run,'inventory',return_value={'source':'digest'}):
            info=run.bound_record(self.context,'schema');info.update(validation='pass',native_process_may_still_be_running=False)
            run.check_record_identity(self.context,info,'schema')
            for key,value in (('build_record','/other'),('build_record_sha256','0'*64),('error','stored failure'),
                              ('timing_usable',True),('native_process_may_still_be_running',True)):
                bad=dict(info);bad[key]=value
                with self.subTest(key=key),self.assertRaises(RuntimeError):run.check_record_identity(self.context,bad,'schema')

    def test_late_finalization_cannot_stamp_pass(self):
        self.parent.write=lambda path,value:Path(path).write_text(json.dumps(value))
        campaign=SimpleNamespace(started=100,limit=1)
        info={'validation':'pass'};path=self.out/'final.json'
        with mock.patch.object(run.time,'monotonic_ns',return_value=1000000101),self.assertRaisesRegex(RuntimeError,'finalization'):
            run.finish_record(self.context,campaign,info,path)
        stored=read(path)[0];self.assertEqual(stored['validation'],'failed');self.assertIn('deadline',stored['error'])

    def test_overlay_exact_two_changes_and_no_extra_or_drift(self):
        original=self.out/'original';prepared=self.out/'prepared';destination=self.out/'overlay-build'
        sources={}
        for name,text in (('verifier/verifier_v2.cpp','original verifier'),
                          ('verifier/experimental_depth_queries.hpp','original depth'),('common/work_stats.hpp','stats')):
            path=original/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text);sources[str(path)]=sha(path)
        for name in run.MODIFIED:
            path=prepared/'after'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('prepared '+name)
        self.context['build']={'source_sha256':sources}
        with mock.patch.object(run,'ROOT',original),mock.patch.object(run,'HERE',prepared):
            result=run.overlay_sources(self.context,destination,create=True)
            self.assertEqual(run.overlay_sources(self.context,destination),result)
            extra=destination/'overlay/common/extra.hpp';extra.write_text('extra')
            with self.assertRaisesRegex(RuntimeError,'extra/missing'):run.overlay_sources(self.context,destination)
            extra.unlink();changed=destination/'overlay/verifier/verifier_v2.cpp';changed.write_text('drift')
            with self.assertRaisesRegex(RuntimeError,'source overlay changed'):run.overlay_sources(self.context,destination)

    def test_codegen_requires_actual_owned_artifacts_and_complete_bindings(self):
        variants=self.context['diagnostic_build']['variants'];initial={}
        for label in ('on-verifier','off-verifier','wrapper','on-binary','off-binary','kkt','objdump','build','accepted','source'):
            path=self.out/label;path.write_text('mock '+label);add(initial,path)
        for policy in ('on','off'):
            variants['native-'+policy].update(verifier=str(self.out/(policy+'-verifier')),
                wrapper=str(self.out/'wrapper'),binary=str(self.out/(policy+'-binary')),kkt=str(self.out/'kkt'))
        self.context.update(diagnostic_build_path=self.out/'build',build_path=self.out/'accepted')
        source={str(self.out/'source'):sha(self.out/'source')}
        info=dict(schema='kkt_lca_branch_codegen_review_v1',validation='pass',native_process_may_still_be_running=False,
            build_record=str(self.out/'build'),build_record_sha256=sha(self.out/'build'),
            accepted_build_sha256=sha(self.out/'accepted'),source_sha256=source,
            packed_kkt_object=str(self.out/'kkt'),packed_kkt_sha256=sha(self.out/'kkt'),
            observations={key:'Written mock source and instruction observations, not actual native evidence.' for key in run.CODEGEN_CHECKS},
            artifacts={},reviewers=[],bound_sha256=dict(initial))
        tool=str(self.out/'objdump')
        for index,(label,path) in enumerate(run.codegen_artifacts(self.context).items()):
            receipt=self.out/(label+'.json');command=run.ARCH+[tool,'--disassemble','--demangle','--reloc',path]
            self.save_receipt(receipt,self.receipt(command,110+40*index),'mock disassembly\n','')
            for artifact in (receipt,receipt.with_suffix('.stdout'),receipt.with_suffix('.stderr')):add(info['bound_sha256'],artifact)
            info['artifacts'][label]=dict(path=path,sha256=sha(path),receipt=str(receipt))
        for index in (0,1):
            note=self.out/(f'reviewer-{index}.md');note.write_text('Synthetic review notes for a parser test. '*4)
            add(info['bound_sha256'],note);info['reviewers'].append(dict(name=f'reviewer-{index}',notes=str(note),sha256=sha(note)))
        path=self.out/'review.json'
        with mock.patch.object(run,'OBJDUMP',tool),mock.patch.object(run,'inventory',return_value=source):
            path.write_text(json.dumps(info));self.context['bound']=dict(initial)
            run.check_codegen(path,self.context)
            changes=(lambda r:r.update(build_record='/another/build'),
                     lambda r:r.update(packed_kkt_sha256='0'*64),
                     lambda r:r['artifacts'].pop('off_binary'),
                     lambda r:r['artifacts']['on_verifier'].update(sha256='0'*64),
                     lambda r:r['bound_sha256'].pop(r['reviewers'][0]['notes']),
                     lambda r:r['observations'].update(same_block_hook=True),
                     lambda r:r['reviewers'][1].update(name='reviewer-0'),
                     lambda r:r.update(error='stored failure'))
            for index,change in enumerate(changes):
                bad=copy.deepcopy(info);change(bad);path.write_text(json.dumps(bad));self.context['bound']=dict(initial)
                with self.subTest(index=index),self.assertRaises(RuntimeError):run.check_codegen(path,self.context)
            bad=copy.deepcopy(info);artifact=bad['artifacts']['off_verifier'];receipt_path=Path(artifact['receipt'])
            command=run.ARCH+[tool,'--disassemble','--demangle','--reloc',artifact['path']]
            self.save_receipt(receipt_path,self.receipt(command,120),'mock disassembly\n','')
            bad['bound_sha256'][str(receipt_path)]=sha(receipt_path)
            path.write_text(json.dumps(bad));self.context['bound']=dict(initial)
            with self.assertRaisesRegex(RuntimeError,'codegen receipts overlap'):run.check_codegen(path,self.context)


if __name__=='__main__':unittest.main()
