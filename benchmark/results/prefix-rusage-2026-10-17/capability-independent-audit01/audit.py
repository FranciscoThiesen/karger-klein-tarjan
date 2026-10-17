"""Independent stdlib-only review of retained capability records; never runs probe."""
import csv
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import statistics

ROOT = Path('/private/tmp/kkt-rusage-capability01')
OUT = Path(__file__).resolve().parent
FIELDS = ('user_time_mach', 'system_time_mach', 'instructions', 'cycles',
          'user_ptime_mach', 'system_ptime_mach', 'pinstructions', 'pcycles')
bound = {}

def require(ok, what):
    if not ok: raise ValueError(what)

def read(path):
    data = path.read_bytes()
    bound[str(path)] = hashlib.sha256(data).hexdigest()
    return data

def pairs(values):
    result = {}
    for k, v in values:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result

def load(path):
    return json.loads(read(path), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))

def uint(v):
    return type(v) is int and 0 <= v < 2**64

def median(values):
    return statistics.median([Q(x) for x in values])

read(Path(__file__))
build, run, stored = (load(ROOT / name) for name in ('build.json','run.json','ANALYSIS.json'))
source_hash = hashlib.sha256(read(ROOT / 'probe.cpp')).hexdigest()
require(source_hash == '1ed447712172faf43797c8f79a3abd5ca15862dc3b0771fd408edd01089111f0', 'reviewed source')
binary_hash = hashlib.sha256(read(ROOT / 'probe')).hexdigest()
for name, receipt in [('build',build),('run',run)]:
    require(type(receipt['exit_code']) is int and receipt['exit_code'] == 0, 'actual exit')
    require(receipt['source_sha256'] == source_hash and receipt['binary_sha256'] == binary_hash, 'receipt source/binary')
    require(receipt['start_utc_ns'] < receipt['end_utc_ns'], 'receipt interval')
    for stream in ('stdout','stderr'):
        data = read(ROOT / (name + '.' + stream))
        require(hashlib.sha256(data).hexdigest() == receipt[stream+'_sha256'], 'stream hash')
        if stream == 'stderr': require(not data, 'stderr')
require(build['end_utc_ns'] <= run['start_utc_ns'], 'build/run seriality')
raw = load(ROOT / 'run.stdout')
require(raw['schema'] == 'kkt_rusage_capability_v1', 'raw schema')
require(type(raw['pid']) is int and raw['pid'] > 0, 'pid')
require(raw['timebase_result'] == 0 and raw['timebase_numer'] > 0 and raw['timebase_denom'] > 0, 'timebase')
require(raw['empty_pairs_per_flavor'] == 32 and raw['work_pairs_per_flavor'] == 6 and raw['v4_p_fields_unavailable'] is True, 'schedule metadata')
require(len(raw['rows']) == 76, 'pair matrix')
rows=[]; grouped={}; previous=None; previous_flavor=None; identity=None; checksums={}
for i, pair in enumerate(raw['rows']):
    flavor = 4 if i < 38 else 6
    slot = i % 38
    iters = 0 if slot < 32 else (1+(slot-32)%2)*1_000_000
    require(pair['index'] == i and pair['flavor'] == flavor and pair['iterations'] == iters, 'pair order')
    a,b = pair['before'],pair['after']
    for snap in (a,b):
        require(type(snap['result']) is int and snap['result'] == 0 and snap['errno'] == 0 and snap['clock_ok'] is True, 'snapshot return')
        require(snap['before_ns'] <= snap['after_ns'] and snap['proc_start_abstime'] > 0 and snap['proc_exit_abstime'] == 0, 'snapshot clock/identity')
        key=(snap['proc_start_abstime'],snap['uuid_hex'])
        if identity is None: identity=key
        require(key==identity, 'cross-flavor process identity')
        for field in FIELDS: require(uint(snap[field]), 'uint64 domain')
        if flavor==6:
            for total,perf in zip(FIELDS[:4],FIELDS[4:]): require(snap[perf] <= snap[total], 'P cumulative subset')
        else:
            require(all(snap[f]==0 for f in FIELDS[4:]), 'V4 unavailable P placeholders')
        if previous is not None:
            require(previous['after_ns'] <= snap['before_ns'], 'snapshot ordering')
            for field in FIELDS[:4]: require(previous[field] <= snap[field], 'total cumulative monotonicity')
            if flavor==previous_flavor==6:
                for total,perf in zip(FIELDS[:4],FIELDS[4:]):
                    require(previous[perf]<=snap[perf], 'P cumulative monotonicity')
                    require(snap[perf]-previous[perf]<=snap[total]-previous[total], 'P consecutive delta subset')
        previous=snap; previous_flavor=flavor
    delta={f:b[f]-a[f] for f in FIELDS}
    require(all(v>=0 for v in delta.values()), 'negative pair delta')
    if flavor==6:
        for total,perf in zip(FIELDS[:4],FIELDS[4:]): require(delta[perf]<=delta[total], 'P delta subset')
    if iters:
        require(all(delta[f]>0 for f in ('instructions','cycles','user_time_mach')), 'positive substantive work')
        if iters not in checksums: checksums[iters]=pair['checksum']
        require(pair['checksum']==checksums[iters], 'checksum consistency')
    else: require(pair['checksum']==0, 'empty checksum')
    row=dict(index=i,flavor=flavor,iterations=iters,checksum=pair['checksum'],**delta)
    rows.append(row); grouped.setdefault((flavor,iters),[]).append(row)
stats=[]
for key,values in grouped.items():
    entry=dict(flavor=key[0],iterations=key[1],rows=len(values))
    for field in FIELDS:
        nums=[x[field] for x in values]
        entry[field]=dict(min=min(nums),median=median(nums),max=max(nums))
    stats.append(entry)
require(len(stored)==len(stats), 'stored group matrix')
for actual,want in zip(stored,stats):
    require(set(actual)==set(want),'stored fields')
    for key,val in want.items():
        if isinstance(val,dict):
            require(set(actual[key])==set(val),'stat fields')
            for name,expected in val.items(): require(Q(str(actual[key][name]))==expected,'stored statistic')
        else: require(actual[key]==val,'stored group identity')
for flavor in (4,6):
    one=median([r['instructions'] for r in grouped[(flavor,1_000_000)]])
    two=median([r['instructions'] for r in grouped[(flavor,2_000_000)]])
    require(two>one,'observed growth')
    summary=raw['flavors'][0 if flavor==4 else 1]
    require(summary['flavor']==flavor and summary['identity_monotonic_subset_ok'] is True and summary['all_work_deltas_positive'] is True and summary['median_2m_instructions_gt_1m'] is True, 'stored flavor claims')
    require(summary['positive_p_instructions_observed'] == any(r['pinstructions']>0 for r in rows if r['flavor']==flavor), 'stored P claim')
require(raw['checksums_consistent'] is True and raw['capability_checks_pass'] is True,'summary claims')
with (OUT/'pairs.csv').open('x',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
result=dict(status='independent_arithmetic_pass',pairs=76,snapshots=152,retained_empty_pairs=64,retained_work_pairs=12,
            timebase_numer=raw['timebase_numer'],timebase_denom=raw['timebase_denom'],
            v6_all_pair_p_equals_total=all(all(r[t]==r[p] for t,p in zip(FIELDS[:4],FIELDS[4:])) for r in rows if r['flavor']==6),
            statistics=[{k:({s:str(x) for s,x in v.items()} if isinstance(v,dict) else v) for k,v in r.items()} for r in stats],
            scope='Independent raw arithmetic/receipt/hash review only, not a rerun or universal freshness proof. Actual Apple clang O3 build differs from prospective LLVM O2 recipe.',bound_sha256=bound)
for path,digest in bound.items(): require(hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,'final input drift')
(OUT/'AUDIT.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','pairs','snapshots','timebase_numer','timebase_denom','v6_all_pair_p_equals_total')}))
