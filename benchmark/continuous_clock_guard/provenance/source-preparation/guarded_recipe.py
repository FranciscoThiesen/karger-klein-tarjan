"""Explicit new launch entrypoint; a held or unhashed recipe cannot run."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

from continuous_guard import run_sequence

HERE = Path(__file__).resolve().parent
OWNER = Path('/Users/random_person/Desktop/kkt-fused-boruvka-rounds/benchmark/scaling_investigation/run.py')


def require(ok, why):
    if not ok: raise RuntimeError(why)


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result, 'duplicate JSON key'); result[k] = v
        return result
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def recheck(mapping):
    for p, h in mapping.items():
        require(Path(p).is_absolute() and str(Path(p).resolve()) == p, 'noncanonical source/input path')
        require(re.fullmatch('[0-9a-f]{64}', h) is not None and sha(p) == h, 'source/input drift: '+p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recipe', type=Path, required=True)
    parser.add_argument('--recipe-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(args.recipe.is_absolute() and args.recipe.resolve() == args.recipe, 'canonical recipe required')
    require(args.output.is_absolute() and args.output.resolve() == args.output, 'canonical fresh output required')
    require(not args.output.exists() and sha(args.recipe) == args.recipe_sha256, 'recipe drift/output collision')
    recipe = read(args.recipe)
    require(recipe['schema'] == 'kkt_continuous_recipe_v1' and recipe['released'] is True, 'recipe is held')
    require(recipe['guard_sha256'] == sha(HERE/'continuous_guard.py') and
            recipe['entrypoint_sha256'] == sha(Path(__file__)) and
            recipe['owner_pins_sha256'] == sha(HERE/'OWNER_PINS.json'), 'guard/owner binding')
    helper_pins = {str(HERE/'continuous_guard.py'): recipe['guard_sha256'],
                   str(Path(__file__).resolve()): recipe['entrypoint_sha256'],
                   str(HERE/'OWNER_PINS.json'): recipe['owner_pins_sha256']}
    recheck(helper_pins)
    pins = read(HERE/'OWNER_PINS.json'); recheck(pins)
    require(str(OWNER) in pins, 'owner source must be pinned')
    inputs = recipe['native_inputs_sha256']; recheck(inputs)
    commands = recipe['commands']; labels = set()
    require(type(recipe['campaign_seconds']) is int and 0 < recipe['campaign_seconds'] <= 7200, 'campaign cap')
    require(type(commands) is list and 0 < len(commands) <= 48, 'finite command inventory')
    for item in commands:
        label, argv = item['label'], item['argv']
        require(type(label) is str and re.fullmatch('[a-zA-Z0-9_-]+', label) and label not in labels, 'unique safe label')
        labels.add(label)
        require(type(argv) is list and argv and all(type(x) is str and x for x in argv), 'argv shape')
        require(argv[0] in inputs, 'executable must be pinned')
        if argv[0] == '/usr/bin/arch':
            require(len(argv) >= 3 and argv[1] == '-arm64' and argv[2] in inputs, 'native arm64 executable pin')
        require(type(item['timeout']) is int and 0 < item['timeout'] <= 300, 'child cap')
        require(type(item['rss_cap']) is int and 0 < item['rss_cap'] <= 12*1024**3, 'RSS cap')
    # Fresh standalone interpreter: never change an existing campaign's imported owner.
    spec = importlib.util.spec_from_file_location('continuous_recipe_frozen_owner', OWNER)
    base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
    def checked_commands():
        for item in commands:
            recheck(helper_pins); recheck(pins); recheck(inputs)
            require(sha(args.recipe) == args.recipe_sha256, 'recipe drift before launch')
            yield item
            recheck(helper_pins); recheck(pins); recheck(inputs)
            require(sha(args.recipe) == args.recipe_sha256, 'recipe drift after child')
    context = {'recipe_path': str(args.recipe), 'recipe_sha256': args.recipe_sha256,
               'helper_sha256': helper_pins, 'owner_sha256': pins, 'native_inputs_sha256': inputs,
               'scope': 'owned lifecycle and continuous-clock acceptance only; no solver-result validation'}
    run_sequence(base, checked_commands(), args.output, recipe['campaign_seconds'], context=context)


if __name__ == '__main__':
    main()
