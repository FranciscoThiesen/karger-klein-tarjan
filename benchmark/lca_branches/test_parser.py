"""Prepared pure parser tests. Do not import or execute during native timing."""
import copy
import json
import unittest
import parser as subject


CASE = dict(family='leaf_hierarchy4',n=1024,graph_seed=19000013,sampling_seed=3001)


def fixture(observer=True):
    work = dict.fromkeys(subject.WORK_FIELDS,0)
    work.update(lca_calls=1,lca_vertices=3,lca_euler_entries=5,lca_sparse_cells=15,lca_queries=3)
    raw = []
    for repetition in (0,1):
        raw.append(dict(schema='kkt_scaling_diagnostic_v1',validation='pass',**CASE,m=32768,
            input_fingerprint=123,topology_fingerprint=456,repetition=repetition,warmup=repetition == 0,
            wall_ns=10,cpu_ns=9,utc_start_ns=100,utc_end_ns=110,phase_total_ns=0,
            peak_live_usable_bytes=0,returned_live_usable_bytes=0,work=copy.deepcopy(work),work_proxy=1234,
            phases={name:dict.fromkeys(subject.PHASE_FIELDS,0) for name in subject.PHASES}))
    buckets = []
    for index in range(32):
        b = dict(vertex_log2=index,**dict.fromkeys(subject.SCALARS,0))
        b.update({name:[0]*(32 if name == 'middle_levels' else 3) for name in subject.ARRAYS})
        buckets.append(b)
    if observer:
        buckets[1].update(builds=2,vertices=6,euler_entries=10,sparse_cells=30,
            queries=[2,2,2],query_weighted_vertices=[6,6,6],query_weighted_euler_entries=[10,10,10],
            query_weighted_sparse_cells=[30,30,30],middle_levels=[2]+[0]*31)
    sidecar = dict(schema='kkt_lca_branch_sidecar_v1',validation='observed',aggregation='whole_invocation',
        solver_calls=2,warmups=1,repetitions=1,includes_warmup=True,timing_usable=False,**CASE,buckets=buckets)
    return raw+[sidecar],copy.deepcopy(raw)


def encode(rows):
    return ''.join(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n' for row in rows)


class ParserTests(unittest.TestCase):
    def reject_mutation(self, mutation, observer=True):
        values,expected = fixture(observer)
        mutation(values)
        with self.assertRaises(ValueError): subject.parse(encode(values),CASE,expected,observer)

    def test_positive_and_exact_summary(self):
        values,expected = fixture()
        raw,sidecar,summary = subject.parse(encode(values),CASE,expected,True)
        self.assertEqual(raw,values[:2]); self.assertEqual(sidecar,values[2])
        self.assertEqual(summary['totals']['builds'],2)
        self.assertEqual(summary['total_queries'],6)
        self.assertEqual(summary['branch_fractions'],['1/3']*3)
        self.assertEqual(summary['by_vertex_log2'][1]['query_weighted_mean_vertices'],['3']*3)
        self.assertEqual(summary['by_vertex_log2'][0]['query_weighted_mean_vertices'],[None]*3)
        self.assertFalse(summary['timing_usable'])
        self.assertEqual(len(subject.WORK_FIELDS),65)

    def test_macro_off_has_zero_counts_and_undefined_fractions(self):
        values,expected = fixture(False)
        _,_,summary = subject.parse(encode(values),CASE,expected,False)
        self.assertEqual(summary['total_queries'],0)
        self.assertEqual(summary['branch_fractions'],[None]*3)
        self.reject_mutation(lambda rows: rows[2]['buckets'][1].update(builds=1),False)

    def test_stdout_cardinality_and_termination(self):
        values,expected = fixture(); text = encode(values)
        for bad in (text[:-1],text+'\n',text+encode(values[:1]),encode(values[:2]),'\n'+text,'x'*1048577+'\n'):
            with self.subTest(length=len(bad)),self.assertRaises(ValueError):
                subject.parse(bad,CASE,expected,True)

    def test_duplicate_json_and_nonfinite(self):
        values,expected = fixture(); text = encode(values)
        duplicate = text.replace('{"schema":','{"schema":"duplicate","schema":',1)
        nonfinite = text.replace('"wall_ns":10','"wall_ns":NaN',1)
        for bad in (duplicate,nonfinite):
            with self.assertRaises(ValueError): subject.parse(bad,CASE,expected,True)

    def test_raw_types_identity_scope_and_profile(self):
        mutations = [
            lambda r:r[0].update(extra=1), lambda r:r[0].pop('cpu_ns'),
            lambda r:r[0].update(n=True),lambda r:r[0].update(wall_ns=10.0),
            lambda r:r[0].update(cpu_ns=0),lambda r:r[0].update(utc_end_ns=99),
            lambda r:r[0].update(warmup=1),lambda r:r[1].update(repetition=0),
            lambda r:r[0].update(m=1),lambda r:r[0].update(input_fingerprint=124),
            lambda r:r[0].update(validation='failed'),lambda r:r[0].update(work_proxy=1),
            lambda r:r[0]['work'].update(kkt_calls=1),lambda r:r[0]['work'].update(lca_calls=True),
            lambda r:r[0]['work'].update(lca_calls=-1),lambda r:r[0]['work'].update(lca_calls=1<<64),
            lambda r:r[0]['work'].update(unknown=0),lambda r:r[0]['work'].pop('kkt_calls'),
            lambda r:r[0].update(phase_total_ns=1),
            lambda r:r[0]['phases']['api'].update(calls=1),
            lambda r:r[0]['phases']['api'].update(calls=False),
            lambda r:r[0]['phases'].pop('api'),
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutation): self.reject_mutation(mutation)

    def test_sidecar_scope_and_types(self):
        changes = [('validation','pass'),('aggregation','one_call'),('solver_calls',1),
                   ('solver_calls',2.0),('warmups',True),('repetitions',2),('includes_warmup',1),
                   ('timing_usable',0),('timing_usable',True),('sampling_seed',7),('n',True)]
        for name,value in changes:
            with self.subTest(name=name,value=value):
                self.reject_mutation(lambda r,n=name,v=value:r[2].update({n:v}))
        self.reject_mutation(lambda r:r[2].update(extra=0))
        self.reject_mutation(lambda r:r[2]['buckets'].pop())
        self.reject_mutation(lambda r:r[2]['buckets'].append(copy.deepcopy(r[2]['buckets'][0])))
        self.reject_mutation(lambda r:r[2]['buckets'][1].update(vertex_log2=0))
        self.reject_mutation(lambda r:r[2]['buckets'][1].update(vertex_log2=True))

    def test_bucket_scalar_array_and_reconciliation(self):
        mutations = [
            lambda b:b.update(builds=True),lambda b:b.update(builds=-1),
            lambda b:b.update(sparse_cells=1<<64),lambda b:b.update(extra=0),
            lambda b:b['queries'].pop(),lambda b:b['middle_levels'].append(0),
            lambda b:b.update(queries=[2,2,True]),lambda b:b.update(queries=[2,2,2.0]),
            lambda b:b.update(vertices=100),lambda b:b.update(euler_entries=9),
            lambda b:b.update(sparse_cells=0),lambda b:b.update(sparse_cells=100000),
            lambda b:b.update(query_weighted_vertices=[6,6,7]),
            lambda b:b.update(query_weighted_euler_entries=[10,10,9]),
            lambda b:b.update(query_weighted_sparse_cells=[30,30,0]),
            lambda b:b.update(middle_levels=[1]+[0]*31),
            lambda b:b.update(middle_levels=[1]+[0]*30+[1]),
        ]
        for mutation in mutations:
            with self.subTest(mutation=mutation): self.reject_mutation(lambda r,m=mutation:m(r[2]['buckets'][1]))
        # Locally valid structure summaries must still agree with both raw work rows.
        self.reject_mutation(lambda r:r[2]['buckets'][1].update(sparse_cells=31))
        def extra_query(rows):
            b=rows[2]['buckets'][1]
            b['queries'][0]+=1; b['query_weighted_vertices'][0]+=3
            b['query_weighted_euler_entries'][0]+=5; b['query_weighted_sparse_cells'][0]+=15
        self.reject_mutation(extra_query)
        def missing_build(rows):
            b=rows[2]['buckets'][1]
            b.update(builds=0,vertices=0,euler_entries=0,sparse_cells=0)
        self.reject_mutation(missing_build)
        def outside_int(rows):
            b=copy.deepcopy(rows[2]['buckets'][1]); b['vertex_log2']=31;rows[2]['buckets'][31]=b
        self.reject_mutation(outside_int)

    def test_expected_rows_are_validated_and_both_joined(self):
        values,expected=fixture()
        expected[1]['work']['lca_queries']=4
        with self.assertRaises(ValueError): subject.parse(encode(values),CASE,expected,True)
        values,expected=fixture();expected[1]['input_fingerprint']=999
        with self.assertRaises(ValueError): subject.parse(encode(values),CASE,expected,True)
        values,expected=fixture()
        with self.assertRaises(ValueError): subject.parse(encode(values),CASE,expected[:1],True)
        with self.assertRaises(ValueError): subject.parse(encode(values),dict(CASE,n=2048),expected,True)
        with self.assertRaises(ValueError): subject.parse(encode(values),CASE,expected,1)

    def test_focused_gate(self):
        valid=('PASS lca_branch_focused trees=300 empty_query_cases=2 pairs_per_policy=740040 '
               'policies=3 negatives=42 levels_mask=511 same=1 adjacent=1 middle=740038 partial_tail=1\n')
        self.assertEqual(subject.check_focused(valid,'')['pairs_per_policy'],740040)
        for bad in (valid[:-1],valid.replace('negatives=42','negatives=41'),valid.replace('same=1','same=0'),
                    valid.replace('middle=740038','middle=740037'),valid.replace('partial_tail=1','partial_tail=740041'),
                    valid+'extra\n'):
            with self.assertRaises(ValueError): subject.check_focused(bad,'')
        with self.assertRaises(ValueError): subject.check_focused(valid,'sanitizer error\n')


if __name__ == '__main__':
    unittest.main()
