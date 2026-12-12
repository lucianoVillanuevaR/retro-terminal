#!/usr/bin/env python3
"""Focused regressions for recovery review; all state uses disposable HOME/XDG."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).parent))
from importlib.util import spec_from_file_location, module_from_spec
spec = spec_from_file_location('recovery_tests', Path(__file__).with_name('test-portable-recovery.py'))
module = module_from_spec(spec)
spec.loader.exec_module(module)


class ReviewTests(unittest.TestCase):
    setUp = module.RecoveryTests.setUp
    run_command = module.RecoveryTests.run_command
    code = module.RecoveryTests.code

    def test_inactive_theme_rollback(self):
        self.code('''import snapshot, theme, preferences
from unittest.mock import patch
p = theme.palette('dark')
theme.save('spare', p); theme.select('spare')
identifier = snapshot.create()
theme.select('dark')
theme.save('spare', {**p, 'name':'Different'}, replace=True)
d = theme.path('spare')
config = d / 'starship.toml'
config.write_bytes(config.read_bytes().replace(b'\\n',b'\\r\\n'))
before = {f.name:f.read_bytes() for f in d.iterdir()}
original = preferences.write
failed = False
def fail_once(key, value):
    global failed
    if not failed:
        failed = True
        raise OSError('after inactive theme changed')
    return original(key,value)
with patch.object(preferences,'write',fail_once):
    try: snapshot.restore(identifier)
    except OSError: pass
    else: raise AssertionError('failure hidden')
assert {f.name:f.read_bytes() for f in d.iterdir()} == before, 'inactive content lost'
''')

    def test_pending_interlock(self):
        self.code(f'''import portable, snapshot, atomic_state
identifier = snapshot.create()
atomic_state.replace(snapshot.STATE_DIR / 'update-pending', (identifier+'\\n').encode())
try: portable.import_file({str(self.source)!r})
except ValueError as e: assert 'retro-update --recover' in str(e)
else: raise AssertionError('import accepted during pending update')
''')

    def test_new_theme_publication_does_not_replace(self):
        self.code('''import theme, atomic_state
from unittest.mock import patch
original = atomic_state.publish_directory
def race(source, target, **kwargs):
    target.mkdir()
    return original(source,target, **kwargs)
with patch.object(atomic_state,'publish_directory',race):
    try: theme.save('raced',theme.palette('dark'))
    except OSError: pass
    else: raise AssertionError('foreign empty directory replaced')
assert list(theme.path('raced').iterdir()) == []
''')

    def test_interrupted_regeneration(self):
        self.code('''import theme, atomic_state
from unittest.mock import patch
theme.save('spare',theme.palette('dark'))
d = theme.path('spare')
before = {f.name:f.read_bytes() for f in d.iterdir()}
original = atomic_state.replace
calls = 0
def fail(source, payload):
    global calls
    calls += 1
    if calls == 3: raise OSError('regeneration interrupted')
    return original(source,payload)
with patch.object(atomic_state,'replace',fail):
    try: theme.save('spare',theme.palette('amber'),replace=True)
    except OSError: pass
    else: raise AssertionError('failure hidden')
assert {f.name:f.read_bytes() for f in d.iterdir()} == before, 'mixed old/new theme'
theme.save('spare',theme.palette('amber'),replace=True)
''')

    def test_killed_restore_recovers_inactive_theme_contents(self):
        result = self.code('''import os, json, snapshot, theme, preferences
from pathlib import Path
p = theme.palette('dark')
theme.save('spare', p); theme.select('spare')
identifier = snapshot.create()
theme.select('dark')
theme.save('spare', {**p, 'name':'Before interrupted restore'}, replace=True)
d = theme.path('spare')
(Path.home() / 'before.json').write_text(json.dumps({f.name:f.read_text() for f in d.iterdir()}))
def interrupted(key, value): os._exit(77)
preferences.write = interrupted
snapshot.restore(identifier)
''', check=False)
        self.assertEqual(result.returncode,77,result.stderr)
        self.code('''import json, snapshot, theme
from pathlib import Path
assert snapshot.PENDING.exists()
snapshot.recover()
expected = json.loads((Path.home() / 'before.json').read_text())
assert {f.name:f.read_text() for f in theme.path('spare').iterdir()} == expected
assert not snapshot.PENDING.exists()
''')

    def test_killed_regeneration_and_retry(self):
        result = self.code('''import os, theme, atomic_state
theme.save('spare',theme.palette('dark'))
original = atomic_state.replace
calls = 0
def interrupted(path, payload):
    global calls
    calls += 1
    if calls == 3: os._exit(77)
    return original(path,payload)
atomic_state.replace = interrupted
theme.save('spare',theme.palette('amber'),replace=True)
''',check=False)
        self.assertEqual(result.returncode,77,result.stderr)
        self.code('''import theme
assert theme.palette('spare') == theme.palette('dark')
expected = theme.builder.render(theme.palette('dark'))
assert all((theme.path('spare') / key).read_text() == value for key,value in expected.items())
theme.save('spare',theme.palette('amber'),replace=True)
assert theme.palette('spare') == theme.palette('amber')
''')

    def test_both_pending_recovery_order(self):
        self.code('''import json, snapshot, atomic_state, preferences
identifier = snapshot.create()
preferences.write('prompt','compact')
atomic_state.replace(snapshot.PENDING,json.dumps({'snapshot':identifier,'new_theme':None}).encode())
atomic_state.replace(snapshot.STATE_DIR / 'update-pending',(identifier+'\\n').encode())
try: snapshot.restore(identifier, update_recovery=True)
except ValueError as e: assert 'primero retro-restore --recover' in str(e)
else: raise AssertionError('update recovery allowed before portable recovery')
''')
        result = self.run_command([str(module.ROOT / 'scripts/update.sh'),'--recover'],check=False)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('primero retro-restore --recover',result.stderr)
        self.code('''import snapshot
snapshot.recover()
assert not snapshot.PENDING.exists()
assert (snapshot.STATE_DIR / 'update-pending').exists()
try: snapshot.check_pending()
except ValueError as e: assert 'retro-update --recover' in str(e)
else: raise AssertionError('update marker ignored')
''')

    def test_doctor_pending_read_only(self):
        self.code('''import snapshot, atomic_state
identifier = snapshot.create()
atomic_state.replace(snapshot.STATE_DIR / 'update-pending',(identifier+'\\n').encode())
atomic_state.replace(snapshot.PENDING,b'{}')
''')
        base = self.base
        before = {p.relative_to(base):p.read_bytes() for p in base.rglob('*') if p.is_file() and not p.is_symlink()}
        result = self.run_command([str(module.ROOT / 'scripts/doctor.sh')], check=False)
        self.assertIn('retro-restore --recover',result.stdout)
        self.assertIn('retro-update --recover',result.stdout)
        after = {p.relative_to(base):p.read_bytes() for p in base.rglob('*') if p.is_file() and not p.is_symlink()}
        self.assertEqual(before,after)

if __name__ == '__main__':
    unittest.main()
