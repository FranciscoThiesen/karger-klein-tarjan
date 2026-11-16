#!/usr/bin/env python3
"""Build a separate untimed work-counter companion from a timing build receipt."""
import argparse, hashlib, importlib.util, json, pathlib, subprocess
ROOT=pathlib.Path(__file__).resolve().parents[2]
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--reference',type=pathlib.Path,required=True)
    ap.add_argument('--receipt',type=pathlib.Path,required=True)
    ap.add_argument('--products',type=pathlib.Path,default=ROOT/'.build/all_solver_frontier_trace')
    a=ap.parse_args(); ref=json.loads(a.reference.read_text()); assert ref['status']=='pass'
    flags=ref['builds']['native']['flags']+['-DKKT_ENABLE_WORK_STATS']
    spec=importlib.util.spec_from_file_location('frontier_build',ROOT/'benchmark/all_solver_frontier/build.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.SOURCES=['benchmark/all_solver_frontier/trace.cpp','kkt/kkt.cpp',
      'verifier/verifier_v2.cpp','lca/lca.cpp','union_find/union_find.cpp','kruskal/kruskal.cpp']
    hashes=module.source_manifest(); hashes[str(pathlib.Path(__file__).resolve().relative_to(ROOT))]=sha(__file__)
    a.receipt.mkdir(parents=True,exist_ok=False);a.products.mkdir(parents=True,exist_ok=False)
    manifest={'source_sha256':hashes,'reference_build_sha256':sha(a.reference),
      'timing_eligible':False,'flags':flags,'commands':[],'status':'building'}
    def save(): (a.receipt/'BUILD.json').write_text(json.dumps(manifest,indent=2)+'\n')
    def run(cmd,name):
        out=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True)
        (a.receipt/(name+'.stdout')).write_text(out.stdout);(a.receipt/(name+'.stderr')).write_text(out.stderr)
        manifest['commands'].append({'command':cmd,'exit_code':out.returncode});save()
        if out.returncode: raise RuntimeError(name+' failed')
    save()
    try:
        objects=[]
        for i,src in enumerate(module.SOURCES):
            obj=a.products.resolve()/f'{i}.o';objects.append(str(obj))
            run(flags+['-c',str(ROOT/src),'-o',str(obj)],f'compile-{i}')
        binary=a.products.resolve()/'frontier-trace'
        run(flags+objects+['-L'+ref['sdk']+'/usr/lib','-Wl,-stack_size,0x20000000','-o',str(binary)],'link')
        assert all(sha(ROOT/p)==h for p,h in hashes.items()),'source changed during build'
        manifest.update(status='pass',binary=str(binary),binary_sha256=sha(binary))
    except BaseException as e:
        manifest.update(status='failed',error=str(e));raise
    finally:save()
    print(json.dumps({'status':'pass','binary':str(binary),'timing_eligible':False}))
if __name__=='__main__':main()
