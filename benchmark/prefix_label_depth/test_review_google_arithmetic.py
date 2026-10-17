#!/usr/bin/env python3
"""Prepared pure arithmetic tests; no experiment imports, native jobs or rendering."""
from fractions import Fraction as Q
import importlib.util
import math
from pathlib import Path
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('prefix_google_independent_tested',HERE/'review_google_arithmetic.py')
review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)


def endpoint_fixture(linear=False):
    medians={};fingerprints={}
    for fi,family in enumerate(review.FAMILIES):
        for graph in review.GRAPHS:
            for i,n in enumerate(review.SIZES):
                m=n*(16 if family=='gnm_random' else 32);N=n+m
                fingerprints[(family,graph,n)]=(m,N,fi*10**8+graph+n,fi*10**8+graph+2*n)
                for order in review.ORDERS:
                    for policy in review.POLICIES:
                        for clock in review.CLOCKS:
                            coefficient=(3 if policy=='reference' else 2) if linear else (
                                10+i if policy=='reference' else 6+2*i)
                            # Six integer observations can have a half-integer median.
                            value=Q(N*coefficient) if linear else Q(2*N*coefficient+1,2)
                            medians[(family,graph,order,policy,clock,n)]=value
    return medians,fingerprints


class IndependentGoogleArithmeticTests(unittest.TestCase):
    def test_exact_linear_and_nlogn_model_choices(self):
        for wanted in ('N','NlgN'):
            points=[]
            for n in review.SIZES:
                N=33*n
                shape=N if wanted=='N' else N*math.log2(N)
                points.extend((N,7*shape) for _ in range(3))
            fits={name:review.fit(points,name) for name in review.MODELS}
            self.assertEqual(min(review.MODELS,key=lambda name:fits[name][1]),wanted)
            self.assertAlmostEqual(fits[wanted][0],7,places=12)
            self.assertLess(fits[wanted][1],1e-14)
            self.assertGreater(fits['(1)'][1],.1)

    def test_through_origin_fit_and_units_are_independently_known(self):
        points=[(1,2),(2,5)]
        coefficient,rms,sse=review.fit(points,'N')
        self.assertAlmostEqual(coefficient,12/5)
        self.assertAlmostEqual(sse,1/5)
        self.assertAlmostEqual(rms,math.sqrt(1/10)/(7/2))
        scaled=review.fit([(n,t*10**9) for n,t in points],'N')
        self.assertAlmostEqual(scaled[0]/10**9,coefficient)
        self.assertAlmostEqual(scaled[1],rms)
        self.assertAlmostEqual(scaled[2]/10**18,sse)

    def test_coefficients_compare_only_when_bases_match(self):
        reference=dict(selected_model='NlgN',cpu_coefficient_ns=10,manual_coefficient_ns=20,cpu_normalized_rms=.2)
        candidate=dict(selected_model='NlgN',cpu_coefficient_ns=5,manual_coefficient_ns=15,cpu_normalized_rms=.1)
        same=dict(coefficient_comparison='same_model',cpu_coefficient_prefix_over_reference='.5',
                  manual_coefficient_prefix_over_reference='.75',reference_cpu_rms='.2',prefix_cpu_rms='.1')
        review.check_comparison(same,candidate,reference)
        different=dict(same,coefficient_comparison='different_models_not_comparable',
                       cpu_coefficient_prefix_over_reference='',manual_coefficient_prefix_over_reference='')
        candidate['selected_model']='N';review.check_comparison(different,candidate,reference)
        for field,value in (('coefficient_comparison','same_model'),('cpu_coefficient_prefix_over_reference','.5'),
                            ('manual_coefficient_prefix_over_reference','0'),('reference_cpu_rms','.4')):
            bad=dict(different,**{field:value})
            with self.subTest(field=field),self.assertRaises(AssertionError):review.check_comparison(bad,candidate,reference)
        candidate['selected_model']='NlgN'
        with self.assertRaises(AssertionError):review.check_comparison(different,candidate,reference)

    def test_six_call_pairing_keeps_losses_and_distinct_even_medians(self):
        candidate=[2,3,7,25,45,120];reference=[1,4,10,20,50,100]
        result=review.paired_statistics(candidate,reference)
        self.assertEqual(result,dict(paired=Q(21,20),separate=Q(16,15),minimum=Q(7,10),maximum=Q(2),
                                     wins=3,ties=0,losses=3))
        ties=review.paired_statistics(candidate,candidate)
        self.assertEqual((ties['wins'],ties['ties'],ties['losses']),(0,6,0))
        self.assertEqual((ties['paired'],ties['separate']),(Q(1),Q(1)))
        for policy in (0,1):
            for value in (0,-1,True,2.0):
                rows=[list(candidate),list(reference)];rows[policy][0]=value
                with self.subTest(policy=policy,value=value),self.assertRaises(AssertionError):review.paired_statistics(*rows)
        with self.assertRaises(AssertionError):review.paired_statistics(candidate[:-1],reference)

    def test_endpoint_matrix_keeps_both_ranges_orders_clocks_and_exact_halves(self):
        medians,fingerprints=endpoint_fixture();rows=review.endpoint_rows(medians,fingerprints)
        self.assertEqual((len(medians),len(fingerprints),len(rows)),(528,66,48))
        self.assertEqual({(r['family'],r['graph_seed'],r['size_order'],r['clock'],r['smallest_n']) for r in rows},
                         {(f,g,o,c,n) for f in review.FAMILIES for g in review.GRAPHS for o in review.ORDERS
                          for c in review.CLOCKS for n in (1024,16384)})
        for row in rows:
            f,g,o,c,lo=row['family'],row['graph_seed'],row['size_order'],row['clock'],row['smallest_n'];hi=1048576
            self.assertEqual(row['observations_per_endpoint'],6)
            self.assertEqual(row['smallest_N'],lo+row['smallest_m'])
            self.assertEqual(row['largest_N'],hi+row['largest_m'])
            rates={p:[medians[(f,g,o,p,c,n)]/fingerprints[(f,g,n)][1] for n in (lo,hi)] for p in review.POLICIES}
            low=medians[(f,g,o,'prefix',c,lo)]/medians[(f,g,o,'reference',c,lo)]
            high=medians[(f,g,o,'prefix',c,hi)]/medians[(f,g,o,'reference',c,hi)]
            expected=dict(ratio_of_separate_medians_low=low,ratio_of_separate_medians_high=high,
                          relative_normalized_growth=high/low,high_ratio_over_low_ratio=high/low)
            for p in review.POLICIES:
                expected[p+'_low_ns_per_N'],expected[p+'_high_ns_per_N']=rates[p]
                expected[p+'_normalized_growth']=rates[p][1]/rates[p][0]
            for name,value in expected.items():
                self.assertEqual(Q(row[name+'_exact_numerator'],row[name+'_exact_denominator']),value)
                self.assertEqual(row[name],float(value))

    def test_constant_normalized_rates_do_not_imply_a_speed_crossover(self):
        medians,fingerprints=endpoint_fixture(linear=True)
        for row in review.endpoint_rows(medians,fingerprints):
            self.assertEqual(row['reference_normalized_growth'],1)
            self.assertEqual(row['prefix_normalized_growth'],1)
            self.assertEqual(row['relative_normalized_growth'],1)
            self.assertEqual(row['ratio_of_separate_medians_low'],2/3)
            self.assertEqual(row['ratio_of_separate_medians_high'],2/3)

    def test_endpoint_missing_extra_bad_scalar_and_normalization_fail(self):
        for mutation in ('missing','extra','float','zero','negative','bad-N','bad-m','missing-fingerprint'):
            medians,fingerprints=endpoint_fixture();k=next(iter(medians));fk=next(iter(fingerprints))
            if mutation=='missing':medians.pop(k)
            elif mutation=='extra':medians[(*k[:-1],1234)]=Q(1)
            elif mutation=='float':medians[k]=float(medians[k])
            elif mutation=='zero':medians[k]=Q(0)
            elif mutation=='negative':medians[k]=Q(-1)
            elif mutation=='missing-fingerprint':fingerprints.pop(fk)
            else:
                m,N,a,b=fingerprints[fk]
                fingerprints[fk]=(m+1,N+1,a,b) if mutation=='bad-m' else (m,N+1,a,b)
            with self.subTest(mutation=mutation),self.assertRaises((AssertionError,KeyError)):
                review.endpoint_rows(medians,fingerprints)

    def test_strict_json_csv_and_bound_file_drift(self):
        self.assertEqual(review.strict_json('{"x":1}'),{'x':1})
        for text in ('{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}'):
            with self.assertRaises(ValueError):review.strict_json(text)
        self.assertEqual(review.csv_rows('a,b\n1,2\n'),[{'a':'1','b':'2'}])
        for text in ('a,a\n1,1\n','a,b\n1\n','a,b\n1,2,3\n',''):
            with self.assertRaises(AssertionError):review.csv_rows(text)
        review.bound.clear()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'input';path.write_text('first')
            self.assertEqual(review.read(path),'first');saved=dict(review.bound)
            review.recheck(saved);path.write_text('second')
            with self.assertRaises(AssertionError):review.read(path)
            with self.assertRaises(AssertionError):review.recheck(saved)
        review.bound.clear()


if __name__=='__main__':unittest.main()
