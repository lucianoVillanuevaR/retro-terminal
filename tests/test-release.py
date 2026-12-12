#!/usr/bin/env python3
"""Release preparation without tags, network or publication."""
import gzip
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('release_builder', ROOT / 'scripts/release.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def test_versions(self):
        self.assertTrue(release.validate('v1.0.0-rc.1', '1.0.0-rc.1'))
        self.assertFalse(release.validate('v1.0.0', '1.0.0'))
        for tag, version in [('v1.0.1','1.0.0'), ('v01.0.0','01.0.0'),
                             ('v1.0.0-rc.0','1.0.0-rc.0'), ('v1.0.0+secret','1.0.0+secret')]:
            with self.assertRaises(ValueError): release.validate(tag, version)

    def test_archive_is_tracked_only_and_reproducible(self):
        with tempfile.TemporaryDirectory(prefix='retro-release-test-') as temp:
            base = Path(temp)
            repo = base / 'repo'; repo.mkdir()
            env = {**os.environ, 'HOME': str(base / 'home'), 'XDG_CONFIG_HOME': str(base / 'config'),
                   'XDG_STATE_HOME': str(base / 'state'), 'XDG_DATA_HOME': str(base / 'data'),
                   'XDG_CACHE_HOME': str(base / 'cache'), 'GIT_CONFIG_GLOBAL': os.devnull,
                   'GIT_CONFIG_NOSYSTEM': '1'}
            with patch.dict(os.environ, env):
                def git(*args):
                    return subprocess.run(['git','-C',str(repo),*args],env=env,capture_output=True,check=True)
                git('init','-q')
                (repo / 'VERSION').write_text('1.0.0-rc.1\n')
                (repo / 'CHANGELOG.md').write_text('## 1.0.0-rc.1\n\n- Candidate notes.\n')
                (repo / 'LICENSE').write_text((ROOT / 'LICENSE').read_text())
                git('add','VERSION','CHANGELOG.md','LICENSE')
                git('-c','user.name=Release Test','-c','user.email=release@example.invalid','commit','-qm','fixture')
                (repo / 'personal.secret').write_text('must not ship')
                release.build(repo,base / 'one','v1.0.0-rc.1')
                release.build(repo,base / 'two','v1.0.0-rc.1')
                name = 'retro-terminal-1.0.0-rc.1.tar.gz'
                payload = (base / 'one' / name).read_bytes()
                self.assertEqual(payload,(base / 'two' / name).read_bytes())
                self.assertEqual((base / 'one/SHA256SUMS').read_text(),hashlib.sha256(payload).hexdigest()+'  '+name+'\n')
                with tarfile.open(fileobj=io.BytesIO(gzip.decompress(payload))) as archive:
                    names = archive.getnames()
                self.assertIn('retro-terminal-1.0.0-rc.1/LICENSE',names)
                self.assertFalse(any('.git' in n or 'personal.secret' in n for n in names))
                with self.assertRaises(FileExistsError): release.build(repo,base / 'one','v1.0.0-rc.1')
                (repo / 'VERSION').write_text('1.0.0-rc.1\n\n')
                with self.assertRaises(subprocess.CalledProcessError):
                    release.build(repo,base / 'dirty','v1.0.0-rc.1')
                self.assertFalse((base / 'dirty').exists())
                (repo / 'VERSION').write_text('1.0.0-rc.1\n')
                (repo / 'CHANGELOG.md').write_text('## Sin publicar\n- Unreviewed\n')
                with self.assertRaises(ValueError): release.build(repo,base / 'three','v1.0.0-rc.1')
                self.assertFalse((base / 'three').exists())


if __name__ == '__main__': unittest.main()
