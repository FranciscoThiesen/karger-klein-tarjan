"""Bind the frozen 42-child recipe to a root-reviewed native binary; never launch it."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--order', choices=('forward', 'reverse'), default='forward')
    args = parser.parse_args()
    if not re.fullmatch('[0-9a-f]{64}', args.binary_sha256):
        raise ValueError('expected native binary SHA256 required')
    if not args.output.is_absolute() or args.output.resolve() != args.output or args.output.exists():
        raise ValueError('fresh canonical absolute recipe output required')
    held = json.loads((HERE/'HELD_RECIPE.json').read_text())
    if held['released'] is not False:
        raise ValueError('held template must remain unreleased')
    pending = [p for p, digest in held['native_inputs_sha256'].items() if digest is None]
    if len(pending) != 1:
        raise ValueError('exactly one native binary binding is pending')
    binary = pending[0]
    if sha(binary) != args.binary_sha256:
        raise ValueError('native binary does not match reviewed digest')
    for path, digest in held['native_inputs_sha256'].items():
        if digest is not None and sha(path) != digest:
            raise ValueError('frozen source/schedule drift: '+path)
    guard = HERE.parent/'continuous_clock_guard'
    for field, name in [('guard_sha256','continuous_guard.py'),
                        ('entrypoint_sha256','guarded_recipe.py'),
                        ('owner_pins_sha256','OWNER_PINS.json')]:
        if sha(guard/name) != held[field]:
            raise ValueError('guard binding drift: '+name)
    recipe = copy.deepcopy(held)
    recipe['native_inputs_sha256'][binary] = args.binary_sha256
    recipe['released'] = True
    if args.order == 'reverse':
        recipe['commands'].reverse()
    payload = json.dumps(recipe, indent=2, sort_keys=True)+'\n'
    with args.output.open('x') as stream:
        stream.write(payload)
    print(json.dumps({'recipe':str(args.output), 'sha256':sha(args.output),
                      'commands':len(recipe['commands']), 'launched':False}, sort_keys=True))


if __name__ == '__main__':
    main()
