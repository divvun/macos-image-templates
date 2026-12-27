from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SSH_CONFIG = ROOT / 'data/ssh_config'
KNOWN_HOSTS = ROOT / 'data/github_known_hosts'


@unittest.skipUnless(shutil.which('ssh'), 'ssh is required')
class SshConfigTests(unittest.TestCase):
    def test_github_routes_through_ssh_github_com_443(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / 'config'
            config.write_bytes(SSH_CONFIG.read_bytes())
            config.chmod(0o600)
            result = subprocess.run(
                ['ssh', '-F', str(config), '-G', 'github.com'],
                capture_output=True,
                text=True,
                check=True,
            )
        options = dict(line.split(' ', 1) for line in result.stdout.splitlines() if ' ' in line)
        self.assertEqual(options['hostname'], 'ssh.github.com')
        self.assertEqual(options['port'], '443')
        self.assertEqual(options['hostkeyalias'], 'github.com')
        self.assertEqual(options['user'], 'git')

    def test_known_hosts_has_github_com_keys_for_hostkeyalias(self):
        lines = [line.strip() for line in KNOWN_HOSTS.read_text().splitlines() if line.strip()]
        self.assertTrue(any(line.startswith('github.com ssh-ed25519 ') for line in lines))


if __name__ == '__main__':
    unittest.main()
