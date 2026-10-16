"""Pure tests executable without installing or importing any experiment runner."""
import copy
import unittest
import contract


class ContractTests(unittest.TestCase):
    def stats(self,V=16):
        result=dict.fromkeys(contract.WORK_FIELDS,0)
        result.update(lca_calls=int(V>0),lca_vertices=V,lca_euler_entries=max(0,2*V-1),lca_queries=50,
                      initialized_slots=100,lca_block_scan_visits=31)
        return result

    def candidate(self,baseline):
        result=dict(baseline)
        for name in contract.CHANGED_FIELDS:result[name]+=contract.expected_delta(name,baseline)
        return result

    def test_exact_63_and_three_two_vertex_charges_including_zero(self):
        for V in (0,1,31,100000):
            baseline=self.stats(V);candidate=self.candidate(baseline)
            self.assertEqual(contract.compare(baseline,candidate),V)
            self.assertEqual(contract.equal_work(dict(old_parent=baseline,reference=baseline,prefix=candidate)),V)
            self.assertEqual(candidate['initialized_slots']-baseline['initialized_slots'],3*V)
            self.assertEqual(candidate['lca_block_scan_visits']-baseline['lca_block_scan_visits'],2*V)

    def test_rejects_missing_either_charge_other_field_and_invalid_types(self):
        baseline=self.stats();candidate=self.candidate(baseline)
        for field in contract.WORK_FIELDS:
            altered=dict(candidate);altered[field]+=1
            with self.subTest(field=field),self.assertRaises(RuntimeError):contract.compare(baseline,altered)
        for value in (-1,True,1.0,2**64):
            altered=dict(candidate);altered['lca_calls']=value
            with self.subTest(value=value),self.assertRaises(RuntimeError):contract.compare(baseline,altered)
        altered=dict(candidate);altered.pop('lca_queries')
        with self.assertRaises(RuntimeError):contract.compare(baseline,altered)
        altered=dict(candidate);altered['new_counter']=0
        with self.assertRaises(RuntimeError):contract.compare(baseline,altered)

    def test_parent_control_and_policy_matrix_are_exact(self):
        baseline=self.stats();rows=dict(old_parent=baseline,reference=baseline,prefix=self.candidate(baseline))
        for mutation in ('old','old-boolean','missing','extra'):
            bad=copy.deepcopy(rows)
            if mutation=='old':bad['old_parent']['lca_calls']+=1
            elif mutation=='old-boolean':bad['old_parent']['kkt_calls']=False
            elif mutation=='missing':bad.pop('old_parent')
            else:bad['unexpected']=dict(baseline)
            with self.subTest(mutation=mutation),self.assertRaises(RuntimeError):contract.equal_work(bad)

    def test_parent_flags_shared_and_prefix_verifier_only(self):
        variants={'reference':[],'work':['-DKKT_ENABLE_WORK_STATS'],'phase':['-DKKT_ENABLE_PHASE_STATS']}
        for parent in ('composed',):
            for policy in ('old_parent','reference','prefix'):
                for kind in variants:
                    for source in ('kkt/kkt.cpp','verifier/verifier_v2.cpp','lca/lca.cpp','test/main.cpp'):
                        flags=contract.defines(parent,policy,kind,source,variants)
                        self.assertIn(contract.DEPTH,flags)
                        self.assertEqual(contract.PACKED in flags,source=='kkt/kkt.cpp')
                        self.assertEqual(contract.COMPOSED in flags,parent=='composed' and source=='kkt/kkt.cpp')
                        self.assertEqual(contract.PREFIX in flags,policy=='prefix' and source=='verifier/verifier_v2.cpp')
        self.assertEqual(variants['reference'],[])
        for parent in ('',None,'packed','active','UNRESOLVED_PACKED_OR_COMPOSED'):
            with self.assertRaises(RuntimeError):contract.defines(parent,'reference','work','kkt/kkt.cpp',variants)

    def test_phase_lca_build_entries_double_without_changing_other_calls(self):
        for calls in (0,1,23):
            reference=[dict(phases=dict(lca_build=dict(calls=calls),queries=dict(calls=7))) for _ in range(4)]
            candidate=[dict(phases=dict(lca_build=dict(calls=2*calls),queries=dict(calls=7))) for _ in range(4)]
            rows=dict(reference=reference,prefix=candidate);contract.phase_counts(rows)
            for change in ('lca','other','boolean','missing-policy','missing-repetition'):
                bad=copy.deepcopy(rows)
                if change=='lca':bad['prefix'][0]['phases']['lca_build']['calls']+=1
                elif change=='other':bad['prefix'][0]['phases']['queries']['calls']+=1
                elif change=='boolean':bad['prefix'][0]['phases']['lca_build']['calls']=False
                elif change=='missing-policy':bad.pop('reference')
                else:bad['prefix'].pop()
                with self.subTest(calls=calls,change=change),self.assertRaises(RuntimeError):contract.phase_counts(bad)


if __name__=='__main__':unittest.main()
