"""Read existing source, receipts and ARM64 output only; never execute native code."""
from pathlib import Path
import hashlib, json, re, struct

ROOT=Path('/Users/random_person/Desktop/kkt-prefix-label-depth')
HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/prefix-working-set/build03/build.json'
bound={}
def read(p):
    p=Path(p).resolve(); b=p.read_bytes(); bound[str(p)]=hashlib.sha256(b).hexdigest(); return b
def js(p):return json.loads(read(p))
def require(x,why):
    if not x:raise RuntimeError(why)

read(__file__)
build=js(BUILD);codegen=js(HERE/'codegen.json');gate=js(codegen['gate_record'])
require(build['validation']==codegen['validation']==gate['validation']=='pass','metadata status')
require(codegen['build_sha256']==bound[str(BUILD)] and codegen['gate_sha256']==bound[str(Path(codegen['gate_record']).resolve())],'artifact joins')
require(len(build['commands'])==13 and len(codegen['commands'])==2,'command counts')
sources={}
for p,h in build['source_sha256'].items():read(p);require(bound[str(Path(p).resolve())]==h,'source drift');sources[p]=h
for p in (ROOT/'verifier/experimental_prefix_label_depth.hpp',ROOT/'verifier/experimental_depth_queries.hpp',ROOT/'common/work_stats.hpp',ROOT/'common/phase_stats.hpp'):
    read(p);require(bound[str(p)]==build['bound_sha256'][str(p)],'production dependency drift')
receipts=[]
for record in build['commands']+codegen['commands']:
    p=Path(record['receipt']); r=js(p)
    require(r['command']==record['command'] and r['validation']=='pass' and r['exit_code']==0 and r['group_empty'] is True and r['native_process_may_still_be_running'] is False,'receipt failure')
    for suffix,key in (('.stdout','stdout_sha256'),('.stderr','stderr_sha256')):
        read(p.with_suffix(suffix));require(bound[str(p.with_suffix(suffix))]==r[key],'raw hash')
    receipts.append(dict(receipt=str(p),started=r['started_monotonic_ns'],finished=r['finished_monotonic_ns']))
for group in (receipts[:13],receipts[13:]):require(all(a['finished']<=b['started'] for a,b in zip(group,group[1:])),'receipt overlap')
compiles=[r['command'] for r in build['commands'] if '-c' in r['command']]
require(len(compiles)==4,'compile count')
for c in compiles:
    require(c.count('-UNDEBUG')==1 and c.count('-fno-lto')==1 and '-DNDEBUG' not in c,'assertion/LTO flags')
    require(not any('KKT_ENABLE_' in a for a in c),'instrumentation flags')
require(sum('-O3' in c for c in compiles)==2 and sum('-O1' in c for c in compiles)==2,'optimization profiles')
links=[r['command'] for r in build['commands'] if '-o' in r['command'] and '-c' not in r['command']]
require(len(links)==2 and all('-fno-lto' in c for c in links),'link LTO')

objtext=read(HERE/'disassemble-loop.stdout').decode()
linkedtext=read(HERE/'disassemble-binary.stdout').decode()
def instructions(text):
    return {int(a,16):dict(word=w,assembly=s.strip()) for a,w,s in re.findall(r'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)$',text,re.M)}
obj=instructions(objtext);linked=instructions(linkedtext)
relocated={int(a,16) for a in re.findall(r'^\s*([0-9a-f]+):\s+ARM64_RELOC_',objtext,re.M)}
comparison=[]
for addr,ins in obj.items():
    target=0x100006da8+addr if addr<0x304 else 0x100007200+addr-0x304
    require(target in linked,'missing linked instruction')
    if addr not in relocated:
        require(ins['word']==linked[target]['word'],'changed nonrelocated instruction')
        comparison.append(dict(object=hex(addr),linked=hex(target),word=ins['word']))
points={}
for name,addr in [('eligibility',0x1c),('eligibility_branch',0x20),('n',0x28),('label_base',0x2c),('left',0x38),('right',0x40),('left_label',0x5c),('right_label',0x64),('xor',0x68),('clz',0x6c),('boundary_intersection',0x88),('prefix_intersection',0x8c),('popcount',0x94),('population_sum',0x98),('checksum',0xa0),('loop_count',0xa8),('loop_backedge',0xac),('fallback_call',0x178),('assertion_call',0x1b8)]:
    target=0x100006da8+addr;points[name]=dict(object=hex(addr),linked=hex(target),object_instruction=obj[addr],linked_instruction=linked[target])

# Decode existing Mach-O indirect symbols to name stubs correctly: objdump's
# nearest-symbol comments label every import as a sysctl offset in this output.
binary=Path(build['binaries']['native']['binary']);raw=read(binary)
require(bound[str(binary)]==build['binaries']['native']['sha256'],'native binary hash')
for p,h in build['binaries']['native']['objects'].items():read(p);require(bound[str(Path(p).resolve())]==h,'native object hash')
require(struct.unpack_from('<I',raw)[0]==0xfeedfacf,'Mach-O64')
ncmds=struct.unpack_from('<I',raw,16)[0];pos=32;sym=None;ind=None;stub=None
for _ in range(ncmds):
    cmd,size=struct.unpack_from('<II',raw,pos)
    if cmd==2:sym=struct.unpack_from('<IIII',raw,pos+8)
    if cmd==0xb:ind=struct.unpack_from('<II',raw,pos+56)
    if cmd==0x19:
        nsects=struct.unpack_from('<I',raw,pos+64)[0]
        for i in range(nsects):
            q=pos+72+80*i
            if raw[q:q+16].rstrip(b'\0')==b'__stubs':
                address,length=struct.unpack_from('<QQ',raw,q+32)
                reserved1,reserved2=struct.unpack_from('<II',raw,q+68)
                stub=(address,length,reserved1,reserved2)
    pos+=size
require(sym is not None and ind is not None and stub is not None,'symbol tables')
def stub_name(address):
    start,length,first,stride=stub;require(start<=address<start+length and (address-start)%stride==0,'stub address')
    index=struct.unpack_from('<I',raw,ind[0]+4*(first+(address-start)//stride))[0]
    string_index=struct.unpack_from('<I',raw,sym[0]+16*index)[0]
    begin=sym[2]+string_index;end=raw.index(b'\0',begin)
    return raw[begin:end].decode()
require(stub_name(0x100007354)=='___assert_rtn','assertion stub')
require(stub_name(0x1000073b4)=='_clock_gettime','clock stub')
require(linked[0x1000037bc]['assembly'].startswith('bl\t0x100006da8'),'shared timed call')
require(linked[0x100006f20]['assembly'].startswith('bl\t0x100006f64'),'fallback linkage')
require(linked[0x1000070a8]['assembly'].startswith('bl\t0x100007200'),'fallback cold linkage')
for text in ('KKT_ENABLE_WORK_STATS','KKT_ENABLE_PHASE_STATS'):
    require(text in (ROOT/'benchmark/prefix_working_set/query_loop.cpp').read_text(),'source profile guards')
for path,h in bound.items():require(hashlib.sha256(Path(path).read_bytes()).hexdigest()==h,'end drift')
result=dict(schema='kkt_working_set_independent_instruction_proof_v1',validation='pass',build_record=str(BUILD),build_sha256=bound[str(BUILD)],native_execution=False,experiment_modules_imported=False,source_hashes=sources,owned_receipts=receipts,build_recipe=dict(commands=13,compiles=4,links=2,assertions_enabled=True,lto=False,work_or_phase_instrumentation=False),nonrelocated_word_count=len(comparison),nonrelocated_words=comparison,relocated_object_addresses=[hex(x) for x in sorted(relocated)],selected_points=points,linked_timed_call='0x1000037bc -> 0x100006da8',stub_symbols={'0x100007354':stub_name(0x100007354),'0x1000073b4':stub_name(0x1000073b4)},caller_checks={hex(a):linked[a] for a in (0x1000037a0,0x1000037b0,0x1000037b4,0x1000037b8,0x1000037bc,0x1000037d4,0x100003850,0x100003854,0x100003858,0x10000385c,0x100003860,0x100003864)},bound_sha256=bound,limitation='Static existing-code review, not dynamic hardware evidence or a replacement for controller strict reload.')
(HERE/'INDEPENDENT_INSTRUCTION_SOURCE_PROOF.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'validation':'pass','nonrelocated_instruction_words':len(comparison),'imported_stubs':result['stub_symbols'],'build_sha256':result['build_sha256']},indent=2))
