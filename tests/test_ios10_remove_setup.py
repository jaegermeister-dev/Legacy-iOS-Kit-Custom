"""--remove-setup must leave a consistent filesystem or stop the build."""
import argparse
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'resources/ios10'))
import prepare
from macho import ImageError


class RemoveSetupTests(unittest.TestCase):
    def repair(self, attach=0, check=0):
        calls = []

        def run(command, **_):
            calls.append(command[:2])
            code = {('hdiutil', 'attach'): attach, ('fsck_hfs', '-fn'): check}.get(tuple(command[:2]), 0)
            return subprocess.CompletedProcess(command, code, stdout='/dev/disk99\n')

        with mock.patch.object(prepare.subprocess, 'run', run):
            try:
                prepare.repair_hfs('root.dmg')
                return calls, None
            except ImageError as error:
                return calls, error

    def test_repairs_then_checks_then_detaches(self):
        calls, error = self.repair()
        self.assertIsNone(error)
        self.assertEqual(calls, [['hdiutil', 'attach'], ['fsck_hfs', '-fy'], ['fsck_hfs', '-fn'],
                                 ['hdiutil', 'detach']])

    def test_inconsistent_filesystem_stops_the_build_and_detaches(self):
        calls, error = self.repair(check=8)
        self.assertIsNotNone(error)
        self.assertEqual(calls[-1], ['hdiutil', 'detach'])

    def test_failed_attach_never_runs_fsck(self):
        calls, error = self.repair(attach=1)
        self.assertIsNotNone(error)
        self.assertEqual(calls, [['hdiutil', 'attach']])

    def test_other_platforms_stop_before_any_work(self):
        with mock.patch.object(prepare.sys, 'platform', 'linux'), \
                mock.patch.object(prepare, 'prepare_image') as build:
            with self.assertRaises(ImageError):
                prepare.prepare(argparse.Namespace(remove_setup=True))
        build.assert_not_called()


if __name__ == '__main__':
    unittest.main()
