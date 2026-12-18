#!/usr/bin/env python3
"""Preference schema migration with disposable XDG trees."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PREFERENCES = ROOT / 'scripts/preferences.py'


class ConfigSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = subprocess.check_output(['git', '-c', f'safe.directory={ROOT}',
                                               '-C', str(ROOT), 'archive', 'a82a7b3'])

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='retro-schema-')
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.home = self.base / 'home'
        self.home.mkdir()
        self.env = {**os.environ, 'HOME': str(self.home),
                    'XDG_CONFIG_HOME': str(self.base / 'config'),
                    'XDG_DATA_HOME': str(self.base / 'data'),
                    'XDG_STATE_HOME': str(self.base / 'state')}
        self.prefs = self.base / 'config/retro-terminal/preferences'
        self.schema = self.prefs / '.schema.json'
        self.old = self.base / 'old'

    def command(self, *args, success=True):
        result = subprocess.run([str(item) for item in args], env=self.env,
                                capture_output=True, text=True, timeout=40)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0, result.stderr + result.stdout)
        return result

    def install_old(self):
        # Only three migration cases need this tree; the two fresh-install
        # regressions must not extract a historical checkout they never use.
        self.old.mkdir()
        with tarfile.open(fileobj=io.BytesIO(self.archive)) as archive:
            archive.extractall(self.old, filter='data')
        self.command(self.old / 'install.sh', '--config-only', '--minimal', '--emulator', 'none')
        self.assertFalse(self.schema.exists())

    def test_0111_migration_preserves_local_state_and_repeats(self):
        self.install_old()
        self.command(sys.executable, self.old / 'scripts/preferences.py', 'set', 'prompt', 'compact')
        self.command(sys.executable, self.old / 'scripts/theme.py', 'duplicate', 'personal', 'forest')
        self.command(sys.executable, self.old / 'scripts/theme.py', 'personal')
        project = self.base / 'project'
        project.mkdir()
        self.command(sys.executable, self.old / 'scripts/workspace.py', 'create', 'project',
                     '--path', project, '--template', 'developer')
        history = self.base / 'data/fish/fish_history'
        history.parent.mkdir(parents=True)
        history.write_text('historial propio\n')
        before = {path: path.read_bytes() for path in (self.prefs / 'prompt',
                  self.base / 'config/retro-terminal/themes/personal/palette.toml',
                  self.base / 'config/retro-terminal/workspaces.json', history)}
        self.assertEqual(self.command(sys.executable, PREFERENCES, 'check-schema').stdout.strip(), '0')
        self.assertFalse(self.schema.exists())
        self.command(sys.executable, PREFERENCES, 'migrate')
        self.assertEqual(json.loads(self.schema.read_text()), {'schema_version': 1})
        first = self.schema.stat().st_ino
        self.command(sys.executable, PREFERENCES, 'migrate')
        self.assertEqual(self.schema.stat().st_ino, first)
        self.command(ROOT / 'install.sh', '--config-only', '--minimal', '--emulator', 'none')
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content, str(path))
        self.assertEqual((self.base / 'config/retro-terminal/current').readlink(),
                         self.base / 'config/retro-terminal/themes/personal')
        snapshot = self.command(sys.executable, ROOT / 'scripts/snapshot.py', 'create').stdout.split()[-1]
        self.assertTrue((self.base / f'state/retro-terminal/snapshots/{snapshot}/preferences/.schema.json').is_file())

    def test_interrupted_migration_retries_without_losing_preferences(self):
        self.install_old()
        self.command(sys.executable, self.old / 'scripts/preferences.py', 'set', 'prompt', 'compact')
        original = (self.prefs / 'prompt').read_bytes()
        code = '''
import sys
from unittest import mock
sys.path.insert(0, sys.argv[1])
import preferences
with mock.patch.object(preferences.atomic_state, 'replace', side_effect=OSError('interrupted')):
    try:
        preferences.prepare()
    except OSError:
        pass
    else:
        raise AssertionError('migration unexpectedly completed')
'''
        self.command(sys.executable, '-c', code, ROOT / 'scripts')
        self.assertFalse(self.schema.exists())
        self.assertEqual((self.prefs / 'prompt').read_bytes(), original)
        after_publish = '''
import sys
from unittest import mock
sys.path.insert(0, sys.argv[1])
import preferences
with mock.patch.object(preferences.atomic_state, 'sync_dir', side_effect=OSError('interrupted')):
    try:
        preferences.prepare()
    except OSError:
        pass
    else:
        raise AssertionError('migration unexpectedly reported success')
'''
        self.command(sys.executable, '-c', after_publish, ROOT / 'scripts')
        self.assertEqual(json.loads(self.schema.read_text()), {'schema_version': 1})
        published_inode = self.schema.stat().st_ino
        self.command(sys.executable, PREFERENCES, 'migrate')
        self.assertEqual(self.schema.stat().st_ino, published_inode)
        self.assertEqual((self.prefs / 'prompt').read_bytes(), original)

    def test_new_install_recovers_before_managed_marker_without_adopting_foreign_dir(self):
        self.assertFalse(self.old.exists())
        self.prefs.mkdir(parents=True)
        self.command(sys.executable, PREFERENCES, 'migrate', success=False)
        self.assertEqual(list(self.prefs.iterdir()), [])
        self.prefs.rmdir()
        code = '''
import sys
from unittest import mock
sys.path.insert(0, sys.argv[1])
import preferences
with mock.patch.object(preferences.atomic_state, 'replace', side_effect=OSError('interrupted')):
    try:
        preferences.prepare()
    except OSError:
        pass
    else:
        raise AssertionError('interruption unexpectedly completed')
'''
        self.command(sys.executable, '-c', code, ROOT / 'scripts')
        self.assertFalse(self.prefs.exists())
        self.command(sys.executable, PREFERENCES, 'migrate')
        self.assertEqual((self.prefs / '.managed').read_text(), 'Retro Terminal preferences\n')
        self.assertEqual(json.loads(self.schema.read_text()), {'schema_version': 1})

    def test_new_install_does_not_replace_racing_foreign_directory(self):
        self.assertFalse(self.old.exists())
        code = '''
import sys
from unittest import mock
sys.path.insert(0, sys.argv[1])
import preferences
replace = preferences.atomic_state.replace
def race(path, payload):
    replace(path, payload)
    if path.name == '.schema.json':
        preferences.DIR.mkdir()
with mock.patch.object(preferences.atomic_state, 'replace', side_effect=race):
    try:
        preferences.prepare()
    except FileExistsError:
        pass
    else:
        raise AssertionError('foreign directory was replaced')
'''
        self.command(sys.executable, '-c', code, ROOT / 'scripts')
        self.assertTrue(self.prefs.is_dir())
        self.assertEqual(list(self.prefs.iterdir()), [])
        self.prefs.rmdir()
        self.command(sys.executable, PREFERENCES, 'migrate')
        self.assertTrue((self.prefs / '.managed').is_file())

    def test_future_and_invalid_schema_reject_before_install_changes(self):
        self.install_old()
        manifest = self.base / 'state/retro-terminal/managed.tsv'
        original_manifest = manifest.read_bytes()
        original_link = (self.base / 'config/retro-terminal/current').readlink()
        prompt = self.prefs / 'prompt'
        prompt.write_text('valor-inválido\n')
        self.command(ROOT / 'install.sh', '--config-only', '--minimal', '--emulator', 'none', success=False)
        self.assertEqual(prompt.read_text(), 'valor-inválido\n')
        self.assertEqual(manifest.read_bytes(), original_manifest)
        self.assertFalse(self.schema.exists())
        prompt.unlink()
        for raw in (b'{"schema_version":2}\n', b'{"schema_version":"1"}\n',
                    b'{"schema_version":1,"schema_version":1}\n', b'[]\n', b'broken\n', b'x' * 129):
            with self.subTest(raw=raw):
                self.schema.write_bytes(raw)
                self.schema.chmod(0o600)
                self.command(ROOT / 'install.sh', '--config-only', '--minimal', '--emulator', 'none', success=False)
                self.command(sys.executable, PREFERENCES, 'set', 'prompt', 'compact', success=False)
                self.assertEqual(self.schema.read_bytes(), raw)
                self.assertEqual(manifest.read_bytes(), original_manifest)
                self.assertEqual((self.base / 'config/retro-terminal/current').readlink(), original_link)
                self.assertFalse((self.prefs / 'prompt').exists())
        self.schema.write_bytes(b'{"schema_version":1}\n')
        self.schema.chmod(0o644)
        self.command(sys.executable, PREFERENCES, 'check-schema', success=False)
        self.assertEqual(self.schema.stat().st_mode & 0o777, 0o644)
        self.schema.unlink()
        self.schema.symlink_to(self.prefs / 'mode')
        self.command(sys.executable, PREFERENCES, 'migrate', success=False)
        self.assertTrue(self.schema.is_symlink())


if __name__ == '__main__':
    unittest.main()
