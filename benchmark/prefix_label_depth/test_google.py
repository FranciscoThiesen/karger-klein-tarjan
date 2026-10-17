#!/usr/bin/env python3
"""Focused synthetic gates. No compiler, solver or Google process is launched."""
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

import google as target

fixtures = target.module(target.OLD_PACKAGE/'test_analyze_complexity.py', 'depth_google_fixtures')


def passing_receipt(command, started, finished):
    return dict(command=command,cwd=str(target.ROOT),exit_code=0,validation='pass',pgid=12345,
                group_empty=True,native_process_may_still_be_running=False,
                started_monotonic_ns=started,exit_monotonic_ns=finished,finished_monotonic_ns=finished,
                deadline_seconds=600,rss_limit_bytes=12*1024**3,observations=[],
                environment_policy=dict(required_empty=dict.fromkeys(target.base.EMPTY_ENVIRONMENT,None)),
                cleanup=dict(native_exit_known=True,group_exit_known=True,native_process_may_still_be_running=False,
                             returncode=0,process_group=12345,group_verification=dict(validation='pass',members=[])))


@contextmanager
def capture_fixture(root, mutation=None):
    build_path=root/'build.json'; build_path.write_text('{}\n')
    prerequisite=root/'required-gate-artifact'; prerequisite.write_text('required\n')
    build=dict(candidate_build=str(root/'candidate-build.json'),release_record=str(root/'release.json'),variants={
        policy:dict(binary='/synthetic/never-launched/'+policy) for policy in ('reference','prefix')})
    expected={}
    for _,spec in target.schedule():
        for row in fixtures.make_native(spec)[0]:
            expected[(row['family'],row['n'],row['graph_seed'],row['sampling_seed'])]=(row['m'],row['input_fingerprint'],row['topology_fingerprint'])
    launched=[]
    def gate(paths,build,record,bound,release,expected):
        target.add(bound,prerequisite);return expected
    def launch(command,out,label,**kwargs):
        launched.append(command)
        started=time.monotonic_ns()
        spec=dict(family=command[3],algorithm=command[4],graph_seed=int(command[5]),
                  sampling_seed=int(command[6]),size_order=command[7])
        rows,certs=fixtures.make_native(spec)
        document=fixtures.make_library(spec,rows)
        if mutation: mutation(rows,document)
        Path(command[8]).write_text(fixtures.encode_rows(rows))
        Path(command[9]).write_text(json.dumps(document))
        stdout=out/(label+'.stdout'); stderr=out/(label+'.stderr')
        stdout.write_text('synthetic Google console\n'); stderr.write_text(certs)
        value=passing_receipt(command,started,time.monotonic_ns())
        value.update(deadline_seconds=kwargs['timeout'],rss_limit_bytes=kwargs['rss_cap'],
                     stdout_sha256=target.sha(stdout),stderr_sha256=target.sha(stderr))
        target.write(out/(label+'.json'),value)
        return value
    with mock.patch.object(target,'check_build',side_effect=lambda path:(build,{},expected,{})), \
         mock.patch.object(target,'prerequisites',side_effect=gate), \
         mock.patch.object(target.base,'run_owned',side_effect=launch), \
         mock.patch.object(target.base,'_launch_blocked',False):
        yield build_path,prerequisite,launched


class GoogleTests(unittest.TestCase):
    def test_fixed_24_curves_crosses_both_seeds_orders_and_shared_main_recipe(self):
        pairs=target.schedule()
        self.assertEqual(len(pairs),24)
        self.assertEqual({(p,s['family'],s['graph_seed'],s['size_order']) for p,s in pairs},
            {(p,f,g,o) for p in target.POLICIES for f in target.FAMILIES for g in target.GRAPHS for o in ('ascending','descending')})
        self.assertEqual(target.declaration()['rows'],2376)
        for policy in target.POLICIES:
            self.assertEqual([sum(pairs[2*i+j][0]==policy for i in range(12)) for j in range(2)],[6,6])
        self.assertTrue(all(s['sampling_seed']==3001 for _,s in pairs))
        old=dict(working_directory='/old',sdk='/sdk',compiler='same',library='/library.a',
                 build_commands=[['/usr/bin/arch','-arm64','/usr/bin/clang++','-I/old',
                                  '-DKKT_EXPERIMENT_EDGE_VIEW','-c','/old/main','-o','/old/main.o']])
        with mock.patch.object(target,'objects',side_effect=lambda p,r,s:[Path('/'+s+str(i)+'.o') for i in range(8)]):
            recipe=target.commands(Path('/new'),Path('/candidate/build.json'),dict(sdk='/sdk',compiler='same',base_flags=[]),old)
        self.assertEqual(len(recipe),3)
        self.assertEqual(recipe[0][1][-4:],['-c',str(target.OLD_PACKAGE/'current_complexity.cpp'),'-o','/new/current_complexity.o'])
        for _,command in recipe[1:]:
            self.assertEqual(command.count('/new/current_complexity.o'),1)
            self.assertEqual(command.count('/library.a'),1)
            self.assertNotIn('/old/main.o',command)
            self.assertNotIn('-DKKT_EXPERIMENT_DEPTH_QUERIES',command)

    def test_full_matrix_raw_library_validation_and_missing_binding(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            with capture_fixture(root) as (build,required,launched):
                output=root/'capture'; target.capture(output,build,[root/'gate1',root/'gate2',root/'gate3'])
                info,rows,bound=target.load(output/'capture.json')
                self.assertEqual((len(launched),len(rows)),(24,2376))
                self.assertEqual(sum(r['phase']=='timed' for r in rows),1584)
                self.assertTrue(all(x['library_big_o']['big_o']=='N^2' for x in info['captures']))
                self.assertTrue(all(x['library_rms']['aggregate_name']=='RMS' for x in info['captures']))
                self.assertIn(str(required),bound)
                changed=copy.deepcopy(info); del changed['bound_sha256'][str(required)]
                target.write(output/'capture.json',changed)
                with self.assertRaisesRegex(RuntimeError,'omitted required proof'): target.load(output/'capture.json')

    def test_failed_curve_stops_and_retains_attempt(self):
        for mutation in (lambda rows,doc: rows.pop(),
                         lambda rows,doc: rows[0].update(input_fingerprint=1),
                         lambda rows,doc: doc['benchmarks'][-2].update(big_o='N')):
            with tempfile.TemporaryDirectory() as folder:
                root=Path(folder).resolve()
                with capture_fixture(root,mutation) as (build,_,launched):
                    with self.assertRaises((RuntimeError,ValueError)):
                        target.capture(root/'capture',build,[root/'a',root/'b',root/'c'])
                    info,_=target.read(root/'capture/capture.json')
                    self.assertEqual(len(launched),1)
                    self.assertEqual(info['validation'],'failed')
                    self.assertTrue((root/'capture/00.csv').is_file())
                    self.assertTrue((root/'capture/curve-00.json').is_file())

    def test_full_work_gate_requires_exact_build_release_and_all_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();build=root/'build.json';build.write_text('{}')
            release=root/'release.json';release.write_text('{}');path=root/'gate.json';path.write_text('{}')
            good=dict(build_record=str(build),build_record_sha256=target.sha(build),
                      release_record=str(release),release_sha256=target.sha(release))
            expected={target.candidate.identity(c):(c['n']*(16 if c['family']=='gnm_random' else 32),i+1,i+2)
                      for i,c in enumerate(target.full_work.cases())}
            rows=[dict(**c,m=expected[target.candidate.identity(c)][0],
                       input_fingerprint=expected[target.candidate.identity(c)][1],
                       topology_fingerprint=expected[target.candidate.identity(c)][2]) for c in target.full_work.cases()]
            with mock.patch.object(target.full_work,'load',return_value=(good,rows,{})) as inner:
                self.assertEqual(target.prerequisites([path],build,{}, {},release,expected),expected)
                self.assertEqual(inner.call_count,1)
                for paths in ([],[path,path]):
                    with self.assertRaisesRegex(RuntimeError,'exactly one'):target.prerequisites(paths,build,{}, {},release,expected)
                for key,value in (('build_record','/different/build.json'),('build_record_sha256','0'*64),
                                  ('release_sha256','0'*64)):
                    bad=dict(good);bad[key]=value;inner.return_value=(bad,rows,{})
                    with self.subTest(key=key),self.assertRaisesRegex(RuntimeError,'another native build/release'):
                        target.prerequisites([path],build,{}, {},release,expected)
                inner.return_value=(good,rows[:-1],{})
                with self.assertRaisesRegex(RuntimeError,'66-graph'):target.prerequisites([path],build,{}, {},release,expected)
                altered=copy.deepcopy(rows);altered[0]['input_fingerprint']+=1;inner.return_value=(good,altered,{})
                with self.assertRaisesRegex(RuntimeError,'fixture mismatch'):target.prerequisites([path],build,{}, {},release,expected)

    def test_assertion_configuration_must_remain_enabled_in_main_and_production(self):
        old=dict(working_directory='/old',sdk='/sdk',compiler='same',library='/library.a',
                 build_commands=[['/usr/bin/arch','-arm64','/usr/bin/clang++','-c','/old/main','-o','/old/main.o']])
        record=dict(sdk='/sdk',compiler='same',base_flags=[])
        for where in ('main','base','dispatch'):
            a=copy.deepcopy(old);b=copy.deepcopy(record)
            if where=='main':a['build_commands'][0].insert(3,'-DNDEBUG')
            if where=='base':b['base_flags']=['-D','NDEBUG']
            replacement=['-DNDEBUG'] if where=='dispatch' else []
            with mock.patch.object(target.candidate,'defines',return_value=replacement), \
                 self.subTest(where=where),self.assertRaisesRegex(RuntimeError,'assertion'):
                target.commands(Path('/new'),Path('/candidate/build.json'),b,a)

    def test_receipt_late_exit_unknown_group_and_rss(self):
        command=['never','launched']
        good=passing_receipt(command,10**9,2*10**9)
        mutations=(lambda v:v.update(exit_monotonic_ns=602*10**9,finished_monotonic_ns=602*10**9),
                   lambda v:v.update(native_process_may_still_be_running=True),
                   lambda v:v['cleanup']['group_verification'].update(members=[{'pid':12345}]),
                   lambda v:v.update(exit_code=False),
                   lambda v:v.pop('environment_policy'),
                   lambda v:v['environment_policy'].update(required_empty={}),
                   lambda v:v['environment_policy']['required_empty'].update(CC='unexpected-compiler'),
                   lambda v:v.update(observations=[dict(validation='unavailable')]*3),
                   lambda v:v.update(observations=[dict(validation='pass',rss_kib=12*1024**2+1)]))
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'receipt.json'
            target.write(path,good); target.receipt(path,command,{})
            for change in mutations:
                value=copy.deepcopy(good); change(value); target.write(path,value)
                with self.assertRaises(RuntimeError): target.receipt(path,command,{})

    def test_declaration_and_input_changes_cannot_be_self_consistently_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            with capture_fixture(root) as (build,_,launched):
                output=root/'capture'; target.capture(output,build,[root/'a',root/'b',root/'c'])
                info,_=target.read(output/'capture.json'); declaration,_=target.read(output/'declaration.json')
                declaration['child_seconds']=601
                target.write(output/'declaration.json',declaration)
                info['declaration']=declaration; info['bound_sha256'][str(output/'declaration.json')]=target.sha(output/'declaration.json')
                target.write(output/'capture.json',info)
                with self.assertRaisesRegex(RuntimeError,'declaration drift'): target.load(output/'capture.json')


if __name__=='__main__': unittest.main()
