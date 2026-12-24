import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).parents[1] / 'scripts/install-divvun-tools.sh'

# Answers GitHub's API with the release in $FIXTURES and logs every URL.
CURL = '''#!/bin/bash
for argument in "$@"; do case "$argument" in https:*) url=$argument ;; esac; done
echo "$url" >> "$FIXTURES/requested"
case "$url" in https://api.github.com/*) cat "$FIXTURES/release.json" ;; esac
'''


@unittest.skipUnless(shutil.which('jq'), 'jq is required')
class InstallTests(unittest.TestCase):
    def install(self, *targets):
        """What the script says and every URL it asks for when outto's release
        has an archive for each target."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / '.zprofile').touch()
            binaries = root / 'bin'
            binaries.mkdir()
            for name, text in {'curl': CURL, 'sudo': '#!/bin/sh\n', 'tar': '#!/bin/sh\n'}.items():
                (binaries / name).write_text(text)
                (binaries / name).chmod(0o755)
            names = ['kbdgen_aarch64-apple-darwin_4.0.0', *(f'outto_{target}_0.1.0.tgz' for target in targets)]
            release = {'assets': [{'name': name, 'browser_download_url': f'https://fixture/{name}'} for name in names]}
            (root / 'release.json').write_text(json.dumps(release))
            environment = {**os.environ, 'HOME': directory, 'FIXTURES': directory, 'PATH': f'{binaries}:{os.environ["PATH"]}'}
            result = subprocess.run(['/bin/bash', str(SCRIPT)], env=environment, capture_output=True, text=True)
            return result, (root / 'requested').read_text().splitlines()

    def install_outto(self, *targets):
        result, requested = self.install(*targets)
        return result, [url for url in requested if url.startswith('https://fixture/outto')]

    def test_takes_kbdgen_from_the_release_divvun_keyboards_is_built_with(self):
        _, requested = self.install('universal-apple-darwin')
        kbdgen = [url for url in requested if 'kbdgen' in url]
        self.assertEqual(kbdgen, [
            'https://api.github.com/repos/divvun/kbdgen/releases/tags/bhfst-spellers',
            'https://fixture/kbdgen_aarch64-apple-darwin_4.0.0',
        ])

    def test_takes_the_universal_outto(self):
        _, requested = self.install_outto('aarch64-apple-darwin', 'universal-apple-darwin', 'x86-64-apple-darwin')
        self.assertEqual(requested, ['https://fixture/outto_universal-apple-darwin_0.1.0.tgz'])

    def test_fails_without_a_universal_outto(self):
        result, requested = self.install_outto('aarch64-apple-darwin')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("divvun/outto's release dev-latest has no asset matching ^outto_universal-apple-darwin_", result.stderr)
        self.assertEqual(requested, [])


if __name__ == '__main__':
    unittest.main()
