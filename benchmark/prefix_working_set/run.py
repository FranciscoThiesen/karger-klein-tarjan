#!/usr/bin/env python3
"""Small owned-process harness for an actual prefix-LCA locality diagnostic.

Preparation is source-only. Importing defines functions but launches nothing.
The accepted full-solver build/release stays immutable; this adds two standalone
translation units and never rebuilds or substitutes production source.
"""
import argparse
import importlib.util
from pathlib import Path
import re
import time

HERE=Path(__file__).resolve().parent
ROOT=Path('/Users/random_person/Desktop/kkt-prefix-label-depth')


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value


parser=module('working_set_parser',HERE/'parser.py')
candidate=module('working_set_candidate',ROOT/'benchmark/prefix_label_depth/run.py')
release_checker=module('working_set_release',ROOT/'benchmark/prefix_label_depth/full_work.py')
base=candidate.base
require,sha,write,read,add=candidate.require,candidate.sha,candidate.write,candidate.read,candidate.add
ARCH=['/usr/bin/arch','-arm64']
COMPILERS={'native':'/usr/bin/clang++','sanitizer':'/opt/homebrew/opt/llvm/bin/clang++'}
OBJDUMP='/opt/homebrew/opt/llvm/bin/llvm-objdump'
OBJDUMP_FLAGS=['--disassemble','--demangle','--reloc']
SAN=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer']
SAN_ENV=['/usr/bin/env','ASAN_OPTIONS=detect_leaks=0:halt_on_error=1:abort_on_error=1',
         'UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1']
RSS=12*1024**3
CHILD_SECONDS=300
CAMPAIGN_SECONDS=1800
FILES=('run.py','parser.py','test_run.py','diagnostic.cpp','query_loop.cpp','query_loop.hpp','PROTOCOL.md')
CODEGEN_CHECKS=('actual_shared_query_loop_call','runtime_endpoint_buffer_loads',
                'actual_code_and_boundary_loads_from_both_labels','eligibility_and_assertion_semantics',
                'nonzero_xor_prefix_and_popcount_path','checksum_accumulation_retained',
                'no_lto_constant_answer_or_size_specialization','no_work_or_phase_instrumentation')


def inventory():
    paths=[HERE/p for p in FILES]+[Path(candidate.__file__),Path(release_checker.__file__)]
    return {str(p.resolve()):sha(p) for p in paths}


def parent(build_path,release_path):
    build_path=Path(build_path).resolve(); release_path=Path(release_path).resolve()
    record,bound=candidate.check_build(build_path)
    release_checker.check_release(release_path,build_path,record,bound)
    for p,h in inventory().items(): add(bound,p,h)
    return record,bound


def receipt(path,command,bound):
    value=candidate.check_receipt(path,command,bound)
    require('error' not in value and 'cleanup_error' not in value, 'receipt has an error')
    empty=value.get('environment_policy',{}).get('required_empty')
    require(type(empty) is dict and set(base.EMPTY_ENVIRONMENT)<=set(empty)
            and all(k in base.EMPTY_ENVIRONMENT or k.startswith('DYLD_') for k in empty)
            and all(v in (None,'') for v in empty.values()), 'missing or dirty environment proof')
    require(type(value['rss_limit_bytes']) is int and value['rss_limit_bytes']==RSS
            and type(value['deadline_seconds']) in (int,float) and 0<value['deadline_seconds']<=CHILD_SECONDS,
            'resource declaration')
    require(value['duration_s']==(value['finished_monotonic_ns']-value['started_monotonic_ns'])/1e9,
            'receipt duration mismatch')
    require(value.get('rss_samples')==len(value['observations']), 'observation count')
    peak=max([0]+[e['rss_kib']*1024 for e in value['observations'] if e['validation']=='pass'])
    require(type(value.get('peak_sampled_group_rss_bytes')) is int and value['peak_sampled_group_rss_bytes']==peak,
            'peak sample mismatch')
    path=Path(path)
    for suffix,key in (('.stdout','stdout_sha256'),('.stderr','stderr_sha256')):
        add(bound,path.with_suffix(suffix),value[key])
        require(sha(path.with_suffix(suffix))==value[key], 'child log hash drift')
    return value


def validate_intervals(info,receipts):
    start,end=info['started_monotonic_ns'],info['finished_monotonic_ns']
    require(base.uint(start) and base.uint(end) and start<=end
            and end-start<=CAMPAIGN_SECONDS*10**9
            and info['duration_s']==(end-start)/1e9, 'whole-campaign interval')
    previous=start
    for value in receipts:
        begin,finish=value['started_monotonic_ns'],value['finished_monotonic_ns']
        require(previous<=begin<=finish<=end, 'overlap or out-of-campaign receipt')
        require(value['deadline_seconds']<=min(CHILD_SECONDS,(start+CAMPAIGN_SECONDS*10**9-begin)/1e9)+0.01,
                'child limit exceeds campaign remaining time')
        previous=finish


class Campaign:
    def __init__(self,out,schema,bound,extra):
        self.out=Path(out).resolve(); self.out.mkdir(parents=True,exist_ok=False)
        self.bound=bound; self.receipts=[]
        self.info=dict(schema=schema,validation='running',started_monotonic_ns=time.monotonic_ns(),
                       commands=[],**extra)
    def child(self,label,command):
        require(not (self.out/(label+'.json')).exists(), 'receipt collision')
        remaining=CAMPAIGN_SECONDS-(time.monotonic_ns()-self.info['started_monotonic_ns'])/1e9
        require(remaining>0, 'campaign deadline before launch')
        path=self.out/(label+'.json')
        self.info['commands'].append(dict(receipt=str(path),command=command))
        base.run_owned(command,self.out,label,timeout=min(CHILD_SECONDS,remaining),rss_cap=RSS)
        value=receipt(path,command,self.bound); self.receipts.append(value)
        return path.with_suffix('.stdout').read_text(),path.with_suffix('.stderr').read_text()
    def finish(self,name,action):
        try:
            action(); base.recheck(self.bound)
            self.info['finished_monotonic_ns']=time.monotonic_ns()
            self.info['duration_s']=(self.info['finished_monotonic_ns']-self.info['started_monotonic_ns'])/1e9
            validate_intervals(self.info,self.receipts)
            self.info['validation']='pass'
        except BaseException as error:
            self.info.update(validation='failed',error=repr(error)); raise
        finally:
            if self.info['validation']!='pass':
                self.info['finished_monotonic_ns']=time.monotonic_ns()
                self.info['duration_s']=(self.info['finished_monotonic_ns']-self.info['started_monotonic_ns'])/1e9
            self.info['bound_sha256']=self.bound
            write(self.out/name,self.info)


def replay(info,expected,bound):
    require(info.get('validation')=='pass' and 'error' not in info, 'campaign failed')
    require(candidate.exact(info['commands'],[dict(receipt=str(p),command=c) for p,c in expected]), 'command recipe drift')
    values=[receipt(p,c,bound) for p,c in expected]
    validate_intervals(info,values)
    return values


def flags(profile,sdk):
    require(profile in COMPILERS,'unknown profile')
    return ['-std=c++17','-O3' if profile=='native' else '-O1','-march=native','-Wall','-Wextra',
            '-UNDEBUG','-fno-lto','-I'+str(ROOT),'-I'+str(HERE),'-isysroot',sdk]+([] if profile=='native' else ['-g']+SAN)


def build_recipe(out,sdk):
    out=Path(out); result=[]
    for profile,compiler in COMPILERS.items(): result.append((out/('version-'+profile+'.json'),ARCH+[compiler,'--version']))
    result.append((out/'sdk.json',ARCH+['/usr/bin/xcrun','--show-sdk-path']))
    for profile,compiler in COMPILERS.items():
        objects=[]
        for source in ('diagnostic.cpp','query_loop.cpp'):
            obj=out/(profile+'-'+Path(source).stem+'.o'); objects.append(str(obj))
            result.append((out/(profile+'-'+Path(source).stem+'.json'),ARCH+[compiler]+flags(profile,sdk)+['-c',str(HERE/source),'-o',str(obj)]))
        binary=out/(profile+'-diagnostic')
        result.append((out/(profile+'-link.json'),ARCH+[compiler,'-fno-lto','-isysroot',sdk,'-L'+sdk+'/usr/lib']+
                       ([] if profile=='native' else SAN)+objects+['-Wl,-stack_size,0x20000000','-o',str(binary)]))
        result.append((out/(profile+'-file.json'),['/usr/bin/file','-b',str(binary)]))
        result.append((out/(profile+'-loads.json'),['/usr/bin/otool','-l',str(binary)]))
    return result


def build_outputs(out,sdk,native_compiler,bound):
    out=Path(out)
    require((out/'version-native.stdout').read_text()==native_compiler,'native compiler differs from accepted build')
    san=(out/'version-sanitizer.stdout').read_text()
    require('clang version 22.' in san and 'Target: arm64-' in san,'sanitizer compiler profile')
    require((out/'sdk.stdout').read_text().strip()==sdk,'SDK differs from accepted build')
    binaries={}
    for profile,compiler in COMPILERS.items():
        add(bound,compiler)
        require((out/(profile+'-file.stdout')).read_text().strip()=='Mach-O 64-bit executable arm64','binary architecture')
        loads=(out/(profile+'-loads.stdout')).read_text()
        require(re.findall(r'\bcmd LC_MAIN\b(?:(?!Load command).)*?\bstacksize (\d+)',loads,re.S)==['536870912'],'binary stack')
        binary=out/(profile+'-diagnostic'); add(bound,binary)
        objects={}
        for stem in ('diagnostic','query_loop'):
            obj=out/(profile+'-'+stem+'.o'); add(bound,obj); objects[str(obj)]=sha(obj)
        binaries[profile]=dict(binary=str(binary),sha256=sha(binary),objects=objects,flags=flags(profile,sdk))
    return binaries


def build(out,parent_path,release_path):
    parent_path=Path(parent_path).resolve(); release_path=Path(release_path).resolve()
    record,bound=parent(parent_path,release_path)
    for compiler in COMPILERS.values(): add(bound,compiler)
    c=Campaign(out,'kkt_prefix_working_set_build_v1',bound,
               dict(parent_build=str(parent_path),parent_build_sha256=sha(parent_path),
                    release_record=str(release_path),release_sha256=sha(release_path),source_sha256=inventory(),sdk=record['sdk']))
    def action():
        for path,command in build_recipe(c.out,record['sdk']): c.child(path.stem,command)
        c.info['binaries']=build_outputs(c.out,record['sdk'],record['compiler'],bound)
    c.finish('build.json',action)


def check_build(path):
    path=Path(path).resolve(); info,digest=read(path)
    require(info.get('schema')=='kkt_prefix_working_set_build_v1' and info['source_sha256']==inventory(),'build/source identity')
    require(sha(info['parent_build'])==info['parent_build_sha256'] and sha(info['release_record'])==info['release_sha256'],'parent/release drift')
    old,bound=parent(info['parent_build'],info['release_record'])
    require(info['sdk']==old['sdk'],'build SDK drift')
    replay(info,build_recipe(path.parent,info['sdk']),bound)
    actual=build_outputs(path.parent,info['sdk'],old['compiler'],bound)
    require(candidate.exact(info['binaries'],actual) and info['bound_sha256']==bound,'build proof drift')
    add(bound,path,digest); base.recheck(bound); return info,bound


def run_command(build,profile,spec):
    return ([] if profile=='native' else SAN_ENV)+ARCH+[build['binaries'][profile]['binary']]+parser.arguments(spec)


def gate(out,build_path):
    build_path=Path(build_path).resolve(); build_info,bound=check_build(build_path)
    c=Campaign(out,'kkt_prefix_working_set_gate_v1',bound,
               dict(build_record=str(build_path),build_sha256=sha(build_path),specs=parser.smoke(),profiles=list(COMPILERS)))
    def action():
        summaries=[]; cross={}
        for profile in COMPILERS:
            for index,spec in enumerate(parser.smoke()):
                raw,err=c.child(profile+'-'+str(index),run_command(build_info,profile,spec))
                rows=parser.parse(raw,err,spec)
                signature=[tuple(r[k] for k in ('position','condition','repetition','checksum','stream_digest','unique_endpoints')) for r in rows]
                require(cross.setdefault(index,signature)==signature,'native/sanitizer stream or oracle mismatch')
                summaries.append(dict(profile=profile,spec=spec,rows=len(rows),checksums_valid=True))
        c.info['summaries']=summaries
    c.finish('gate.json',action)


def check_gate(path,build_path,build_info,bound):
    path=Path(path).resolve(); info,digest=read(path)
    require(info.get('schema')=='kkt_prefix_working_set_gate_v1' and info['build_record']==str(build_path)
            and info['build_sha256']==sha(build_path) and candidate.exact(info['specs'],parser.smoke())
            and info['profiles']==list(COMPILERS),'gate identity')
    proof=dict(bound); commands=[]; summaries=[]; cross={}
    for profile in COMPILERS:
        for index,spec in enumerate(parser.smoke()):
            receipt_path=path.parent/(profile+'-'+str(index)+'.json')
            commands.append((receipt_path,run_command(build_info,profile,spec)))
            rows=parser.parse(receipt_path.with_suffix('.stdout').read_text(),receipt_path.with_suffix('.stderr').read_text(),spec)
            # Addresses and sanitizer times may differ; geometry and exact
            # generated endpoint streams must not differ between profiles.
            signature=[tuple(r[k] for k in ('position','condition','repetition','checksum','stream_digest','unique_endpoints')) for r in rows]
            require(cross.setdefault(index,signature)==signature,'native/sanitizer stream or oracle mismatch')
            summaries.append(dict(profile=profile,spec=spec,rows=len(rows),checksums_valid=True))
    replay(info,commands,proof)
    require(candidate.exact(info['summaries'],summaries) and info['bound_sha256']==proof,'gate proof drift')
    add(proof,path,digest); base.recheck(proof); bound.update(proof)
    return info


def codegen_recipe(out,build_info):
    variant=build_info['binaries']['native']
    obj=next(p for p in variant['objects'] if Path(p).name=='native-query_loop.o')
    return [(Path(out)/('disassemble-'+name+'.json'),ARCH+[OBJDUMP]+OBJDUMP_FLAGS+[target])
            for name,target in (('loop',obj),('binary',variant['binary']))]


def collect_codegen(out,build_path,gate_path):
    build_path=Path(build_path).resolve(); gate_path=Path(gate_path).resolve()
    info,bound=check_build(build_path); check_gate(gate_path,build_path,info,bound); add(bound,OBJDUMP)
    c=Campaign(out,'kkt_prefix_working_set_codegen_v1',bound,
               dict(build_record=str(build_path),build_sha256=sha(build_path),gate_record=str(gate_path),gate_sha256=sha(gate_path)))
    c.finish('codegen.json',lambda:[c.child(p.stem,command) for p,command in codegen_recipe(c.out,info)])


def check_codegen(path,build_path,build_info,gate_path,bound):
    path=Path(path).resolve(); review,digest=read(path)
    require(review.get('schema')=='kkt_prefix_working_set_review_v1' and review.get('validation')=='pass'
            and 'error' not in review and review.get('build_record')==str(build_path)
            and review.get('build_sha256')==sha(build_path),'codegen review identity')
    checks=review.get('checks')
    require(type(checks) is dict and set(checks)==set(CODEGEN_CHECKS)
            and all(type(v) is str and len(v.strip())>=20 for v in checks.values()),'missing concrete code observations')
    code_path=Path(review['codegen_record']).resolve(); info,code_sha=read(code_path)
    require(code_sha==review['codegen_sha256'] and info.get('schema')=='kkt_prefix_working_set_codegen_v1'
            and info['build_record']==str(build_path) and info['build_sha256']==sha(build_path)
            and info['gate_record']==str(gate_path) and info['gate_sha256']==sha(gate_path),'codegen capture identity')
    proof=dict(bound); add(proof,OBJDUMP)
    replay(info,codegen_recipe(code_path.parent,build_info),proof)
    require(info['bound_sha256']==proof,'codegen proof drift')
    for name in ('loop','binary'):
        require('query_loop' in (code_path.parent/('disassemble-'+name+'.stdout')).read_text(),'missing wrapper disassembly')
    notes=review.get('notes')
    require(type(notes) is dict and set(notes)=={'root','independent'},'two actual reviews required')
    for note in notes.values():
        require(type(note) is dict and set(note)=={'path','sha256'} and Path(note['path']).is_absolute(),'review-note schema')
        require(Path(note['path']).stat().st_size>=100,'empty review note'); add(proof,note['path'],note['sha256'])
    add(proof,code_path,code_sha); add(proof,path,digest)
    base.recheck(proof); bound.update(proof)


def capture(out,build_path,gate_path,review_path):
    build_path,gate_path,review_path=[Path(p).resolve() for p in (build_path,gate_path,review_path)]
    info,bound=check_build(build_path); check_gate(gate_path,build_path,info,bound)
    check_codegen(review_path,build_path,info,gate_path,bound)
    c=Campaign(out,'kkt_prefix_working_set_capture_v1',bound,
               dict(build_record=str(build_path),build_sha256=sha(build_path),gate_record=str(gate_path),
                    gate_sha256=sha(gate_path),review_record=str(review_path),review_sha256=sha(review_path),specs=parser.campaign()))
    def action():
        curves=[]
        for index,spec in enumerate(parser.campaign()):
            raw,err=c.child('curve-'+str(index),run_command(info,'native',spec))
            curves.append(parser.parse(raw,err,spec))
        c.info['summary']=parser.check_campaign(curves)
    c.finish('capture.json',action)


def load(path):
    path=Path(path).resolve(); info,digest=read(path)
    require(info.get('schema')=='kkt_prefix_working_set_capture_v1' and candidate.exact(info['specs'],parser.campaign()),'capture schema/schedule')
    build_path=Path(info['build_record']); gate_path=Path(info['gate_record']); review_path=Path(info['review_record'])
    require(sha(build_path)==info['build_sha256'] and sha(gate_path)==info['gate_sha256']
            and sha(review_path)==info['review_sha256'],'capture prerequisites drift')
    build_info,bound=check_build(build_path); check_gate(gate_path,build_path,build_info,bound)
    check_codegen(review_path,build_path,build_info,gate_path,bound)
    curves=[]; commands=[]
    for index,spec in enumerate(parser.campaign()):
        p=path.parent/('curve-'+str(index)+'.json'); commands.append((p,run_command(build_info,'native',spec)))
        curves.append(parser.parse(p.with_suffix('.stdout').read_text(),p.with_suffix('.stderr').read_text(),spec))
    replay(info,commands,bound)
    require(candidate.exact(info['summary'],parser.check_campaign(curves)) and info['bound_sha256']==bound,'capture summary/proof drift')
    add(bound,path,digest); base.recheck(bound); return info,curves,bound


def main():
    cli=argparse.ArgumentParser(); sub=cli.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build'); b.add_argument('--parent-build',type=Path,required=True); b.add_argument('--release',type=Path,required=True); b.add_argument('--output',type=Path,required=True)
    g=sub.add_parser('gate'); g.add_argument('--build',type=Path,required=True); g.add_argument('--output',type=Path,required=True)
    d=sub.add_parser('collect-codegen'); d.add_argument('--build',type=Path,required=True); d.add_argument('--gate',type=Path,required=True); d.add_argument('--output',type=Path,required=True)
    c=sub.add_parser('capture'); c.add_argument('--build',type=Path,required=True); c.add_argument('--gate',type=Path,required=True); c.add_argument('--review',type=Path,required=True); c.add_argument('--output',type=Path,required=True)
    k=sub.add_parser('check'); k.add_argument('--capture',type=Path,required=True)
    args=cli.parse_args()
    if args.command=='build': build(args.output,args.parent_build,args.release)
    elif args.command=='gate': gate(args.output,args.build)
    elif args.command=='collect-codegen': collect_codegen(args.output,args.build,args.gate)
    elif args.command=='capture': capture(args.output,args.build,args.gate,args.review)
    else:
        info,_,_=load(args.capture); print(base.strict_json(__import__('json').dumps(info['summary'])))


if __name__=='__main__': main()
