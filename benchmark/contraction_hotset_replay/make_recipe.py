"""Bind the frozen hotset protocol to a reviewed binary; never launch a workload."""
import argparse,copy,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--binary-sha256',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--order',choices=['forward','reverse'],default='forward');a=p.parse_args()
    if not re.fullmatch('[0-9a-f]{64}',a.binary_sha256):raise ValueError('binary SHA256 required')
    if not a.output.is_absolute() or a.output.resolve()!=a.output or a.output.exists():raise ValueError('fresh canonical absolute output required')
    d=json.loads((HERE/'HELD_RECIPE.json').read_text())
    if d['released'] is not False:raise ValueError('template must remain held')
    pending=[p for p,h in d['native_inputs_sha256'].items() if h is None]
    if len(pending)!=1 or sha(pending[0])!=a.binary_sha256:raise ValueError('binary digest mismatch')
    for p,h in d['native_inputs_sha256'].items():
        if h is not None and sha(p)!=h:raise ValueError('source binding drift: '+p)
    guard=HERE.parent/'continuous_clock_guard'
    for field,name in [('guard_sha256','continuous_guard.py'),('entrypoint_sha256','guarded_recipe.py'),('owner_pins_sha256','OWNER_PINS.json')]:
        if sha(guard/name)!=d[field]:raise ValueError('guard binding drift')
    d=copy.deepcopy(d);d['native_inputs_sha256'][pending[0]]=a.binary_sha256;d['released']=True
    if a.order=='reverse':d['commands'].reverse()
    with a.output.open('x') as f:json.dump(d,f,indent=2,sort_keys=True);f.write('\n')
    print(json.dumps({'recipe':str(a.output),'sha256':sha(a.output),'commands':len(d['commands']),'launched':False}))
if __name__=='__main__':main()
