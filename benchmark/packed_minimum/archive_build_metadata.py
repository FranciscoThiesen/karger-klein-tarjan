#!/usr/bin/env python3
"""Archive small build records without reading objects, executables or caches.

This is a metadata-copy tool, not the experiment's original build validator.
It intentionally imports no experiment runner and launches no subprocesses.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import stat

MAX_FILE_BYTES = 16 * 1024**2
MAX_TOTAL_BYTES = 64 * 1024**2
LIMITATION = (
    'Exact metadata and source-snapshot copies only. Absolute paths and declared '
    'hashes in the copied records are unchanged. Objects, executables, dependency '
    'archives, caches and dSYM are not copied or read. This archive cannot replace '
    'the original build verification, which requires those local artifacts.'
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def strict_json(data):
    def pairs(values):
        result = {}
        for key, value in values:
            require(key not in result, 'duplicate JSON key: '+key)
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=pairs,
                      parse_constant=lambda value: require(False, 'nonfinite JSON: '+value))


def small_text(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not info.st_mode & 0o111,
            'selected metadata is a symlink, special file or executable: '+str(path))
    require(info.st_size <= MAX_FILE_BYTES, 'selected file exceeds metadata limit: '+str(path))
    with path.open('rb') as stream:
        data = stream.read(MAX_FILE_BYTES+1)
    require(len(data) == info.st_size, 'selected file changed during read: '+str(path))
    data.decode('utf-8')
    return data


def selected(relative):
    return (relative.suffix in ('.json', '.stdout', '.stderr') or
            relative.parts[0] == 'parent-source' and relative.suffix in ('.cpp', '.hpp'))


def scan(folder):
    """Only directory entries/stat calls; no excluded file contents are read."""
    included, excluded = [], []
    for home, dirs, files in os.walk(folder, followlinks=False):
        for name in list(dirs):
            path = Path(home)/name
            if path.is_symlink() or name.endswith('.dSYM') or name in ('__pycache__', '.cache'):
                dirs.remove(name)
                excluded.append(dict(path=str(path.relative_to(folder)), kind='directory',
                                     reason='symlink, cache or dSYM; not traversed'))
        for name in files:
            path = Path(home)/name
            relative = path.relative_to(folder)
            info = path.lstat()
            if selected(relative):
                require(stat.S_ISREG(info.st_mode) and not info.st_mode & 0o111,
                        'selected metadata is not a non-executable regular file: '+str(path))
                require(info.st_size <= MAX_FILE_BYTES, 'selected file too large: '+str(path))
                included.append(dict(path=str(relative), bytes=info.st_size))
            else:
                excluded.append(dict(path=str(relative), kind='file', bytes=info.st_size,
                                     reason='not in metadata/source-snapshot allowlist; contents not read'))
    require(sum(item['bytes'] for item in included) <= MAX_TOTAL_BYTES, 'metadata byte limit exceeded')
    return sorted(included, key=lambda x:x['path']), sorted(excluded, key=lambda x:x['path'])


def declared_native_references(record, folder):
    """Copy declared identities, never open their targets or claim verification."""
    references = {}
    for variant in record['variants'].values():
        references[variant['binary']] = variant['sha256']
        for path, sha256 in variant['objects'].items():
            references[str(folder/path)] = sha256
    if 'main_object_sha256' in record:
        references[str(folder/'current_complexity.o')] = record['main_object_sha256']
    return references


def plan(build, google_build):
    sources = [('build01', Path(build).resolve(), 'kkt_packed_build_v1'),
               ('google-build01', Path(google_build).resolve(), 'kkt_packed_google_build_v1')]
    require(sources[0][1] != sources[1][1], 'build roots must differ')
    result, records = {}, {}
    for label, folder, schema in sources:
        path = folder/'build.json'
        data = small_text(path); record = strict_json(data)
        require(record['schema'] == schema and record['validation'] == 'pass'
                and 'error' not in record, 'source build record is incomplete')
        files, excluded = scan(folder)
        result[label] = dict(source_root=str(folder), source_build_record=str(path),
                             source_build_record_sha256=digest(data), source_build_record_bytes=len(data),
                             files=files, excluded=excluded,
                             declared_native_references_not_verified=declared_native_references(record, folder))
        records[label] = record
    require(records['google-build01']['candidate_build'] == result['build01']['source_build_record']
            and records['google-build01']['candidate_build_sha256'] == result['build01']['source_build_record_sha256'],
            'Google build does not bind the exact selected candidate build')
    return dict(schema='kkt_build_metadata_archive_plan_v1', limitation=LIMITATION, builds=result)


def inspect_metadata(folder, record, files):
    """Check copied receipts/log joins; do not emulate native build validation."""
    receipts = []
    for relative in sorted(files):
        path = Path(relative)
        if path.suffix != '.json' or path.name == 'build.json':
            continue
        receipt = strict_json(files[relative])
        require(receipt.get('validation') == 'pass' and 'error' not in receipt
                and type(receipt.get('exit_code')) is int and receipt['exit_code'] == 0
                and receipt.get('group_empty') is True
                and receipt.get('native_process_may_still_be_running') is False,
                'incomplete copied owned receipt: '+str(folder/path))
        cleanup = receipt.get('cleanup', {})
        require(cleanup.get('native_exit_known') is True and cleanup.get('group_exit_known') is True
                and cleanup.get('native_process_may_still_be_running') is False
                and type(cleanup.get('returncode')) is int and cleanup['returncode'] == 0,
                'copied receipt lacks known native/group exit: '+str(folder/path))
        for suffix, key in (('.stdout', 'stdout_sha256'), ('.stderr', 'stderr_sha256')):
            log = str(path.with_suffix(suffix))
            require(log in files and digest(files[log]) == receipt[key], 'copied receipt/log mismatch: '+log)
        receipts.append(receipt)
    key = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':'))
    commands = record['commands']
    if record['schema'] == 'kkt_packed_build_v1':
        require(Counter(map(key, commands)) == Counter(map(key, receipts)), 'copied build receipts differ')
    else:
        require(Counter(map(key, commands)) == Counter(key(item['command']) for item in receipts),
                'copied Google command receipts differ')
    require(len(receipts) == len(commands), 'copied command count mismatch')
    # The archived parent snapshot is small source text, not a native artifact.
    if 'parent' in record:
        for absolute, expected in record['parent']['source_sha256'].items():
            relative = str(Path(absolute).relative_to(folder))
            require(relative in files and digest(files[relative]) == expected, 'parent source copy mismatch')
    return len(receipts)


def archive(build, google_build, output):
    planned = plan(build, google_build)
    output = Path(output).resolve()
    for item in planned['builds'].values():
        require(not output.is_relative_to(Path(item['source_root'])), 'archive must be outside source builds')
    require(not output.exists(), 'archive destination already exists')
    # Validate only the selected small text artifacts before creating output.
    contents, counts = {}, {}
    for label, item in planned['builds'].items():
        folder = Path(item['source_root'])
        files = {entry['path']:small_text(folder/entry['path']) for entry in item['files']}
        require(all(len(files[entry['path']]) == entry['bytes'] for entry in item['files']), 'metadata sizes changed')
        require(digest(files['build.json']) == item['source_build_record_sha256'], 'build record changed')
        counts[label] = inspect_metadata(folder, strict_json(files['build.json']), files)
        contents[label] = files
    output.mkdir(parents=True, exist_ok=False)
    manifest = dict(schema='kkt_build_metadata_archive_v1', validation='running', limitation=LIMITATION,
                    tool=dict(path=str(Path(__file__).resolve()), sha256=digest(Path(__file__).read_bytes())),
                    builds=planned['builds'], copied_files={})
    try:
        for label, files in contents.items():
            for relative, data in files.items():
                target = output/label/relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream: stream.write(data)
                expected = digest(data)
                require(digest(target.read_bytes()) == expected, 'destination copy mismatch')
                require(digest(small_text(Path(planned['builds'][label]['source_root'])/relative)) == expected,
                        'source metadata changed during archive')
                manifest['copied_files'][str(target.relative_to(output))] = dict(bytes=len(data), sha256=expected)
        manifest.update(validation='metadata-copy-pass', copied_command_receipts=counts,
                        copied_file_count=len(manifest['copied_files']),
                        copied_bytes=sum(v['bytes'] for v in manifest['copied_files'].values()))
    except BaseException as error:
        manifest.update(validation='failed', error=repr(error))
        raise
    finally:
        (output/'archive.json').write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'copy'))
    parser.add_argument('--build', type=Path, required=True, help='candidate build directory')
    parser.add_argument('--google-build', type=Path, required=True, help='Google build directory')
    parser.add_argument('--output', type=Path, help='new exclusive archive directory; copy only')
    args = parser.parse_args()
    require((args.action == 'copy') == (args.output is not None), 'only copy requires --output')
    value = archive(args.build, args.google_build, args.output) if args.action == 'copy' else plan(args.build, args.google_build)
    print(json.dumps(value, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
