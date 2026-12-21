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
class OuttoTests(unittest.TestCase):
    def install(self, *targets):
        """What the script says and which archives of outto it downloads when
        outto's release has one for each target."""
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
            requested = (root / 'requested').read_text().splitlines()
            return result, [url for url in requested if url.startswith('https://fixture/outto')]

    def test_takes_the_universal_outto(self):
        _, requested = self.install('aarch64-apple-darwin', 'universal-apple-darwin', 'x86-64-apple-darwin')
        self.assertEqual(requested, ['https://fixture/outto_universal-apple-darwin_0.1.0.tgz'])

    def test_fails_without_a_universal_outto(self):
        result, requested = self.install('aarch64-apple-darwin')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("divvun/outto's release dev-latest has no asset matching ^outto_universal-apple-darwin_", result.stderr)
        self.assertEqual(requested, [])


if __name__ == '__main__':
    unittest.main()
