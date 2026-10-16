#!/usr/bin/env python3
"""Read existing linked Mach-O files only; do not execute native tools/code."""
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BUILD = ROOT/'.build/packed-minimum/build01/build.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(path, helper_name):
    data = path.read_bytes()
    magic, cpu, _, kind, ncmds, _, _, _ = struct.unpack_from('<IiiIIIII', data)
    assert magic == 0xfeedfacf and cpu == 0x100000c and kind == 2
    offset, sections, symtab = 32, [], None
    for _ in range(ncmds):
        command, size = struct.unpack_from('<II', data, offset)
        if command == 0x19:
            count = struct.unpack_from('<I', data, offset+64)[0]
            for j in range(count):
                z = struct.unpack_from('<16s16sQQIIIIIIII', data, offset+72+80*j)
                sections.append(dict(name=z[0].split(b'\0')[0].decode(),
                                     segment=z[1].split(b'\0')[0].decode(),
                                     address=z[2], size=z[3], file_offset=z[4],
                                     alignment_exponent=z[5]))
        elif command == 2:
            symtab = struct.unpack_from('<IIII', data, offset+8)
        offset += size
    assert symtab is not None
    text_section = next(s for s in sections if (s['segment'], s['name']) == ('__TEXT', '__text'))
    symoff, nsyms, stroff, strsize = symtab
    selected = {}
    for i in range(nsyms):
        strx, typ, section, desc, value = struct.unpack_from('<IBBHQ', data, symoff+16*i)
        assert strx < strsize
        name = data[stroff+strx:data.index(b'\0', stroff+strx)].decode()
        role = ('kkt_internal' if name.startswith('__ZL12kkt_internal')
                else 'retained_helper' if name == helper_name else None)
        if role:
            assert role not in selected and section > 0
            assert sections[section-1] == text_section
            selected[role] = dict(symbol=name, address=value, address_hex=hex(value),
                                  offset_in_text=value-text_section['address'],
                                  address_mod_16=value%16, address_mod_64=value%64,
                                  address_mod_128=value%128, symbol_type=typ,
                                  symbol_description=desc)
    assert set(selected) == {'kkt_internal', 'retained_helper'}
    # The existing object comparison proves this caller's 537-word extent.
    # Decode only the AArch64 immediate BL form; do not launch a disassembler.
    caller, helper = selected['kkt_internal']['address'], selected['retained_helper']['address']
    calls = []
    for relative in range(0, 537*4, 4):
        pos = text_section['file_offset']+caller-text_section['address']+relative
        word = struct.unpack_from('<I', data, pos)[0]
        if word & 0xfc000000 == 0x94000000:
            immediate = word & 0x03ffffff
            if immediate & (1 << 25):
                immediate -= 1 << 26
            target = caller+relative+4*immediate
            if target == helper:
                calls.append(dict(caller_offset=relative, caller_offset_hex=hex(relative),
                                  address=caller+relative, target=target))
    assert len(calls) == 2
    return dict(text=text_section, symbols=selected, retained_calls=calls,
                caller_to_helper_bytes=helper-caller, total_symbols=nsyms)


def main():
    build = json.loads(BUILD.read_text())
    assert build['validation'] == 'pass'
    bound = {str(BUILD): sha(BUILD), str(Path(__file__)): sha(Path(__file__)),
             str(HERE/'comparison.json'): sha(HERE/'comparison.json')}
    names = {
        'old_depth': '__ZN14kkt_experiment20retain_parallel_stepERK7problem',
        'reference': '__ZN14kkt_experiment27retain_parallel_step_policyILb0EEENSt3__14pairINS1_6vectorIiNS1_9allocatorIiEEEE7problemEERKS7_',
    }
    policies = {}
    for policy, name in names.items():
        variant = build['variants'][policy+'-reference']
        path = Path(variant['binary'])
        assert sha(path) == variant['sha256']
        bound[str(path)] = sha(path)
        policies[policy] = inspect(path, name)
    a, b = policies['old_depth'], policies['reference']
    assert a['text']['size'] == b['text']['size'] == 102632
    delta = dict(text_start=b['text']['address']-a['text']['address'],
                 caller=b['symbols']['kkt_internal']['address']-a['symbols']['kkt_internal']['address'],
                 helper=b['symbols']['retained_helper']['address']-a['symbols']['retained_helper']['address'],
                 caller_to_helper=b['caller_to_helper_bytes']-a['caller_to_helper_bytes'])
    assert delta == dict(text_start=-8, caller=-8, helper=388, caller_to_helper=396)
    result = dict(schema='kkt_existing_linked_layout_v1', validation='pass', native_jobs_launched=0,
                  address_basis='Preferred Mach-O virtual addresses, not observed runtime load addresses.',
                  policies=policies, reference_minus_old_bytes=delta, bound_sha256=bound)
    (HERE/'linked_layout.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(policies=policies, reference_minus_old_bytes=delta), indent=2))


if __name__ == '__main__':
    main()
