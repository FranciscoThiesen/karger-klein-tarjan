#!/usr/bin/env python3
"""Synthetic replication lifecycle/order/parser checks; no native launcher."""
from contextlib import contextmanager
from collections import Counter
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

import control_replication as r


def receipt(command,start,end):
    return dict(command=command,cwd=str(r.ROOT),validation='pass',exit_code=0,group_empty=True,
        native_process_may_still_be_running=False,pgid=123,started_monotonic_ns=start,
        exit_monotonic_ns=end,finished_monotonic_ns=end,deadline_seconds=300,rss_limit_bytes=r.RSS,observations=[],
        cleanup=dict(native_exit_known=True,group_exit_known=True,native_process_may_still_be_running=False,
            returncode=0,process_group=123,group_verification=dict(validation='pass',members=[])))


@contextmanager
def synthetic(root,mutate=None):
    bp=root/'build.json';bp.write_text('{}');required=root/'required';required.write_text('proof')
    build={'variants':{p+'-reference':{'binary':'/never-launched/'+p} for p in r.ORDERS[0]}}
    expected=(r.CASE['n']*32,87,99);launched=[]
    def gates(*args):return build,{str(required):r.sha(required)}
    def launch(command,out,label,**kwargs):
        launched.append(command);start=time.monotonic_ns()
        rows=[dict(schema='kkt_scaling_diagnostic_v1',**r.CASE,m=expected[0],input_fingerprint=87,topology_fingerprint=99,
            repetition=i,warmup=i==0,wall_ns=100+i,cpu_ns=90+i,utc_start_ns=10,utc_end_ns=110,
            phase_total_ns=0,peak_live_usable_bytes=0,returned_live_usable_bytes=0,
            phases={p:dict.fromkeys(r.base.PHASE_FIELDS,0) for p in r.base.PHASES},
            work=dict.fromkeys(r.base.work_fields(),0),work_proxy=0,validation='pass') for i in range(4)]
        if mutate:mutate(rows)
        raw=out/(label+'.stdout');err=out/(label+'.stderr')
        raw.write_text(''.join(json.dumps(row)+'\n' for row in rows));err.write_text('')
        child=receipt(command,start,time.monotonic_ns())
        child.update(deadline_seconds=kwargs['timeout'],stdout_sha256=r.sha(raw),stderr_sha256=r.sha(err))
        r.write(out/(label+'.json'),child);return child
    with mock.patch.object(r,'prerequisites',side_effect=gates), \
         mock.patch.object(r.base,'historical_inputs',return_value={r.parent.identity(r.CASE):expected}), \
         mock.patch.object(r.base,'run_owned',side_effect=launch), \
         mock.patch.object(r.base,'_launch_blocked',False):
        yield bp,required,launched


class ReplicationTests(unittest.TestCase):
    def test_six_orders_balance_positions_and_directed_adjacency(self):
        self.assertEqual(len(set(r.ORDERS)),6)
        policies=set(r.ORDERS[0]);self.assertEqual(policies,{'old_depth','reference','packed'})
        for order in r.ORDERS:self.assertEqual(set(order),policies)
        for policy in policies:
            self.assertEqual([sum(order[p]==policy for order in r.ORDERS) for p in range(3)],[2,2,2])
        counts=Counter((order[i],order[i+1]) for order in r.ORDERS for i in (0,1))
        self.assertEqual(set(counts.values()),{2});self.assertEqual(len(counts),6)
        self.assertEqual((r.declaration()['children'],r.declaration()['raw_rows'],r.declaration()['timed_rows']),(18,72,54))

    def test_full_capture_reload_and_missing_bound_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            with synthetic(root) as (bp,required,launched):
                out=root/'capture';r.capture(out,bp,[],root/'phase',root/'control')
                info,rows,_=r.load(out/'capture.json')
                self.assertEqual((len(launched),len(rows),sum(not x['warmup'] for x in rows)),(18,72,54))
                self.assertEqual({(x['block'],x['position'],x['policy']) for x in rows},
                    {(b,p,policy) for b,order in enumerate(r.ORDERS) for p,policy in enumerate(order)})
                bad=copy.deepcopy(info);bad['bound_sha256'].pop(str(required));r.write(out/'capture.json',bad)
                with self.assertRaisesRegex(RuntimeError,'omitted'):r.load(out/'capture.json')

    def test_declaration_and_order_cannot_be_self_consistently_changed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            with synthetic(root) as (bp,_,_):
                out=root/'capture';r.capture(out,bp,[],root/'phase',root/'control');info,_,_=r.load(out/'capture.json')
                for change in ('order','repetitions','ceiling','missing-child','clock-overlap'):
                    bad=copy.deepcopy(info);doc=copy.deepcopy(info['declaration'])
                    if change=='order':bad['captures'][0],bad['captures'][1]=bad['captures'][1],bad['captures'][0]
                    elif change=='repetitions':doc['repetitions']=4;bad['declaration']=doc
                    elif change=='ceiling':doc['child_seconds']=301;bad['declaration']=doc
                    elif change=='missing-child':bad['captures'].pop()
                    else:bad['started_monotonic_ns']=bad['finished_monotonic_ns']
                    r.write(out/'declaration.json',doc);bad['bound_sha256'][str(out/'declaration.json')]=r.sha(out/'declaration.json')
                    r.write(out/'capture.json',bad)
                    with self.subTest(change=change),self.assertRaises(RuntimeError):r.load(out/'capture.json')

    def test_invalid_first_child_stops_and_retains_failure(self):
        for mutate in (lambda rows:rows.pop(),lambda rows:rows[0].update(input_fingerprint=88),lambda rows:rows[0].update(warmup=1)):
            with tempfile.TemporaryDirectory() as folder:
                root=Path(folder).resolve()
                with synthetic(root,mutate) as (bp,_,launched):
                    out=root/'capture'
                    with self.assertRaises(RuntimeError):r.capture(out,bp,[],root/'phase',root/'control')
                    info,_=r.read(out/'capture.json');self.assertEqual(info['validation'],'failed');self.assertEqual(len(launched),1)
                    self.assertTrue((out/'00-0-old_depth.stdout').exists())

    def test_correctness_join_and_prior_capture_mode_build_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();bp=root/'build.json';bp.write_text('{}');gate=root/'gate.json';phase=root/'phase';control=root/'control'
            good=dict(schema='kkt_packed_correctness_v1',build_record=str(bp.resolve()),build_record_sha256=r.sha(bp),native_process_may_still_be_running=False)
            def old(path):return dict(mode='phase' if path==phase else 'control',build_record=str(bp.resolve()),build_record_sha256=r.sha(bp)),[],{}
            with mock.patch.object(r.parent,'check_build',return_value=({},{})),mock.patch.object(r.parent,'prerequisites'), \
                 mock.patch.object(r.parent,'load',side_effect=old):
                r.write(gate,good);r.prerequisites(bp,[gate],phase,control)
                for field,value in (('build_record','/different'),('build_record_sha256','0'*64),('native_process_may_still_be_running',True)):
                    bad=dict(good);bad[field]=value;r.write(gate,bad)
                    with self.subTest(field=field),self.assertRaisesRegex(RuntimeError,'exact build'):r.prerequisites(bp,[gate],phase,control)


if __name__=='__main__':unittest.main(verbosity=2)
