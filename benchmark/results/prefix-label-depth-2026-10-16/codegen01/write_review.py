"""Bind completed manual observations; this launches no native commands."""
import importlib.util
from pathlib import Path

ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('prefix_review_gate', ROOT/'benchmark/prefix_label_depth/correctness.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
build_path = ROOT/'.build/prefix-label-depth/build01/build.json'
build, build_bound = gate.runner.check_build(build_path)
checks = {'old_depth_body_preserved': 'The frozen original depth header is '
                             'byte-identical to the production header; the new '
                             'helper contains that old helper as its reference '
                             'member without changing its implementation.',
 'both_verifier_overloads_select_policy': 'Both actual native verifier '
                                          'overloads unconditionally construct '
                                          'reference depth state and then '
                                          'labels; their linked query paths '
                                          'contain two record loads and a '
                                          'bounded bit-rank sequence.',
 'composed_parent_kkt_preserved': 'All reference and prefix KKT object hashes '
                                  'agree within each native, work and phase '
                                  'profile; the old-parent controls reuse the '
                                  'same composed KKT objects.',
 'controls_no_prefix_dispatch': 'Neither native old-parent, fresh reference '
                                'nor phase reference object or final linked '
                                'disassembly contains any prefix-label helper '
                                'dispatch or symbols.',
 'retained_depth_constructor_unconditional': 'Native depth constructor calls '
                                             'at1710 and3434 precede '
                                             'prepare_labels calls at1734 '
                                             'and3458. Phase constructors '
                                             'likewise precede label '
                                             'construction; no eligibility '
                                             'branch skips the reference '
                                             'build.',
 'two_label_traversals_and_scratch_lifetime': 'prepare_labels calls '
                                              'leaf_weights then encode and '
                                              'deletes the weights scratch '
                                              'before returning; the phase '
                                              'build likewise frees scratch '
                                              'before the closing phase clock '
                                              'and restoration.',
 'whole_helper_eligibility_and_overflow_fallback': 'Encoding sets the shared '
                                                   'eligibility byte false at '
                                                   'width65, checks used and '
                                                   'remaining width before '
                                                   'append shifts, and both '
                                                   'query overloads branch to '
                                                   'the retained depth query '
                                                   'when false.',
 'word_query_xor_prefix_and_boundary_rank': 'Both native linked query '
                                            'sequences load two labels, XOR '
                                            'their codes, use CLZ with zero '
                                            'and first-bit handling, intersect '
                                            'both boundaries and mask, then '
                                            'CNT and horizontal sum.',
 'single_query_charge_in_each_mode': 'Source returns through the retained '
                                     'query before the eligible-path '
                                     'lca_queries increment, so either mode '
                                     'charges exactly once; the old depth '
                                     'source remains unchanged.',
 'exact_three_two_vertex_work_charges': 'Source inspection finds only '
                                        'initialization of3V scalar fields and '
                                        'one scan increment per vertex in each '
                                        'of two traversals; no additional '
                                        'helper or query charge is introduced.',
 'two_sequential_lca_build_phase_entries': 'Actual phase construction calls '
                                           'retained depth first, then '
                                           'prepare_labels, whose scope enters '
                                           'phase11, increments calls, '
                                           'encloses both traversals and '
                                           'scratch destruction, and restores '
                                           'its previous phase.'}
bound = {}
gate.add(bound, build_path)
variants = {}
for name in gate.CODEGEN_VARIANTS:
    obj = build_path.parent/name/'verifier_v2.o'
    binary = Path(build['variants'][name]['binary'])
    value = dict(object=str(obj), object_sha256=gate.sha(obj), binary=str(binary), binary_sha256=gate.sha(binary))
    for kind, target in (('object', obj), ('binary', binary)):
        receipt = HERE/(name+'-'+kind+'.json')
        value[kind+'_receipt'] = str(receipt)
        command = gate.ARCH+[gate.OBJDUMP]+gate.CODEGEN_FLAGS+[str(target)]
        saved = gate.runner.check_receipt(receipt, command, bound)
        gate.add(bound, receipt.with_suffix('.stdout'), saved['stdout_sha256'])
        gate.add(bound, receipt.with_suffix('.stderr'), saved['stderr_sha256'])
        gate.add(bound, target)
    variants[name] = value
notes = {}
for key, filename, reviewer in (('notes', 'ROOT_REVIEW.md', 'root'),
                                 ('independent_review', 'INDEPENDENT_REVIEW.md', 'packed_review')):
    path = HERE/filename
    gate.require(path.is_file(), 'Manual review has not completed: '+filename)
    gate.add(bound, path)
    notes[key] = dict(path=str(path), sha256=gate.sha(path), reviewer=reviewer)
gate.add(bound, gate.OBJDUMP)
for name in ('ROOT_SOURCE_CHECKS.json', 'INDEPENDENT_INSTRUCTION_SOURCE_PROOF.json', 'collection.json', 'write_review.py'):
    gate.add(bound, HERE/name)
record = dict(schema='kkt_prefix_codegen_review_v1', validation='pass',
              build_record=str(build_path), build_record_sha256=gate.sha(build_path),
              parent_revision=gate.runner.REVISION, parent_policy=gate.runner.PARENT_POLICY,
              source_sha256=build['source_sha256'], checks=checks, variants=variants,
              bound_sha256=bound, **notes)
path = HERE/'review.json'
gate.require(not path.exists(), 'Never overwrite a completed review')
gate.runner.write(path, record)
gate.check_dispatch_review(path, build_path, build, build_bound)
print('PASS independently reviewed prefix source/codegen bindings')
