import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('larger_report_arithmetic',Path(__file__).with_name('analyze.py'))
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


def fixture():
    rows=[]
    index=0
    for kind in ('work','reference'):
        for family in ('leaf_hierarchy4','leaf_shuffled4','gnm_random'):
            for seed in (19000013,19000043):
                for order in (('feasibility',) if kind=='work' else ('ascending','descending')):
                    for n in (2**20,2**21,2**22):
                        m=n*(16 if family=='gnm_random' else 32)
                        for rep in range(4):
                            rows.append(dict(kind=kind,family=family,n=n,m=m,graph_seed=seed,
                              sampling_seed=3001,order=order,case_index=index,repetition=rep,
                              warmup=rep==0,input_fingerprint=n+seed,topology_fingerprint=n,
                              wall_ns=(n+m)*(1000 if rep==0 else rep),
                              cpu_ns=(n+m)*(2000 if rep==0 else rep*3),
                              work={f'counter{i}':i*(n+m) for i in range(65)}))
                        index+=1
    return rows


class Arithmetic(unittest.TestCase):
    def test_full_matrix_and_linear_growth(self):
        out=a.tables(fixture())
        self.assertEqual({k:len(v) for k,v in out.items()},dict(plain_raw=144,cases=72,adjacent_growth=48,endpoint_growth=24,work_counters=1170))
        self.assertTrue(all(r['time_per_N_ratio']==1 for r in out['adjacent_growth']+out['endpoint_growth']))
        self.assertTrue(all(r['median_ns_per_N']==(2 if r['clock']=='wall_ns' else 6) for r in out['cases']))
        self.assertTrue(all(r['value_per_N']==int(r['counter'][7:]) for r in out['work_counters']))

    def test_nonlinear_growth_and_warmup_exclusion(self):
        rows=fixture()
        for row in rows:
            if row['kind']=='reference' and not row['warmup']:
                row['wall_ns']*=row['n']//2**20
        out=a.tables(rows)
        self.assertTrue(all(r['time_per_N_ratio']==(2 if r['clock']=='wall_ns' else 1) for r in out['adjacent_growth']))
        self.assertTrue(all(r['time_per_N_ratio']==(4 if r['clock']=='wall_ns' else 1) for r in out['endpoint_growth']))
        self.assertEqual(sum(r['warmup'] for r in out['plain_raw']),36)

    def test_incomplete_or_unstable_work_rejected(self):
        with self.assertRaises(RuntimeError):a.tables(fixture()[:-1])
        rows=fixture();rows[0]['work']['counter0']=1
        with self.assertRaises(RuntimeError):a.tables(rows)


if __name__=='__main__':unittest.main()
