#!/usr/bin/env python3
"""Failure injection using disposable HOME/XDG and real managed installations."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='retro-recovery-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(('RETRO_', 'XDG_'))}
        self.env.update(HOME=str(self.base / 'home'), XDG_CONFIG_HOME=str(self.base / 'config'),
                        XDG_STATE_HOME=str(self.base / 'state'), XDG_DATA_HOME=str(self.base / 'data'),
                        XDG_CACHE_HOME=str(self.base / 'cache'), PYTHONPATH=str(ROOT / 'scripts'))
        Path(self.env['HOME']).mkdir()
        self.run_command([str(ROOT / 'install.sh'), '--config-only', '--minimal', '--emulator', 'none'])
        self.source = self.base / 'import.json'
        self.source.write_text(json.dumps({'format': 'retro-terminal', 'version': 1,
            'preferences': {'prompt': 'compact', 'experience_mode': 'smart'},
            'theme': {'name': 'dark', 'palette': None}}))
        self.source.chmod(0o600)

    def run_command(self, command, check=True):
        result = subprocess.run(command, env=self.env, cwd=self.base, capture_output=True,
                                text=True, check=False, timeout=60)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def code(self, source, check=True):
        return self.run_command([sys.executable, '-c', source], check)

    def test_import_write_failure_rolls_back_and_retry(self):
        self.code(f'''import portable, preferences, snapshot
from unittest.mock import patch
original = preferences.write
calls = 0
def fail_once(key, value):
    global calls
    calls += 1
    if calls == 2: raise PermissionError('simulated permission denied')
    return original(key, value)
with patch.object(preferences, 'write', fail_once):
    try: portable.import_file({str(self.source)!r})
    except PermissionError: pass
    else: raise AssertionError('failure hidden')
assert preferences.read('prompt') == ''
assert not snapshot.PENDING.exists()
portable.import_file({str(self.source)!r})
assert preferences.read('prompt') == 'compact'
assert preferences.read('experience_mode') == 'smart'
''')

    def test_killed_import_recover_and_retry(self):
        result = self.code(f'''import os, portable, preferences
original = preferences.write
def interrupted(key, value):
    original(key, value)
    os._exit(77)
preferences.write = interrupted
portable.import_file({str(self.source)!r})
''', check=False)
        self.assertEqual(result.returncode, 77)
        self.code(f'''import portable, preferences, snapshot
assert snapshot.PENDING.exists()
try: portable.import_file({str(self.source)!r})
except ValueError as e: assert '--recover' in str(e)
else: raise AssertionError('pending ignored')
snapshot.recover()
assert preferences.read('prompt') == ''
portable.import_file({str(self.source)!r})
assert preferences.read('experience_mode') == 'smart'
''')

    def test_partial_restore_recovers_marks_and_smart_mode(self):
        self.code('''import snapshot, preferences, workspace_store as w
from unittest.mock import patch
preferences.write('experience_mode', 'smart')
w.write_file(w.MARKS, {'format':'retro-marks','version':1,'marks':{'old':None}})
target = snapshot.create()
preferences.write('experience_mode', 'minimal')
w.write_file(w.MARKS, {'format':'retro-marks','version':1,'marks':{'new':None}})
original = preferences.write
calls = 0
def fail_once(key, value):
    global calls
    calls += 1
    if calls == 3: raise OSError('simulated file operation failure')
    return original(key, value)
with patch.object(preferences, 'write', fail_once):
    try: snapshot.restore(target)
    except OSError: pass
    else: raise AssertionError('failure hidden')
assert preferences.read('experience_mode') == 'minimal'
assert w.load_marks()['marks'] == {'new':None}
snapshot.restore(target)
assert preferences.read('experience_mode') == 'smart'
assert w.load_marks()['marks'] == {'old':None}
''')

    def test_corruption_and_incomplete_snapshot_do_not_apply(self):
        self.code(f'''import portable, preferences, snapshot
from pathlib import Path
source = Path({str(self.source)!r})
source.write_text('{{"preferences":{{"prompt":"compact","prompt":"standard"}}}}')
try: portable.import_file(source)
except ValueError as exc: assert str(exc) == 'Campo duplicado: prompt'
else: raise AssertionError('nested duplicate accepted')
for raw in ('{{', '{{"format":"retro-terminal","unknown":1}}', 'x'*65537):
    source.write_text(raw)
    try: portable.import_file(source)
    except ValueError: pass
    else: raise AssertionError('invalid import accepted')
assert preferences.read('prompt') == ''
identifier = snapshot.create()
(snapshot.SNAPSHOTS / identifier / 'preferences/.managed').unlink()
try: snapshot.restore(identifier)
except ValueError: pass
else: raise AssertionError('incomplete snapshot accepted')
assert not snapshot.PENDING.exists()
''')

    def test_symlinks_and_manual_backup(self):
        self.code('''import snapshot, preferences, portable, theme, workspace_store as w
from pathlib import Path
secret = Path.home() / 'secret'
secret.write_text('private sentinel')
link = Path.home() / 'link'
link.symlink_to(secret)
for reader in (lambda: portable.read_limited(link, 65536), lambda: theme.import_palette(link), lambda: w.read_file(link)):
    try: reader()
    except (ValueError, OSError): pass
    else: raise AssertionError('symlink accepted')
managed = preferences.CONFIG_HOME / 'fish/config.fish'
managed.unlink(); managed.symlink_to(secret)
try: snapshot.create()
except ValueError: pass
else: raise AssertionError('foreign managed target copied')
assert secret.read_text() == 'private sentinel'
''')
        self.run_command([str(ROOT / 'install.sh'), '--backup'])
        copies = list((self.base / 'state/retro-terminal/backups').glob('manual-*/**/config.fish'))
        self.assertTrue(copies)
        self.assertTrue(all(path.is_symlink() for path in copies))
        backups = self.base / 'state/retro-terminal/backups'
        backups.rename(backups.with_name('saved-backups'))
        foreign = self.base / 'foreign-backup-target'
        foreign.mkdir()
        backups.symlink_to(foreign)
        result = self.run_command([str(ROOT / 'install.sh'), '--backup'], check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(foreign.iterdir()), [])

    def test_atomic_marks_and_theme_import_failure(self):
        self.code('''import atomic_state, workspace_store as w, theme
from unittest.mock import patch
old = {'format':'retro-marks','version':1,'marks':{'old':None}}
w.write_file(w.MARKS, old)
with patch.object(atomic_state.os, 'fsync', side_effect=OSError('interrupted write')):
    try: w.write_file(w.MARKS, {'format':'retro-marks','version':1,'marks':{}})
    except OSError: pass
    else: raise AssertionError('failure hidden')
assert w.load_marks() == old
with patch.object(atomic_state.os, 'fsync', side_effect=PermissionError('permission denied')):
    try: theme.save('new-theme', theme.palette('dark'))
    except PermissionError: pass
    else: raise AssertionError('failure hidden')
assert not theme.path('new-theme').exists()
theme.save('new-theme', theme.palette('dark'))
''')

    def test_failed_recovery_retains_marker_and_new_theme_cleanup(self):
        data = json.loads(self.source.read_text())
        palette = self.code("import json, theme; print(json.dumps(theme.palette('dark')))").stdout
        data['theme'] = {'name': 'imported-theme', 'palette': json.loads(palette)}
        self.source.write_text(json.dumps(data))
        result = self.code(f'''import os, portable, preferences
original = preferences.write
def interrupted(key, value):
    original(key, value)
    os._exit(77)
preferences.write = interrupted
portable.import_file({str(self.source)!r})
''', check=False)
        self.assertEqual(result.returncode, 77)
        self.code('''import snapshot, theme, preferences
from unittest.mock import patch
assert theme.path('imported-theme').exists()
with patch.object(snapshot.subprocess, 'run', side_effect=OSError('recovery filesystem failure')):
    try: snapshot.recover()
    except OSError: pass
    else: raise AssertionError('failure hidden')
assert snapshot.PENDING.exists()
snapshot.recover()
assert not snapshot.PENDING.exists()
assert not theme.path('imported-theme').exists()
assert preferences.read('prompt') == ''
''')

    def test_unsafe_paths_and_fifo_rejected(self):
        self.code('''import os, portable, theme, workspace_store as w
from pathlib import Path
fifo = Path.home() / 'fifo'
os.mkfifo(fifo)
for reader in (lambda: portable.read_limited(fifo, 65536), lambda: theme.import_palette(fifo), lambda: w.read_file(fifo)):
    try: reader()
    except ValueError: pass
    else: raise AssertionError('special file accepted')
shared = Path.home() / 'shared'
shared.write_text('{}'); shared.chmod(0o666)
try: portable.read_limited(shared, 65536)
except ValueError: pass
else: raise AssertionError('shared writable import accepted')
for path in ('~/private', '../private'):
    try: w.imported_directory(path)
    except ValueError: pass
    else: raise AssertionError('unsafe path accepted')
''')

    def test_historical_snapshot_and_foreign_config(self):
        self.code('''import json, snapshot, preferences, atomic_state
identifier = snapshot.create()
metadata = snapshot.SNAPSHOTS / identifier / 'snapshot.json'
data = json.loads(metadata.read_text())
data['version'] = 1
data.pop('files')
atomic_state.replace(metadata, json.dumps(data).encode())
preferences.write('experience_mode', 'smart')
snapshot.restore(identifier)
assert preferences.read('experience_mode') == ''
foreign = preferences.CONFIG_HOME / 'fish/config.fish'
foreign.unlink(); foreign.write_text('foreign sentinel')
try: snapshot.restore(identifier)
except (ValueError, OSError, __import__('subprocess').CalledProcessError): pass
else: raise AssertionError('foreign configuration replaced')
assert foreign.read_text() == 'foreign sentinel'
assert not snapshot.PENDING.exists()
''')

    def test_merged_import_limit_checked_before_backup(self):
        self.code(f'''import json, portable, snapshot, workspace_store as w
from pathlib import Path
from unittest.mock import patch
source = Path({str(self.source)!r})
data = json.loads(source.read_text())
data.update(version=2, marks={{'format':'retro-marks','version':1,'marks':{{'new':None}}}},
            workspaces={{'format':'retro-workspaces','version':2,'workspaces':{{}}}})
source.write_text(json.dumps(data))
old = {{'format':'retro-marks','version':1,'marks':{{'old':None}}}}
w.write_file(w.MARKS, old)
limit = len(w.encoded(old)) + 1
with patch.object(w, 'LIMIT', limit), patch.object(snapshot, 'create', side_effect=AssertionError('backup before validation')):
    try: portable.import_file(source)
    except ValueError: pass
    else: raise AssertionError('merged size accepted')
assert w.load_marks() == old
''')

    def test_concurrent_imports(self):
        command = [sys.executable, str(ROOT / 'scripts/portable.py'), 'import', str(self.source)]
        processes = [subprocess.Popen(command, env=self.env, cwd=self.base,
                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) for _ in range(2)]
        for process in processes:
            _, error = process.communicate(timeout=60)
            self.assertEqual(process.returncode, 0, error)
        self.code("import snapshot, preferences; assert not snapshot.PENDING.exists(); assert preferences.read('experience_mode') == 'smart'")


if __name__ == '__main__':
    unittest.main()
