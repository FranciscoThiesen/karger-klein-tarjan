#!/usr/bin/env python3
"""Read existing disassembly/Mach-O relocation data; never execute native code."""
import hashlib
import json
from pathlib import Path
import re
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INPUT = ROOT/'benchmark/results/packed-minimum-2026-10-16/codegen01'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def function_key(name):
    return '<retained-helper>' if 'kkt_experiment::retain_parallel_step' in name else name


def disassembly(path):
    result = {}
    current = None
    for line in path.read_text().splitlines():
        match = re.fullmatch(r'([0-9a-f]+) <(.+)>:', line)
        if match:
            key = function_key(match[2])
            assert key not in result
            current = dict(name=match[2], start=int(match[1], 16), instructions=[])
            result[key] = current
            continue
        match = re.fullmatch(r'\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+\t(.*)', line)
        if match:
            assert current is not None
            current['instructions'].append(dict(address=int(match[1], 16), word=int(match[2], 16),
                                                assembly=match[3]))
    return result


def macho(path):
    data = path.read_bytes()
    magic, cpu, _, filetype, ncmds, _, _, _ = struct.unpack_from('<IiiIIIII', data)
    assert magic == 0xfeedfacf and cpu == 0x100000c and filetype == 1
    offset, sections, symtab = 32, [], None
    for _ in range(ncmds):
        command, size = struct.unpack_from('<II', data, offset)
        if command == 0x19:  # LC_SEGMENT_64
            count = struct.unpack_from('<I', data, offset+64)[0]
            for j in range(count):
                value = struct.unpack_from('<16s16sQQIIIIIIII', data, offset+72+80*j)
                sections.append(dict(name=value[0].split(b'\0')[0].decode(),
                                     segment=value[1].split(b'\0')[0].decode(),
                                     address=value[2], size=value[3], offset=value[4],
                                     relocations_offset=value[6], relocations_count=value[7]))
        elif command == 2:  # LC_SYMTAB
            symtab = struct.unpack_from('<IIII', data, offset+8)
        offset += size
    assert symtab is not None
    symoff, nsyms, stroff, strsize = symtab
    symbols = []
    for i in range(nsyms):
        strx, typ, section, desc, value = struct.unpack_from('<IBBHQ', data, symoff+16*i)
        assert strx < strsize
        end = data.index(b'\0', stroff+strx)
        symbols.append(dict(name=data[stroff+strx:end].decode(), type=typ, section=section,
                            description=desc, value=value))
    text = next(section for section in sections if section['name'] == '__text')
    relocs = {}
    for i in range(text['relocations_count']):
        address, bits = struct.unpack_from('<iI', data, text['relocations_offset']+8*i)
        assert 0 <= address < text['size']
        symbol_index, external = bits & 0xffffff, bool((bits >> 27) & 1)
        row = dict(kind=bits >> 28, pcrel=bool((bits >> 24) & 1), length=(bits >> 25) & 3,
                   external=external)
        if external:
            symbol = symbols[symbol_index]
            row['symbol'] = symbol['name']
            if symbol['section']:
                section = sections[symbol['section']-1]
                if section['name'] == '__cstring':
                    start = section['offset']+symbol['value']-section['address']
                    row['cstring'] = data[start:data.index(b'\0', start)].decode()
        else:
            section = sections[symbol_index-1]
            row['section'] = section['segment']+','+section['name']
        relocs.setdefault(text['address']+address, []).append(row)
    return dict(data=data, text=text, relocations=relocs, symbol_count=nsyms)


def normalized_relocation(row):
    result = {k: v for k, v in row.items() if k not in ('symbol', 'cstring')}
    if 'cstring' in row:
        result['target'] = 'cstring:'+row['cstring']
    elif 'symbol' in row:
        symbol = row['symbol']
        result['target'] = ('<retained-helper>' if 'retain_parallel_step' in symbol else symbol)
    return result


def main():
    manifest_path = INPUT/'objects.json'
    manifest = json.loads(manifest_path.read_text())
    assert manifest['validation'] == 'pass'
    bound = {str(manifest_path): sha(manifest_path), str(Path(__file__)): sha(Path(__file__))}
    inputs, summaries = {}, {}
    for policy in ('old_depth', 'reference'):
        obj = Path(next(path for path in manifest['objects'] if '/'+policy+'-reference/' in path))
        listing = INPUT/(policy+'.stdout')
        receipt_path = INPUT/(policy+'.json')
        assert sha(obj) == manifest['objects'][str(obj)]
        assert sha(listing) == manifest['assembly'][policy]
        receipt = json.loads(receipt_path.read_text())
        assert receipt['validation'] == 'pass' and receipt['exit_code'] == 0 and receipt['group_empty'] is True
        assert receipt['stdout_sha256'] == sha(listing)
        fs, native = disassembly(listing), macho(obj)
        instruction_total = 0
        for function in fs.values():
            for i, instruction in enumerate(function['instructions']):
                assert instruction['address'] == function['start']+4*i
                pos = native['text']['offset']+instruction['address']-native['text']['address']
                assert struct.unpack_from('<I', native['data'], pos)[0] == instruction['word']
                instruction_total += 1
        assert instruction_total*4 == native['text']['size']
        inputs[policy] = (fs, native)
        summaries[policy] = dict(text_bytes=native['text']['size'], instructions=instruction_total,
                                 functions=len(fs), symbols=native['symbol_count'],
                                 text_relocations=native['text']['relocations_count'])
        for path in (obj, listing, receipt_path):
            bound[str(path)] = sha(path)
    old, reference = inputs['old_depth'][0], inputs['reference'][0]
    assert set(old) == set(reference)
    comparisons = []
    for name in old:
        a, b = old[name], reference[name]
        assert len(a['instructions']) == len(b['instructions'])
        words, relocations = [], []
        for left, right in zip(a['instructions'], b['instructions']):
            offset = left['address']-a['start']
            assert offset == right['address']-b['start']
            if left['word'] != right['word']:
                words.append(dict(offset=offset, old=left, reference=right))
            ra = inputs['old_depth'][1]['relocations'].get(left['address'], [])
            rb = inputs['reference'][1]['relocations'].get(right['address'], [])
            if [normalized_relocation(r) for r in ra] != [normalized_relocation(r) for r in rb]:
                relocations.append(dict(offset=offset, old=ra, reference=rb))
        comparisons.append(dict(function=name, old_name=a['name'], reference_name=b['name'],
                                old_start=a['start'], reference_start=b['start'],
                                instructions=len(a['instructions']), word_differences=words,
                                normalized_relocation_differences=relocations))
    result = dict(schema='kkt_existing_codegen_control_v1', validation='pass', native_jobs_launched=0,
                  interpretation='Object code and existing relocation comparison, not final linked-code addresses or timing causation.',
                  summaries=summaries, functions=comparisons, bound_sha256=bound)
    (HERE/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
    for row in comparisons:
        if row['word_differences'] or row['normalized_relocation_differences'] or row['old_start'] != row['reference_start']:
            print(row['function'], 'instructions', row['instructions'],
                  'offsets', hex(row['old_start']), hex(row['reference_start']),
                  'word_differences', len(row['word_differences']),
                  'normalized_relocation_differences', len(row['normalized_relocation_differences']))
    print(json.dumps(summaries, sort_keys=True))


if __name__ == '__main__':
    main()
