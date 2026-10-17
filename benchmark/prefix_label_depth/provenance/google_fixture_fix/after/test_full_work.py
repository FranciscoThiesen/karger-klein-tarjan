#!/usr/bin/env python3
"""Synthetic schedule/raw/gate proofs; no compiler or solver is launched."""
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

import full_work as target


def work(n):
    row=dict.fromkeys(target.contract.WORK_FIELDS,0)
    row.update(kkt_calls=1,kkt_vertices=n,hash_insert_items=n-1,hash_lookup_calls=0,
               lca_calls=1,lca_vertices=4,lca_euler_entries=7,path_max_height=3,
               initialized_slots=100,lca_block_scan_visits=20)
    return row


def raw_rows(case,policy,identity):
    w=work(case['n'])
    if policy=='prefix':
        for key in target.contract.CHANGED_FIELDS:w[key]+=target.contract.expected_delta(key,w)
    m,weighted,topology=identity; fields=target.base.work_fields()
    return [dict(schema='kkt_scaling_diagnostic_v1',**case,m=m,input_fingerprint=weighted,
        topology_fingerprint=topology,repetition=i,warmup=i==0,wall_ns=100,cpu_ns=90,
        utc_start_ns=10,utc_end_ns=110,phase_total_ns=0,peak_live_usable_bytes=0,
        returned_live_usable_bytes=0,phases={p:dict.fromkeys(target.base.PHASE_FIELDS,0) for p in target.base.PHASES},
        work=dict(w),work_proxy=sum(w[k] for k,v in fields.items() if v),validation='pass') for i in range(2)]


def receipt(command,start,end,timeout):
    return dict(command=command,cwd=str(target.ROOT),validation='pass',exit_code=0,pgid=123,
        group_empty=True,native_process_may_still_be_running=False,started_monotonic_ns=start,
        exit_monotonic_ns=end,finished_monotonic_ns=end,deadline_seconds=timeout,rss_limit_bytes=target.RSS,
        observations=[],environment_policy=dict(required_empty=dict.fromkeys(target.base.EMPTY_ENVIRONMENT,None)),
        cleanup=dict(native_exit_known=True,group_exit_known=True,native_process_may_still_be_running=False,
                     returncode=0,process_group=123,group_verification=dict(validation='pass',members=[])))


@contextmanager
def fixture(root,mutation=None):
    build=root/'native-build.json';build.write_text('{}\n');release=root/'release.json';release.write_text('{}\n')
    proof=root/'required-proof';proof.write_text('bound gate proof\n')
    record=dict(variants={p+'-work':dict(binary='/synthetic/never-launched/'+p) for p in target.POLICIES})
    expected={target.candidate.identity(c):(c['n']*(16 if c['family']=='gnm_random' else 32),i+1,i+100)
              for i,c in enumerate(target.cases())}
    launched=[]
    def check_build(path):return record,{str(build):target.sha(build)}
    def check_release(path,bp,record,bound):target.add(bound,release);target.add(bound,proof)
    def launch(command,out,label,**kwargs):
        started=time.monotonic_ns();launched.append(command)
        case=dict(family=command[3],n=int(command[4]),graph_seed=int(command[5]),sampling_seed=int(command[6]))
        policy=command[2].rsplit('/',1)[1]; rows=raw_rows(case,policy,expected[target.candidate.identity(case)])
        if mutation:mutation(rows,policy)
        raw=out/(label+'.stdout');err=out/(label+'.stderr')
        raw.write_text(''.join(json.dumps(row)+'\n' for row in rows));err.write_text('')
        value=receipt(command,started,time.monotonic_ns(),kwargs['timeout'])
        value.update(stdout_sha256=target.sha(raw),stderr_sha256=target.sha(err))
        target.write(out/(label+'.json'),value);return value
    with mock.patch.object(target.candidate,'check_build',side_effect=check_build), \
         mock.patch.object(target,'check_release',side_effect=check_release), \
         mock.patch.object(target.base,'historical_inputs',return_value=expected), \
         mock.patch.object(target.base,'run_owned',side_effect=launch), \
         mock.patch.object(target.base,'_launch_blocked',False):
        yield build,release,proof,launched


class FullWorkTests(unittest.TestCase):
    def test_full66_matrix_and_balanced_two_policy_order(self):
        cases=target.cases();self.assertEqual(len(cases),66)
        self.assertEqual(len({target.candidate.identity(c) for c in cases}),66)
        self.assertEqual({c['n'] for c in cases},set(target.SIZES))
        self.assertEqual({c['sampling_seed'] for c in cases},{3001})
        for policy in target.POLICIES:
            self.assertEqual([sum(target.candidate.policy_order(target.POLICIES,i)[j]==policy for i in range(66))
                              for j in (0,1)],[33,33])
        self.assertEqual((target.declaration()['children'],target.declaration()['rows']),(132,264))
        for mode in ('full-work','full-timing'):
            with self.assertRaises(ValueError):target.candidate.schedule(mode)

    def test_full_capture_reload_and_missing_bound_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            with fixture(root) as (build,release,proof,launched):
                out=root/'capture';target.capture(out,build,release)
                info,rows,bound=target.load(out/'capture.json')
                self.assertEqual((len(launched),len(rows),len(target.identities(rows))),(132,264,66))
                self.assertTrue(all(r['word_path_guaranteed'] for r in info['work_summary']))
                self.assertIn(str(proof),bound)
                info['bound_sha256'].pop(str(proof));target.write(out/'capture.json',info)
                with self.assertRaisesRegex(RuntimeError,'omitted required proof'):target.load(out/'capture.json')

    def test_schema_declaration_matrix_summary_and_error_cannot_be_relabeled(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            with fixture(root) as (build,release,_,__):
                out=root/'capture';target.capture(out,build,release);original,_=target.read(out/'capture.json')
                for change in ('schema','missing-child','extra-child','policy','summary','error','duration','size'):
                    info=copy.deepcopy(original);doc=copy.deepcopy(original['declaration'])
                    if change=='schema':info['schema']='kkt_prefix_capture_v1'
                    elif change=='missing-child':info['captures'].pop()
                    elif change=='extra-child':info['captures'].append(info['captures'][0])
                    elif change=='policy':info['captures'][0]['policy']='old_parent'
                    elif change=='summary':info['work_summary'][0]['extra_initialized_slots']+=1
                    elif change=='error':info['error']='failed attempt'
                    elif change=='duration':info['duration_s']+=1
                    else:doc['cases'][0]['n']=2048;info['declaration']=doc
                    target.write(out/'declaration.json',doc);info['bound_sha256'][str(out/'declaration.json')]=target.sha(out/'declaration.json')
                    target.write(out/'capture.json',info)
                    with self.subTest(change=change),self.assertRaises(RuntimeError):target.load(out/'capture.json')

    def test_wrong_delta_fingerprint_or_repetition_fails_and_retains_attempt(self):
        def wrong_delta(rows,policy):
            if policy=='prefix':
                for row in rows:
                    row['work']['initialized_slots']+=1
                    row['work_proxy']=sum(row['work'][k] for k,v in target.base.work_fields().items() if v)
        for mutation in (wrong_delta,lambda rows,p:rows[0].update(input_fingerprint=999),
                         lambda rows,p:rows[1].update(warmup=True)):
            with tempfile.TemporaryDirectory() as folder:
                root=Path(folder).resolve()
                with fixture(root,mutation) as (build,release,_,launched):
                    with self.assertRaises(RuntimeError):target.capture(root/'capture',build,release)
                    info,_=target.read(root/'capture/capture.json')
                    self.assertEqual(info['validation'],'failed');self.assertLessEqual(len(launched),2)
                    self.assertTrue((root/'capture/000-reference.stdout').is_file())

    def test_receipt_overlap_outside_and_environment_reject_with_updated_hashes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            with fixture(root) as (build,release,_,__):
                out=root/'capture';target.capture(out,build,release);original,_=target.read(out/'capture.json')
                for change in ('overlap','outside','rss','environment'):
                    info=copy.deepcopy(original);rp=Path(info['captures'][1]['receipt']);raw=rp.read_bytes()
                    value=json.loads(raw)
                    if change=='overlap':
                        prior,_=target.read(info['captures'][0]['receipt']);value['started_monotonic_ns']=prior['started_monotonic_ns']
                    elif change=='outside':
                        value.update(started_monotonic_ns=info['finished_monotonic_ns']+1,
                                     exit_monotonic_ns=info['finished_monotonic_ns']+2,finished_monotonic_ns=info['finished_monotonic_ns']+2)
                    elif change=='rss':value['rss_limit_bytes']-=1
                    else:value['environment_policy']['required_empty']={}
                    target.write(rp,value);info['bound_sha256'][str(rp)]=target.sha(rp);target.write(out/'capture.json',info)
                    with self.subTest(change=change),self.assertRaises(RuntimeError):target.load(out/'capture.json')
                    rp.write_bytes(raw)

    def test_release_exact_native_identity_all_six_gates_and_replayed_modes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();bp=root/'build.json';bp.write_text('{}')
            gates={name:str(root/(name+'.json')) for name in target.GATE_NAMES}
            for p in gates.values():Path(p).write_text('{}')
            record=dict(source_sha256={'source':'0'*64});rp=root/'release.json'
            good=dict(schema='kkt_prefix_google_root_release_v1',release=True,reason='Synthetic decision only',
                candidate_build=str(bp),candidate_build_sha256=target.sha(bp),parent_revision=target.candidate.REVISION,
                candidate_revision='a'*40,policies=list(target.POLICIES),assertions='enabled',source_sha256=record['source_sha256'],
                gates=gates,bound_sha256={str(p):target.sha(p) for p in [bp,*map(Path,gates.values())]})
            def load(path):return dict(mode=path.stem,build_record=str(bp),build_record_sha256=target.sha(bp)),[],{}
            with mock.patch.object(target.candidate,'prerequisites') as prereq,mock.patch.object(target.candidate,'load',side_effect=load) as replay:
                target.write(rp,good);target.check_release(rp,bp,record,{})
                self.assertEqual(prereq.call_count,1);self.assertEqual(replay.call_count,5)
                for key,value in (('release',False),('candidate_build','/wrong/build.json'),('candidate_build_sha256','0'*64),
                                  ('assertions','ndebug'),('source_sha256',{}),('gates',{}),('candidate_revision','pending')):
                    changed=copy.deepcopy(good);changed[key]=value;target.write(rp,changed)
                    with self.subTest(key=key),self.assertRaises(RuntimeError):target.check_release(rp,bp,record,{})
                target.write(rp,good)
                with mock.patch.object(target.candidate,'load',return_value=(dict(mode='wrong',build_record=str(bp),build_record_sha256=target.sha(bp)),[],{})):
                    with self.assertRaisesRegex(RuntimeError,'mode differs'):target.check_release(rp,bp,record,{})

    def test_summary_has_exact_deltas_and_sufficient_not_measured_word_bound(self):
        case=target.cases()[0];identity=(case['n']*32,1,2)
        values={p:raw_rows(case,p,identity) for p in target.POLICIES};result=target.summary(case,values)
        self.assertEqual((result['extra_initialized_slots'],result['extra_lca_block_scan_visits']),(12,8))
        self.assertEqual(result['sufficient_word_label_bound'],16)
        self.assertTrue(result['word_path_guaranteed'])
        for p in target.POLICIES:
            for row in values[p]:row['work']['path_max_height']=40
        self.assertFalse(target.summary(case,values)['word_path_guaranteed'])
        for p in target.POLICIES:
            for row in values[p]:row['work'].update(lca_calls=0,path_max_height=3)
        self.assertFalse(target.summary(case,values)['word_path_guaranteed'])

    def test_deadline_after_final_recheck_cannot_write_a_pass(self):
        real_clock=time.monotonic_ns;original_recheck=target.base.recheck;offset=[0]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            with fixture(root) as (build,release,_,launched):
                def recheck(bound):
                    original_recheck(bound)
                    if len(launched)==132:offset[0]=(target.CAMPAIGN_SECONDS+1)*10**9
                with mock.patch.object(target.time,'monotonic_ns',side_effect=lambda:real_clock()+offset[0]), \
                     mock.patch.object(target.base,'recheck',side_effect=recheck):
                    with self.assertRaisesRegex(RuntimeError,'campaign deadline'):target.capture(root/'capture',build,release)
                info,_=target.read(root/'capture/capture.json')
                self.assertEqual(info['validation'],'failed');self.assertEqual(len(info['captures']),132)


if __name__=='__main__':unittest.main()
