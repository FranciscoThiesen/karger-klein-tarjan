#!/usr/bin/env python3
"""Prepared independent arithmetic checks; no native or experiment imports."""
from fractions import Fraction as Q
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('independent_compose_review_tested',Path(__file__).with_name('verify_arithmetic.py'))
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)


class ArithmeticTests(unittest.TestCase):
    def test_distinct_median_definitions_and_exact_loss_counts(self):
        result=v.pair_stats([100,50,6],[10,100,2])
        self.assertEqual((result['median_paired_ratio'],result['ratio_of_separate_medians']),(Q(3),Q(5)))
        self.assertEqual((result['wins'],result['ties'],result['losses']),(1,0,2))
        self.assertEqual((result['minimum'],result['maximum']),(Q(1,2),Q(10)))
        self.assertEqual(v.median([3,8]),Q(11,2))
        self.assertEqual(v.pair_stats([1,2,3],[1,2,3])['ties'],3)
        with self.assertRaises(ValueError):v.pair_stats([1],[1,2])

    def test_64_equal_fields_one_bounded_delta_all_policy_domains(self):
        a=dict.fromkeys(v.WORK,0);a.update(contraction_vertices=10,contraction_vertex_visits=20)
        b=dict(a,contraction_vertex_visits=27)
        self.assertEqual(v.contract(a,b,dict(a)),7)
        for change in ('negative','over','other','old-bool','candidate-bool','missing','extra'):
            x,y,z=dict(a),dict(b),dict(a)
            if change=='negative':y['contraction_vertex_visits']=19
            elif change=='over':y['contraction_vertex_visits']=31
            elif change=='other':y['initialized_slots']=1
            elif change=='old-bool':z['lca_calls']=False
            elif change=='candidate-bool':y['lca_calls']=False
            elif change=='missing':y.pop('lca_calls')
            else:y['extra']=0
            with self.subTest(change=change),self.assertRaises(ValueError):v.contract(x,y,z)

    def test_csv_schema_normalization_exact_ratios_and_duplicate_headers(self):
        expected=dict(n=1024,m=32768,N=33792,mean=Q(13,3),flag=True,blank='')
        actual=dict(n='1024',m='32768',N='33792',mean=str(float(Q(13,3))),flag='True',blank='')
        v.checks(actual,expected,'synthetic')
        for name,value in (('N','33793'),('mean','4.4'),('flag','1'),('blank','0')):
            altered=dict(actual);altered[name]=value
            with self.subTest(name=name),self.assertRaises(ValueError):v.checks(altered,expected,'synthetic')
        with self.assertRaises(ValueError):v.csv_read('n,n\n1024,1024\n')
        with self.assertRaises(ValueError):v.json_read('{"x":1,"x":1}')
        with self.assertRaises(ValueError):v.json_read('{"x":NaN}')

    def test_typed_identities_and_shared_campaign_inputs(self):
        case=dict(family='gnm_random',n=1024,graph_seed=19000013,sampling_seed=3001)
        row=case|dict(m=0,input_fingerprint=5,topology_fingerprint=6)
        v.check_identity(row,case)
        for name,value in (('n',1024.0),('m',False),('input_fingerprint',True),('topology_fingerprint',2**64)):
            changed=dict(row);changed[name]=value
            with self.subTest(name=name),self.assertRaises(ValueError):v.check_identity(changed,case)
        changed=dict(case,n=1024.0)
        with self.assertRaises(ValueError):v.check_case(changed,case)
        campaigns={mode:dict(identities={v.key(case):dict(row)}) for mode in ('work','timing','phase','control')}
        self.assertEqual(v.join_inputs(campaigns),1)
        for name,value in (('m',1),('input_fingerprint',7),('topology_fingerprint',6.0)):
            campaigns['control']['identities'][v.key(case)]=dict(row,**{name:value})
            with self.subTest(name=name),self.assertRaises(ValueError):v.join_inputs(campaigns)
        campaigns['control']['identities']={}
        self.assertEqual(v.join_inputs(campaigns),1)  # A control may be a strict subset.

    def test_exact_phase_additivity_signed_offsets_and_undefined_ratios(self):
        case=dict(family='gnm_random',n=1024,graph_seed=19000013,sampling_seed=3001)
        common=case|dict(m=0,N=1024,input_fingerprint=5,topology_fingerprint=6)
        by={};times=[];deltas=[];names=(*v.PHASES,'outside_collector','total')
        values={p:dict.fromkeys(v.PHASES,10) for p in ('reference','composed')}
        for p in values:values[p].update(minimum_scan=0,queries=0)
        values['composed'].update(query_gather=7,contraction=15,queries=4)
        for policy in ('reference','composed'):
            total=sum(values[policy].values())
            for rep in range(4):
                phases={name:dict(wall_ns=value) for name,value in values[policy].items()}
                by[(v.key(case),policy,rep)]=common|dict(phases=phases,phase_total_ns=total,wall_ns=total+2)
            for name in names:
                value=total+2 if name=='total' else 2 if name=='outside_collector' else values[policy][name]
                row=common|dict(policy=policy,phase=name,observations=3,minimum_ns=value,median_ns=value,
                    mean_ns=value,maximum_ns=value,mean_ns_per_N=float(Q(value,1024)))
                times.append({k:str(x) for k,x in row.items()})
        for name in names:
            reference=sum(values['reference'].values())+2 if name=='total' else 2 if name=='outside_collector' else values['reference'][name]
            candidate=sum(values['composed'].values())+2 if name=='total' else 2 if name=='outside_collector' else values['composed'][name]
            delta=Q(candidate-reference,1024)
            row=common|dict(phase=name,numerator_policy='composed',denominator_policy='reference',
                mean_delta_ns_per_N=float(delta),exact_numerator=delta.numerator,exact_denominator=delta.denominator,
                ratio_of_means=float(Q(candidate,reference)) if reference else '',
                ratio_status='defined' if reference else 'both_zero' if candidate==0 else 'zero_denominator')
            deltas.append({k:str(x) for k,x in row.items()})
        data=dict(cases=[case],reps=3,by=by,tables=dict(phase_times=times,phase_deltas=deltas))
        output=v.check_phase(data);parts={r['phase']:r['mean_delta_ns_per_N'] for r in output}
        self.assertEqual(sum(value for name,value in parts.items() if name!='total'),Q(6,1024))
        self.assertEqual((parts['query_gather'],parts['contraction'],parts['queries']),(Q(-3,1024),Q(5,1024),Q(4,1024)))
        self.assertEqual(next(r['ratio_status'] for r in deltas if r['phase']=='minimum_scan'),'both_zero')
        self.assertEqual(next(r['ratio_status'] for r in deltas if r['phase']=='queries'),'zero_denominator')
        deltas[-1]['exact_numerator']='-6'
        with self.assertRaises(ValueError):v.check_phase(data)


if __name__=='__main__':unittest.main()
