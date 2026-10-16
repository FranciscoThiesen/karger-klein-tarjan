#!/usr/bin/env python3
"""Tiny synthetic archive fixtures. Prepared only; no experiment imports."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('metadata_archiver', HERE/'archive_build_metadata.py')
tool = importlib.util.module_from_spec(spec); spec.loader.exec_module(tool)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.build = self.root/'build01'; self.google = self.root/'google-build01'
        self.build.mkdir(); self.google.mkdir()
        for folder, schema in ((self.build, 'kkt_packed_build_v1'), (self.google, 'kkt_packed_google_build_v1')):
            command = ['clang++', '-c', 'test.cpp', '-o', str(folder/'test.o')]
            receipt = dict(command=command, validation='pass', exit_code=0, group_empty=True,
                           native_process_may_still_be_running=False,
                           cleanup=dict(native_exit_known=True, group_exit_known=True,
                                        native_process_may_still_be_running=False, returncode=0),
                           stdout_sha256=tool.digest(b''), stderr_sha256=tool.digest(b''))
            self.write(folder/'compile.json', receipt)
            (folder/'compile.stdout').write_bytes(b''); (folder/'compile.stderr').write_bytes(b'')
            # Excluded files deliberately contain invalid UTF-8, with native suffix/name.
            (folder/'test.o').write_bytes(b'\xffnative object')
            (folder/'diagnostic').write_bytes(b'\xffnative executable')
            cache=folder/'thing.dSYM';cache.mkdir();(cache/'hidden.json').write_bytes(b'\xffcache')
            record = dict(schema=schema, validation='pass',
                          variants={'one':dict(binary=str(folder/'diagnostic'), sha256='a'*64,
                                               objects={'test.o':'b'*64})},
                          commands=[receipt] if folder == self.build else [command])
            if folder == self.build:
                parent=folder/'parent-source/kkt/kkt.cpp';parent.parent.mkdir(parents=True);parent.write_text('// archived parent\n')
                record['parent']=dict(source_sha256={str(parent):tool.digest(parent.read_bytes())})
            else:
                record.update(candidate_build=str(self.build/'build.json'),
                              candidate_build_sha256=tool.digest((self.build/'build.json').read_bytes()))
            self.write(folder/'build.json', record)

    def write(self, path, value):
        path.write_text(json.dumps(value, indent=2)+'\n')

    def test_exact_copy_without_reading_native_artifacts(self):
        native = {folder/name for folder in (self.build, self.google) for name in ('test.o','diagnostic')}
        native.update(folder/'thing.dSYM/hidden.json' for folder in (self.build,self.google))
        original = Path.open
        def guarded(path, *args, **kwargs):
            self.assertNotIn(path, native)
            return original(path, *args, **kwargs)
        out=self.root/'archive'
        with mock.patch.object(Path, 'open', guarded):
            result=tool.archive(self.build, self.google, out)
        self.assertEqual(result['validation'], 'metadata-copy-pass')
        self.assertEqual(result['copied_command_receipts'], {'build01':1,'google-build01':1})
        self.assertEqual(result['copied_file_count'], 9)
        for label,folder in (('build01',self.build),('google-build01',self.google)):
            self.assertEqual((out/label/'build.json').read_bytes(), (folder/'build.json').read_bytes())
            self.assertFalse((out/label/'test.o').exists())
            self.assertFalse((out/label/'diagnostic').exists())
            self.assertFalse((out/label/'thing.dSYM').exists())
        with self.assertRaisesRegex(RuntimeError, 'already exists'):
            tool.archive(self.build,self.google,out)

    def test_wrong_candidate_join_rejected_before_output(self):
        path=self.google/'build.json';value=json.loads(path.read_text());value['candidate_build_sha256']='0'*64;self.write(path,value)
        with self.assertRaisesRegex(RuntimeError, 'exact selected'):
            tool.archive(self.build,self.google,self.root/'archive')
        self.assertFalse((self.root/'archive').exists())

    def test_changed_log_rejected_before_output(self):
        (self.google/'compile.stderr').write_text('unrecorded diagnostic')
        with self.assertRaisesRegex(RuntimeError, 'receipt/log mismatch'):
            tool.archive(self.build,self.google,self.root/'archive')
        self.assertFalse((self.root/'archive').exists())

    def test_selected_symlink_and_executable_metadata_rejected(self):
        path=self.build/'compile.stdout';path.unlink();path.symlink_to(self.build/'test.o')
        with self.assertRaisesRegex(RuntimeError, 'non-executable regular'):
            tool.plan(self.build,self.google)
        path.unlink();path.write_bytes(b'');path.chmod(0o755)
        with self.assertRaisesRegex(RuntimeError, 'non-executable regular'):
            tool.plan(self.build,self.google)


if __name__ == '__main__':
    unittest.main(verbosity=2)
