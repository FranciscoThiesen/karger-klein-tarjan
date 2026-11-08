#!/usr/bin/env python3
"""Compare complete logical result rows across compiler/ISA captures."""
import argparse
import hashlib
import json
from pathlib import Path


def load(capture):
    manifest=json.loads((capture/'manifest.json').read_text())
    if manifest['status']!='pass':raise RuntimeError('capture incomplete: '+str(capture))
    for name,expected in manifest['output_sha256'].items():
        if hashlib.sha256((capture/name).read_bytes()).hexdigest()!=expected:raise RuntimeError('capture hash mismatch '+name)
    rows={}
    for config in ('default','selected'):
        for line in (capture/(config+'-native.matrix.jsonl')).read_text().splitlines():
            row=json.loads(line);key=(row['config'],row['arm'],row['n'],row['seed'])
            if key in rows:raise RuntimeError('duplicate result key')
            rows[key]=row
    return manifest,rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before',type=Path);parser.add_argument('after',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();before,a=load(args.before);after,b=load(args.after)
    if a!=b:raise RuntimeError('logical rows differ')
    if len(a)!=90:raise RuntimeError('wrong comparison case count')
    if before['production_revision']!=after['production_revision']:raise RuntimeError('production revision changed')
    for name in before['source_sha256']:
        if name not in before['overlay_paths'] and before['source_sha256'][name]!=after['source_sha256'][name]:
            raise RuntimeError('pinned production source changed '+name)
    receipt={'status':'pass','matrix_cases':len(a),'row_fields_compared':sum(map(len,a.values())),
             'before_manifest_sha256':hashlib.sha256((args.before/'manifest.json').read_bytes()).hexdigest(),
             'after_manifest_sha256':hashlib.sha256((args.after/'manifest.json').read_bytes()).hexdigest(),
             'after_binary_architectures':{key:value['binary_architectures'] for key,value in after['runs'].items()},
             'scope':'Exact equality of every matrix-result field across captures; all pinned production files identical. No timing comparison.'}
    if set(receipt['after_binary_architectures'].values())!={'arm64'}:raise RuntimeError('not all arm64')
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))

if __name__=='__main__':main()
