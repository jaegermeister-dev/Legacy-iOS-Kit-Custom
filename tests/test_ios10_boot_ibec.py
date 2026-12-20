"""The restore must reach Recovery through irecovery before idevicerestore runs."""
import shlex
import unittest

from test_ios10_jailbreak_option import ROOT
from test_ios10_restore import RestoreBridgeTests

SETUP = 'source ' + shlex.quote(str(ROOT / 'resources/ios10/restore.sh')) + r'''
irecovery=fake_irecovery
fake_irecovery() {
    if [[ $1 == -q ]]; then echo "MODE: $FAKE_MODE"; return 0; fi
    echo "SEND:${2##*/}"
    [[ ${2##*/} != "$FAKE_FAIL" ]]
}
ios10_session() { echo "SESSION:$1"; }
ios10_enter_pwned_ibss() { echo DFU; }
restore_idevicerestore() { echo RESTORE; }
'''


class BootIbecTests(unittest.TestCase):
    def run_restore(self, setup):
        return RestoreBridgeTests.run_shell(self, SETUP + setup + '\nios10_restore_session\n')

    def test_restore_starts_only_after_recovery(self):
        out = self.run_restore('FAKE_MODE=Recovery').stdout
        order = [out.index(s) for s in ('DFU', 'SEND:iBSS', 'SEND:iBEC', 'SESSION:verify-recovery',
                                        'SESSION:restore-start', 'RESTORE\n')]
        self.assertEqual(order, sorted(order))

    def test_device_left_in_dfu_never_restores(self):
        result = self.run_restore('FAKE_MODE=DFU')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('nothing was erased', result.stdout)
        self.assertNotIn('restore-start', result.stdout)
        self.assertNotIn('RESTORE\n', result.stdout)

    def test_failed_upload_never_restores(self):
        for name in ('iBSS.restore.img3', 'iBEC.restore.img3'):
            result = self.run_restore('FAKE_MODE=Recovery; FAKE_FAIL=' + name)
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn('restore-start', result.stdout)


if __name__ == '__main__':
    unittest.main()
