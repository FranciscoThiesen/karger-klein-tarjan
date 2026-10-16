"""Synthetic arithmetic/output tests; no native jobs or experiment imports."""
import copy
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import analyze
from test_parser import fixture,encode


def records():
    result=[]
    for family in analyze.FAMILIES:
        for n in analyze.SIZES:
            for seed in analyze.SEEDS:
                values,_=fixture()
                case=dict(family=family,n=n,graph_seed=seed,sampling_seed=3001)
                for value in values:value.update(case)
                for value in values[:2]:value['m']=n*(16 if family=='gnm_random' else 32)
                result.append(dict(raw=values[:2],sidecar=values[2]))
    return result


def reconcile(record):
    buckets=record['sidecar']['buckets']
    for raw in record['raw']:
        for name,field in (('builds','lca_calls'),('vertices','lca_vertices'),('euler_entries','lca_euler_entries'),('sparse_cells','lca_sparse_cells')):
            total=sum(b[name] for b in buckets);assert total%2==0;raw['work'][field]=total//2
        total=sum(sum(b['queries']) for b in buckets);assert total%2==0;raw['work']['lca_queries']=total//2


class AnalysisTests(unittest.TestCase):
    def test_complete_matrices_normalization_and_zero_bins(self):
        tables=analyze.build_tables(records())
        self.assertEqual({k:len(v) for k,v in tables.items()},dict(inputs=24,branches=72,buckets=768,middle_levels=768,interval_changes=18,endpoint_changes=12))
        first=tables['inputs'][0];self.assertEqual((first['n'],first['m'],first['N']),(1024,32768,33792))
        self.assertEqual(first['normalization_input_units'],67584)
        self.assertEqual(first['queries_per_call_per_N'],'1/11264')
        self.assertEqual([first[b+'_share'] for b in analyze.BRANCHES],['1/3']*3)
        self.assertEqual(first['query_weighted_mean_vertices'],'3')
        self.assertEqual(sum(r['queries'] for r in tables['middle_levels'][:32]),2)
        self.assertEqual([r['middle_level'] for r in tables['middle_levels'][:32]],list(range(32)))
        zero=tables['buckets'][0];self.assertEqual(zero['queries'],0)
        self.assertIsNone(zero['same_share']);self.assertIsNone(zero['query_weighted_mean_vertices'])
        self.assertEqual(zero['share_of_input_queries'],'0')
        self.assertFalse(any('wall' in name or 'cpu' in name for rows in tables.values() for row in rows for name in row))

    def test_weights_are_aggregated_before_dividing(self):
        inputs=records();r=inputs[0];b=r['sidecar']['buckets'][2]
        b.update(builds=2,vertices=14,euler_entries=26,sparse_cells=78,queries=[4,0,0],
            query_weighted_vertices=[28,0,0],query_weighted_euler_entries=[52,0,0],query_weighted_sparse_cells=[156,0,0])
        reconcile(r)
        row=analyze.build_tables(inputs)['inputs'][0]
        self.assertEqual(row['queries'],10)
        self.assertEqual(row['query_weighted_mean_vertices'],'23/5')
        self.assertEqual(row['same_query_weighted_mean_vertices'],'17/3')
        self.assertEqual(row['same_share'],'3/5')
        self.assertEqual(row['vertices_per_build'],'5')
        self.assertNotEqual(row['query_weighted_mean_vertices'],row['vertices_per_build'])

    def test_zero_query_input_preserves_constructions_and_undefined_means(self):
        inputs=records();r=inputs[0]
        for b in r['sidecar']['buckets']:
            for name in ('queries','query_weighted_vertices','query_weighted_euler_entries','query_weighted_sparse_cells','middle_levels'):
                b[name]=[0]*len(b[name])
        reconcile(r);tables=analyze.build_tables(inputs);row=tables['inputs'][0]
        self.assertEqual(row['builds'],2);self.assertEqual(row['queries_per_call_per_N'],'0')
        self.assertIsNone(row['middle_share']);self.assertIsNone(row['query_weighted_mean_sparse_cells'])
        self.assertEqual(row['vertices_per_build'],'3')
        self.assertIsNone(tables['endpoint_changes'][0]['branch_total_variation'])
        self.assertTrue(all(r['share_of_middle_queries'] is None for r in tables['middle_levels'][:32]))

    def test_mixture_and_table_dimension_changes_are_distinct(self):
        inputs=records()
        for r in inputs:
            if r['raw'][0]['n']!=1048576:continue
            old=r['sidecar']['buckets'][1];new=r['sidecar']['buckets'][3]
            for name in analyze.SCALARS:old[name]=0
            for name in ('queries','query_weighted_vertices','query_weighted_euler_entries','query_weighted_sparse_cells','middle_levels'):old[name]=[0]*len(old[name])
            new.update(builds=2,vertices=30,euler_entries=58,sparse_cells=174,queries=[2,2,2],
                query_weighted_vertices=[30]*3,query_weighted_euler_entries=[58]*3,
                query_weighted_sparse_cells=[174]*3,middle_levels=[2]+[0]*31)
            reconcile(r)
        tables=analyze.build_tables(inputs)
        endpoint=tables['endpoint_changes'][1]
        self.assertEqual((endpoint['start_n'],endpoint['end_n']),(16384,1048576))
        self.assertEqual(endpoint['branch_total_variation'],'0')
        self.assertEqual(endpoint['query_weighted_mean_vertices_ratio'],'5')
        self.assertEqual(endpoint['query_weighted_mean_sparse_cells_ratio'],'29/5')
        self.assertEqual(endpoint['queries_per_call_per_N_ratio'],'1/64')
        r=next(r for r in inputs if (r['raw'][0]['family'],r['raw'][0]['graph_seed'],r['raw'][0]['n'])==('leaf_hierarchy4',19000013,16384))
        b=r['sidecar']['buckets'][1]
        b.update(queries=[4,2,0],query_weighted_vertices=[12,6,0],query_weighted_euler_entries=[20,10,0],
                 query_weighted_sparse_cells=[60,30,0],middle_levels=[0]*32)
        changed=analyze.build_tables(inputs)['endpoint_changes'][1]
        self.assertEqual(changed['same_share_change'],'-1/3');self.assertEqual(changed['middle_share_change'],'1/3')
        self.assertEqual(changed['branch_total_variation'],'1/3')

    def test_reject_incomplete_duplicate_counter_and_two_call_drift(self):
        changes=(lambda v:v.pop(),lambda v:v.__setitem__(1,copy.deepcopy(v[0])),
                 lambda v:v[0]['raw'][1]['work'].update(lca_queries=4),
                 lambda v:v[0]['sidecar']['buckets'][1]['middle_levels'].__setitem__(0,1),
                 lambda v:v[0]['sidecar']['buckets'].pop(),
                 lambda v:v[0]['sidecar'].update(solver_calls=1),
                 lambda v:v[0]['sidecar']['buckets'][1]['queries'].__setitem__(0,True),
                 lambda v:[r['work'].update(lca_queries=4) for r in v[0]['raw']])
        for i,change in enumerate(changes):
            values=records();change(values)
            with self.subTest(i=i),self.assertRaises(ValueError):analyze.build_tables(values)

    def test_mock_checked_load_outputs_provenance_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();capture=root/'capture.json';capture.write_text('{}\n')
            bound={str(capture):analyze.sha(capture)};items=[];sidecars=[]
            folder=root/'native';folder.mkdir()
            for index,r in enumerate(records()):
                label=f'case-{index:02d}';raw=folder/(label+'.stdout');sidecar=folder/(label+'.sidecar.json')
                raw.write_text(encode(r['raw']+[r['sidecar']]));sidecar.write_text(encode([r['sidecar']]))
                bound[str(raw)]=analyze.sha(raw);bound[str(sidecar)]=analyze.sha(sidecar)
                case={k:r['raw'][0][k] for k in ('family','n','graph_seed','sampling_seed')}
                items.append(dict(profile='native',label=label,sidecar=str(sidecar),case=case));sidecars.append(r['sidecar'])
            metadata=dict(captures=items,build_record='/mock/checked/build.json',build_record_sha256='a'*64,accepted_build_sha256='b'*64)
            with mock.patch.object(analyze,'checked_capture',return_value=(metadata,sidecars,bound)) as checked:
                output=root/'analysis';result=analyze.run(capture,output);checked.assert_called_once_with(capture)
                self.assertEqual(result['validation'],'pass');self.assertEqual(len(result['output_sha256']),32)
                self.assertFalse(result['timing_usable'])
                self.assertEqual(json.loads((output/'inputs.json').read_text())[0]['queries_per_call_per_N'],'1/11264')
                for name,digest in result['output_sha256'].items():self.assertEqual(analyze.sha(output/name),digest)
                for index,item in enumerate(items):self.assertEqual((output/'sidecars'/f'{index:02d}.json').read_bytes(),Path(item['sidecar']).read_bytes())
                with self.assertRaises(FileExistsError):analyze.run(capture,output)
                raw=folder/'case-00.stdout';raw.write_text(raw.read_text()+'\n')
                failed=root/'failed'
                with self.assertRaisesRegex(ValueError,'unbound/changed'):analyze.run(capture,failed)
                self.assertEqual(json.loads((failed/'analysis.json').read_text())['validation'],'failed')


if __name__=='__main__':unittest.main()
