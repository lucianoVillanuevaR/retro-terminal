#!/usr/bin/env python3
"""Focused benchmark isolation and pre-optimization personal theme regression."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import benchmark

assert benchmark.stats([1, 2, 3, 4]) == (2.5, 1, 4, 4)
try:
    benchmark.sample([sys.executable, '-c', 'raise SystemExit(7)'], os.environ, ROOT)
except RuntimeError:
    pass
else:
    raise AssertionError('Benchmark ocultó un fallo del proceso medido')
with tempfile.TemporaryDirectory(prefix='retro-performance-test-') as temporary:
    base = Path(temporary)
    personal = base / 'personal'
    personal.mkdir()
    (personal / 'keep').write_bytes(b'personal sentinel\n')
    with patch.dict(os.environ, {'HOME': str(personal), 'XDG_CONFIG_HOME': str(personal),
                                'KITTY_PID': '123', 'RETRO_WORKSPACE_PANEL': '1',
                                'XDG_RUNTIME_DIR': str(personal), 'SSH_CONNECTION': 'simulated'}):
        isolated = benchmark.isolated_env(base / 'isolated')
        assert isolated['HOME'] != str(personal)
        assert not any(key in isolated for key in ('KITTY_PID', 'XDG_RUNTIME_DIR', 'SSH_CONNECTION', 'RETRO_WORKSPACE_PANEL'))
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/benchmark.py'), '1'],
                                capture_output=True, text=True, check=True, timeout=30)
        assert all(label in result.stdout for label in ('p95', 'RSS', 'Git grande', 'SSH simulado', 'Experience activado'))
        assert list(personal.iterdir()) == [personal / 'keep']
        assert (personal / 'keep').read_bytes() == b'personal sentinel\n'
    isolated_base = base / 'theme'
    (isolated_base / 'home').mkdir(parents=True)
    env = benchmark.isolated_env(isolated_base)
    subprocess.run([str(ROOT / 'install.sh'), '--config-only', '--minimal', '--emulator', 'none'],
                   env=env, capture_output=True, check=True)
    prefs = Path(env['XDG_CONFIG_HOME']) / 'retro-terminal/preferences'
    log = base / 'startup-python'
    # Only source the startup hook: mock Python catches any attempted interpreter launch.
    hook = ROOT / 'config/fish/conf.d/retro-experience.fish'
    function = ROOT / 'config/fish/functions/retro-experience.fish'
    command = f'function python3; echo called >> "$RETRO_TEST_LOG"; end; source "{function}"; source "{hook}"'
    for enabled, mode, panel, expected in [('on', 'off', False, False),
                                         ('off', 'always', False, False),
                                         ('on', 'always', True, False),
                                         ('on', 'minimal', False, True),
                                         ('on', 'always', False, True)]:
        (prefs / 'experience').write_text(enabled + '\n')
        (prefs / 'experience_mode').write_text(mode + '\n')
        log.unlink(missing_ok=True)
        scenario = {**env, 'TERM': 'xterm-256color', 'RETRO_TEST_LOG': str(log)}
        if panel:
            scenario['RETRO_WORKSPACE_PANEL'] = '1'
        benchmark.sample(['fish', '--no-config', '-ic', command], scenario, base, terminal=True)
        assert log.exists() == expected, (enabled, mode, panel)
    code = '''import theme
p = theme.palette('dark')
theme.save('legacy', p)
d = theme.path('legacy')
(d / 'starship.toml').write_text('[custom.ssh]\\nwhen = "true"\\n')
(d / 'starship-narrow.toml').unlink()
theme.select('legacy')
assert 'custom.ssh' not in (d / 'starship.toml').read_text()
assert '$ssh_symbol' in (d / 'starship-narrow.toml').read_text()
assert theme.palette('legacy') == p
'''
    subprocess.run([sys.executable, '-c', code], env={**env, 'PYTHONPATH': str(ROOT / 'scripts')}, check=True)
    legacy = Path(env['XDG_CONFIG_HOME']) / 'retro-terminal/themes/legacy/starship.toml'
    legacy.write_text('[custom.ssh]\nwhen = "true"\n')
    subprocess.run([str(ROOT / 'install.sh'), '--config-only', '--minimal', '--emulator', 'none'],
                   env=env, capture_output=True, check=True)
    assert 'custom.ssh' not in legacy.read_text()
print('Benchmark aislado y temas personales anteriores: OK')
