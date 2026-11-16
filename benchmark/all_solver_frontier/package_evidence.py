#!/usr/bin/env python3
"""Package reproducible frontier evidence without binaries, HTML, or PNG previews."""
import argparse, gzip, hashlib, io, json, pathlib, tarfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('results',type=pathlib.Path);a=ap.parse_args()
    result=a.results.resolve();members={}
    for directory in ['build01','build02','trace-build01','discovery1','discovery2','confirmation1',
                      'discovery-analysis','confirmation1-analysis','discovery-figures','confirmation-figures']:
        for path in sorted((result/directory).rglob('*')):
            if path.is_file() and path.suffix in {'.json','.jsonl','.md','.svg','.stdout','.stderr','.d','.py'}:
                members[str(path.relative_to(result))]=path.read_bytes()
    for name in ['README.md','trace.jsonl','trace.stderr','REBUILD_IDENTITY.json',
                 'discovery2-cases.json','confirmation1-cases.json']:
        members[name]=(result/name).read_bytes()
    for path in sorted(result.glob('trace-n*')):
        if path.suffix in {'.jsonl','.stderr'}:members[path.name]=path.read_bytes()
    source_paths=set()
    for name in ['build02','trace-build01']:
        source_paths.update(json.loads((result/name/'BUILD.json').read_text())['source_sha256'])
    source_paths.update(str(p.relative_to(ROOT)) for p in (ROOT/'benchmark/all_solver_frontier').iterdir()
                        if p.is_file() and p.suffix in {'.py','.cpp','.hpp','.md'})
    for name in sorted(source_paths):members['source-snapshot/'+name]=(ROOT/name).read_bytes()
    hashes={name:hashlib.sha256(data).hexdigest() for name,data in sorted(members.items())}
    members['CONTENTS.json']=(json.dumps(hashes,indent=2)+'\n').encode()
    archive=result/'evidence.tar.gz'
    with archive.open('wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode='w') as tar:
            for name,data in sorted(members.items()):
                info=tarfile.TarInfo(name);info.size=len(data);info.mtime=0;info.mode=0o644
                tar.addfile(info,io.BytesIO(data))
    with tarfile.open(archive,'r:gz') as tar:
        assert set(tar.getnames())==set(members)
        for name,data in members.items(): assert tar.extractfile(name).read()==data
    receipt={'archive':archive.name,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
             'bytes':archive.stat().st_size,'members':len(members),'verified':True,
             'omitted':'native binaries, object files, generated HTML and PNG previews',
             'source_snapshot':'current source dependencies plus study scripts; build01/build-script.py preserves the earlier builder',
             'members_sha256':hashes}
    (result/'EVIDENCE.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='members_sha256'}))
if __name__=='__main__':main()
