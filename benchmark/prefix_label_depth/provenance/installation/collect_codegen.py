#!/usr/bin/env python3
"""Collect ten actual disassemblies serially through the frozen owned runner."""
import importlib.util
from pathlib import Path

ROOT = Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
HERE = ROOT/'benchmark/prefix_label_depth'
BUILD = ROOT/'.build/prefix-label-depth/build01/build.json'
OUT = ROOT/'benchmark/results/prefix-label-depth-2026-10-16/codegen01'
spec = importlib.util.spec_from_file_location('prefix_codegen_gate', HERE/'correctness.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
runner = gate.runner
build, bound = runner.check_build(BUILD)
runner.add(bound, Path(__file__))
runner.add(bound, HERE/'correctness.py')
runner.add(bound, gate.OBJDUMP)
OUT.mkdir(parents=True, exist_ok=False)
record = dict(schema='kkt_prefix_codegen_collection_v1', validation='running',
              build_record=str(BUILD), build_record_sha256=runner.sha(BUILD),
              variants={}, bound_sha256=bound)
try:
    for name in gate.CODEGEN_VARIANTS:
        variant = build['variants'][name]
        obj = BUILD.parent/name/'verifier_v2.o'
        binary = Path(variant['binary'])
        item = dict(object=str(obj), object_sha256=runner.sha(obj),
                    binary=str(binary), binary_sha256=runner.sha(binary))
        for kind, artifact in (('object', obj), ('binary', binary)):
            label = name+'-'+kind
            receipt = runner.base.run_owned(gate.ARCH+[gate.OBJDUMP]+gate.CODEGEN_FLAGS+[str(artifact)],
                                            OUT, label, timeout=60, rss_cap=4*1024**3)
            item[kind+'_receipt'] = str(OUT/(label+'.json'))
            for suffix in ('.json', '.stdout', '.stderr'):
                runner.add(bound, OUT/(label+suffix))
            runner.require((OUT/(label+'.stderr')).read_bytes() == b'', 'objdump diagnostic')
            runner.require((OUT/(label+'.stdout')).stat().st_size > 0, 'empty disassembly')
            print(label, flush=True)
        record['variants'][name] = item
    runner.base.recheck(bound)
    record['validation'] = 'pass'
except BaseException as error:
    record.update(validation='failed', error=repr(error))
    raise
finally:
    record['native_process_may_still_be_running'] = runner.base._launch_blocked
    runner.write(OUT/'collection.json', record)
